// DripGuard v3 — Arduino Uno R3, doar cu piesele din kit. Versiunea de după feedbackul chirurgului (5 dec, seara).
// Ce face: DEBIT PRECIS pe o perfuzie gravitațională, ca o pompă ieftină.
//   Uno = DETECT + ACT: numără picăturile, reglează clema (PID), urmărește volumul dat față de plan,
//         oprește la aer / pungă goală / doză terminată, sună când perfuzia s-a oprit. Doar el mișcă clema.
//   ESP32 (firmware/esp32/dripguard_bridge) = PREDICT: când se termină punga/doza, când nu mai poate ține
//         debitul (ridicați punga), AI care recunoaște din timp blocarea branulei / tub îndoit / punga coborâtă.
// Fără senzor de temperatură și fără senzor de scurgere (chirurgul: infiltrația pe căldură are prea multe erori).
// Schema: hardware/wiring/. Schimbă doar liniile de mai jos și valorile „calibrează”.
// Clema = modulul printat 3D (camă spirală + piston) pe 28BYJ-48: la pornire face homing, apoi 0 % = deschis,
// 100 % = STEPS_CLOSED (ocluzie). Calibrare cu comenzile S / K / R (vezi handleChar). Canalul camei se unge.
#define WITH_ESP32  1   // 1 = ESP32 legat (Uno D1 -> divizor -> ESP32, ESP32 -> Uno D6)
#define LCD_I2C     0   // 1 dacă LCD-ul are pe spate o plăcuță cu 4 pini (GND VCC SDA SCL)
#define USE_STEPPER 1   // 1 = clema printată cu motorul pas cu pas 28BYJ-48 + placa ULN2003; 0 = servo SG90
#define USE_RELAY   1   // releul = semnal pentru lampă / sistemul de apel al asistentei
// Comenzile de la ESP32 vin pe D6 (motorul pas cu pas stă pe D9, A3, A4, A5; restul pinilor ca pe Placa 1/2/3).
#define ESP_CMD WITH_ESP32
#if ESP_CMD
  #include <SoftwareSerial.h>
  SoftwareSerial espCmd(6, 7);   // RX = D6 (de la ESP32). TX (D7) nu se folosește, nu-l legați.
#endif

#if LCD_I2C
  #include <Wire.h>
  #include <LiquidCrystal_I2C.h>
  LiquidCrystal_I2C lcd(0x27, 16, 2);        // dacă nu merge, încearcă 0x3F
#else
  #include <LiquidCrystal.h>
  LiquidCrystal lcd(12, 11, 5, 4, 3, 2);     // RS, E, D4, D5, D6, D7
#endif
#if USE_STEPPER
  #include <EEPROM.h>
#else
  #include <Servo.h>
  Servo servo;
#endif

#define PIN_DROP   A0   // LDR senzor picături
#define PIN_AIR    A1   // LDR senzor aer
#define PIN_JOY_Y  A2   // joystick, axa Y: sus/jos schimbă debitul
#define PIN_BUZZ   8
#define PIN_SERVO  9
#define PIN_JOY_SW 13   // apăsarea joystick-ului = „am văzut alarma”
#if USE_STEPPER && LCD_I2C
  const byte STEP_PINS[4] = {9, 10, 12, 11};  // IN1..IN4 pe ULN2003
  #define PIN_RELAY A3
#elif USE_STEPPER
  const byte STEP_PINS[4] = {9, A3, A4, A5};  // IN1..IN4 pe ULN2003: D9 (unde era servo-ul) + A3, A4, A5 (libere pe Placa 1)
  #define PIN_RELAY 10
#else
  #define PIN_RELAY 10
#endif

const float DROPS_PER_ML = 20.0;   // scrie pe trusa de perfuzie (20 pic/ml adulți, 60 pic/ml pediatrie)
const float BAG_ML       = 250.0;  // volumul pungii puse
const int ANGLE_OPEN = 0, ANGLE_CLOSED = 90;   // calibrează cu tests/test_servo
// ---- clema printată 3D: camă spirală pe axul 28BYJ-48, piston pe furtun ----
// 300° de camă = cursa pistonului 3,8 mm (distanța piston–nicovală 4,4 mm deschis → 0,6 mm la capăt).
// Pași compleți (secvența de 4 faze de mai jos): 2038 pe rotație → 300° = 1698 de pași.
// La 0 pași pinul stă în capătul „deschis” al canalului; la 1698 lovește capătul „închis” (opritor mecanic).
const long STEPS_TRAVEL = 1698;    // NU se depășește: dincolo e capătul canalului
long STEPS_CLOSED = 1610;          // pași până la ocluzie (teoretic: 0,8 mm). Calibrează: S<pași> + K, se ține minte în EEPROM
#define HOME_AT_START 1            // 1 = la pornire clema se deschide până la opritor → poziția e exactă, fără EEPROM
const int BACKLASH_STEPS = 10;     // jocul reductorului motorului, recuperat la fiecare schimbare de sens
const bool STEP_REVERSE = false;   // true dacă motorul se învârte invers (închide când ar trebui să deschidă)
const unsigned int STEP_US = 3000; // µs între pași; motorul vibrează / sare pași → 4000
const int  START_POS = 70;         // poziția clemei la pornire, % închis (debitul scade mult abia peste ~60 %)
int   DROP_THR = 20;   // calibrează cu tests/test_drop_sensor
int   AIR_THR  = 100;  // calibrează cu tests/test_air
float EMPTY_ML = 15, LOW_ML = 40;  // pentru punga de 250 ml
float STOP_MIN_S = 15;             // „perfuzie oprită” după cel puțin 15 s fără picătură (sau 4 picături ratate)
float LOWFLOW_S  = 60;             // clema complet deschisă și tot sub 80 % din țintă atâtea secunde = debit mic
float CATCHUP_MIN = 10;            // în cât timp recuperează PID-ul volumul rămas în urmă (minute)

float base = 0, dropInterval = 0;
unsigned long lastDropMs = 0, lastDropUs = 0, drops = 0, dropsAtStart = 0;
bool inDrop = false;
int airBase = 0, pos = START_POS;            // pos = cât de închisă e clema, 0–100 %
float leftMl = BAG_ML, dpm = 0, targetMlH = 100;
float planMl = 0, givenMl = 0;              // cât trebuia să intre până acum / cât a intrat (din picături)
float doseMl = 0;                           // 0 = debit continuu; altfel doza (ml) după care clema se închide
float goodPos = START_POS;                  // poziția la care debitul era corect (pentru reluare după alarmă)
long stepNow = 0, stepGoal = 0;
long phaseCnt = 0;                          // faza fizică a bobinelor (separată de stepNow, din cauza jocului)
int  lastDir = -1, slack = 0;               // ultimul sens fizic (-1 = spre deschis) și cât joc mai e de recuperat
bool manualMode = false;                    // S<pași> = mod manual (calibrare), R / T = înapoi la automat
float Kp = 0.8, Ki = 0.05, integ = 0;       // reglajul PID (calibrează la 60, 120, 200 ml/h)
unsigned long lowFlowSince = 0;

// ACEEAȘI ORDINE în dripguard_bridge (ALARM_TXT), laptop_ai.py (ALARMS), dashboard și simulator.
enum { OK, BAG_LOW, LOW_FLOW, DOSE_DONE, AIR, EMPTY, STOPPED, FREE_FLOW };
const char* TXT[] = {"OK", "PUNGA ~GOALA", "DEBIT MIC:RIDICA", "DOZA TERMINATA", "AER IN TUB!", "PUNGA GOALA!",
                     "PERFUZIE OPRITA", "CURGERE LIBERA"};
byte alarm = OK;
bool latched = false;
struct CmdBuf { char b[16]; byte n; };   // sus, ca Arduino IDE să-l vadă înaintea funcțiilor

// ---------- clema: servo sau pas cu pas, aceeași comandă ----------
void setClamp(int p) {
  pos = constrain(p, 0, 100);
#if USE_STEPPER
  stepGoal = (long)pos * STEPS_CLOSED / 100;
#else
  servo.write(map(pos, 0, 100, ANGLE_OPEN, ANGLE_CLOSED));
#endif
}

// EEPROM: adresa 0 = poziția motorului (doar dacă HOME_AT_START e 0),
//         adresa 8 = semnătură + STEPS_CLOSED calibrat cu comanda K.
const int  EE_POS = 0, EE_CAL = 8;
const unsigned int EE_MAGIC = 0xD6C1;

// Poziția motorului se păstrează în EEPROM: după o pană de curent / baterie descărcată, Uno știe unde a rămas clema.
// (EEPROM.put scrie doar dacă s-a schimbat, cel mult o dată la 10 s.) Cu HOME_AT_START nu e nevoie.
void savePos() {
#if USE_STEPPER && !HOME_AT_START
  static long saved = -99999; static unsigned long tSave = 0;
  if (stepNow == saved || millis() - tSave < 10000UL) return;
  EEPROM.put(EE_POS, stepNow); saved = stepNow; tSave = millis();
#endif
}

#if USE_STEPPER
void coilsOff() { for (byte i = 0; i < 4; i++) digitalWrite(STEP_PINS[i], LOW); }

void physStep(int dir) {                   // un pas fizic: +1 = spre închis, -1 = spre deschis
  static const byte SEQ[4][4] = {{1,0,0,1},{1,1,0,0},{0,1,1,0},{0,0,1,1}};
  phaseCnt += STEP_REVERSE ? -dir : dir;
  byte ph = phaseCnt & 3;
  for (byte i = 0; i < 4; i++) digitalWrite(STEP_PINS[i], SEQ[ph][i]);
}

// Homing: deschide clema până la capătul canalului (+10 %), motorul sare câțiva pași la opritor (normal la 28BYJ).
// Apoi poziția 0 = complet deschis, exact. Blochează ~5,6 s.
void homeClamp() {
  for (long i = 0; i < STEPS_TRAVEL + STEPS_TRAVEL / 10; i++) { physStep(-1); delayMicroseconds(STEP_US); }
  coilsOff();
  stepNow = stepGoal = 0;
  lastDir = -1; slack = 0;                 // reductorul a rămas încărcat în sensul „deschis”
}

void runToGoalBlocking();                  // declarată aici, definită după stepperRun()
#endif

void stepperRun() {                        // un pas la 3 ms, fără să blocheze
#if USE_STEPPER
  static unsigned long tStep = 0;
  if (micros() - tStep < STEP_US) return;
  tStep = micros();
  if (stepNow == stepGoal) {               // ajuns: bobinele se opresc (cama e autoblocantă, consumă ~0 mA)
    coilsOff();
    savePos();
    return;
  }
  int dir = stepNow < stepGoal ? 1 : -1;
  if (dir != lastDir) {                    // schimbare de sens: întâi se recuperează jocul reductorului
    slack = BACKLASH_STEPS - slack;        // (cât din joc fusese deja parcurs în sensul celălalt)
    lastDir = dir;
  }
  physStep(dir);
  if (slack > 0) slack--;                  // pas „în gol”: pistonul nu se mișcă încă
  else stepNow += dir;
#endif
}

#if USE_STEPPER
void runToGoalBlocking() {                 // folosit doar la pornire
  unsigned long t0 = millis();
  while (stepNow != stepGoal && millis() - t0 < 15000UL) stepperRun();
  coilsOff();
}
#endif

// ---------- senzori ----------
void sampleDrop() {                       // rulează cât mai des
  int v = analogRead(PIN_DROP);
  float d = abs(v - base);
  if (!inDrop) base += 0.002 * (v - base);
  unsigned long now = micros();
  if (!inDrop && d > DROP_THR && now - lastDropUs > 80000UL) {
    inDrop = true;
    if (lastDropUs) {
      float iv = (now - lastDropUs) / 1e6;
      dropInterval = dropInterval == 0 ? iv : 0.7 * dropInterval + 0.3 * iv;
    }
    lastDropUs = now; lastDropMs = millis(); drops++;
  } else if (inDrop && d < DROP_THR / 2) {
    inDrop = false;
  }
}

float dropsPerMin() {
  if (lastDropMs == 0) return 0;
  float since = (millis() - lastDropMs) / 1000.0;
  float iv = max(dropInterval, since);
  return iv > 0 ? 60.0 / iv : 0;
}

float sinceDrop() { return lastDropMs ? min((millis() - lastDropMs) / 1000.0, 999.0) : 0; }
float targetDpm() { return targetMlH * DROPS_PER_ML / 60.0; }
float stopAfterS() { return max(STOP_MIN_S, 4 * 60.0f / targetDpm()); }   // 4 picături ratate

// ---------- alarme (praguri fixe; AI-ul de pe ESP32 nu ajunge aici) ----------
void setAlarm(byte a, bool closeTube) {
  if (a == alarm) return;
  alarm = a;
  if (closeTube) { setClamp(100); latched = true; }
  bool loud = a >= DOSE_DONE;
  digitalWrite(PIN_BUZZ, loud ? HIGH : LOW);
#if USE_RELAY
  digitalWrite(PIN_RELAY, loud ? HIGH : LOW);
#endif
}

void checkSafety() {
  if (latched) return;
  if (manualMode) {                        // calibrare: doar alarmele care închid tubul
    if (abs(analogRead(PIN_AIR) - airBase) > AIR_THR) setAlarm(AIR, true);
    else if (leftMl < EMPTY_ML)                       setAlarm(EMPTY, true);
    else                                              setAlarm(OK, false);
    return;
  }
  float since = sinceDrop();
  float mlh = dpm * 60 / DROPS_PER_ML;
  int airDelta = abs(analogRead(PIN_AIR) - airBase);
  if (pos <= 2 && mlh < 0.8 * targetMlH) { if (!lowFlowSince) lowFlowSince = millis(); }
  else lowFlowSince = 0;
  // CURGERE LIBERA doar dacă ține 5 s (la pornire, primele 2 picături pot da un debit fals de mare)
  static unsigned long freeSince = 0;
  if (pos >= 95 && dpm > 1.5 * targetDpm() && drops - dropsAtStart >= 5) { if (!freeSince) freeSince = millis(); }
  else freeSince = 0;
  // PERFUZIE OPRITA rămâne până când picăturile revin cu adevărat (5 s la cel puțin jumătate din țintă),
  // altfel, cu picături rare, alarma ar sări între OPRITA și DEBIT MIC de câteva ori pe secundă.
  static unsigned long backSince = 0;
  if (since < 2 * 60.0 / targetDpm() && dpm > 0.5 * targetDpm()) { if (!backSince) backSince = millis(); }
  else backSince = 0;
  bool dropsBack = backSince && millis() - backSince > 5000UL;
  if (airDelta > AIR_THR)                                   setAlarm(AIR, true);
  else if (leftMl < EMPTY_ML)                               setAlarm(EMPTY, true);
  else if (doseMl > 0 && givenMl >= doseMl)                 setAlarm(DOSE_DONE, true);   // doza a intrat: închidem
  else if (alarm == STOPPED && !dropsBack)                  { }                          // ține alarma
  else if (lastDropMs && pos < 95 && since > stopAfterS())  setAlarm(STOPPED, false);   // branulă / tub blocat
  else if (freeSince && millis() - freeSince > 5000UL)      setAlarm(FREE_FLOW, false); // tubul a ieșit din clemă
  else if (lowFlowSince && millis() - lowFlowSince > LOWFLOW_S * 1000UL) setAlarm(LOW_FLOW, false);
  else if (leftMl < LOW_ML)                                 setAlarm(BAG_LOW, false);
  else setAlarm(OK, false);
}

void resetVolume() { dropsAtStart = drops; planMl = 0; givenMl = 0; }

void ack() {                               // „am văzut alarma” (joystick apăsat, dashboard, laptop)
  if (alarm == EMPTY) { drops = 0; dropsAtStart = 0; planMl = 0; givenMl = 0; }   // pungă nouă
  if (alarm == DOSE_DONE) { doseMl = 0; resetVolume(); }
  latched = false; alarm = 255; setAlarm(OK, false);
  integ = (goodPos - START_POS) / Ki;     // reluăm de la poziția la care debitul era bun
  setClamp((int)goodPos);
}

void startDose(float ml, float minutes) {  // „D100,60” = 100 ml în 60 de minute
  if (ml <= 0 || minutes <= 0) { doseMl = 0; return; }   // „D0,0” = înapoi la debit continuu
  doseMl = ml;
  targetMlH = constrain(ml * 60.0 / minutes, 20, 250);
  resetVolume();
}

void autoMode() {                          // ieșire din calibrare: PID-ul pornește de la poziția de acum
  if (!manualMode) return;
  manualMode = false;
  setClamp((int)constrain(stepNow * 100 / STEPS_CLOSED, 0L, 100L));
  goodPos = pos;
  integ = (pos - START_POS) / Ki;
}

// Comenzi (USB sau ESP32), fiecare terminată cu Enter:
//   T120     țintă 120 ml/h          D100,60  doză: 100 ml în 60 min       A  confirmare alarmă
// Calibrarea clemei (din Serial Monitor, 115200, „Newline”):
//   S1600    mod MANUAL: motorul merge la pasul 1600 (0 = deschis, max 1678); joystick sus/jos = ±10 pași
//   K        pasul de acum devine „complet închis” (100 %), se salvează în EEPROM
//   H        homing din nou (deschide până la opritor)
//   R        înapoi la reglaj automat (și T / D scot din modul manual)
void handleChar(CmdBuf &cb, char c) {
  if (c == '\n' || c == '\r') {
    cb.b[cb.n] = 0;
    char k = toupper(cb.b[0]);
    if (k == 'T') { targetMlH = constrain(atof(cb.b + 1), 20, 250); doseMl = 0; resetVolume(); autoMode(); }
    if (k == 'D') { char* comma = strchr(cb.b, ','); if (comma) { startDose(atof(cb.b + 1), atof(comma + 1)); autoMode(); } }
    if (k == 'A' && alarm != OK) ack();
#if USE_STEPPER
    if (k == 'S' && cb.n > 1 && !latched) {
      manualMode = true;
      stepGoal = constrain(atol(cb.b + 1), 0L, STEPS_TRAVEL - 20);
    }
    if (k == 'K' && manualMode && stepNow >= 200) {
      STEPS_CLOSED = stepNow;
      EEPROM.put(EE_CAL, EE_MAGIC); EEPROM.put(EE_CAL + 2, STEPS_CLOSED);
      lcd.setCursor(0, 1); lcd.print("SALVAT: 100%    "); delay(800);
    }
    if (k == 'H') { homeClamp(); if (!manualMode) setClamp(pos); }
    if (k == 'R') autoMode();
#endif
    cb.n = 0;
  } else if (cb.n < sizeof(cb.b) - 1) cb.b[cb.n++] = c;
}

void readCommands() {                     // de la laptop (USB) și de la ESP32 (D6)
  static CmdBuf usb = {{0}, 0}, esp = {{0}, 0};
  while (Serial.available()) handleChar(usb, Serial.read());
#if ESP_CMD
  while (espCmd.available()) handleChar(esp, espCmd.read());
#endif
}

// ---------- reglaj ----------
// Nu reglăm doar debitul de acum, ci și VOLUMUL: dacă a intrat mai puțin decât trebuia (punga a coborât,
// branula a fost strânsă un minut), ținta crește puțin până recuperează, în CATCHUP_MIN minute, cu maxim ±20 %.
void pidStep(float dt) {                  // la 2 secunde
  if (manualMode) return;
  if (sinceDrop() > 3 * 60.0 / targetDpm()) return;   // nu curge: nu deschidem clema la nesfârșit (anti-bolus)
  float catchUp = constrain((planMl - givenMl) * 60.0 / CATCHUP_MIN, -0.2 * targetMlH, 0.2 * targetMlH);
  if (doseMl > 0 && givenMl >= doseMl - 1) catchUp = 0;
  float target = (targetMlH + catchUp) * DROPS_PER_ML / 60.0;
  float err = dpm - target;               // prea repede → închide mai mult
  if (abs(err) < 0.1 * target) goodPos = 0.9 * goodPos + 0.1 * pos;
  if (abs(err) < 1) return;               // bandă moartă: clema nu tremură
  const float I_MAX = 100.0 / Ki;
  bool satClosed = pos >= 100 && err > 0, satOpen = pos <= 0 && err < 0;
  if (!satClosed && !satOpen) integ = constrain(integ + err * dt, -I_MAX, I_MAX);   // anti-windup
  setClamp((int)(START_POS + Kp * err + Ki * integ));
}

void readJoystick() {                     // la 200 ms; schimbarea manuală anulează doza
  int y = analogRead(PIN_JOY_Y);
#if USE_STEPPER
  if (manualMode) {                       // calibrare: sus = deschide, jos = strânge, câte 10 pași
    if (y < 300) stepGoal -= 10;
    if (y > 700) stepGoal += 10;
    stepGoal = constrain(stepGoal, 0L, STEPS_TRAVEL - 20);
    return;
  }
#endif
  if (y < 300) { targetMlH += 5; doseMl = 0; }   // sus (dacă e invers la voi, schimbați + cu -)
  if (y > 700) { targetMlH -= 5; doseMl = 0; }   // jos
  targetMlH = constrain(targetMlH, 20, 250);
}

void showLcd() {
  char l1[17], l2[17];
  snprintf(l1, 17, "%3d/%3d ml/h %2d", (int)(dpm * 60 / DROPS_PER_ML), (int)targetMlH, pos);
  if (alarm != OK)     snprintf(l2, 17, "%-16s", TXT[alarm]);
  else if (manualMode) snprintf(l2, 17, "MANUAL pas %4ld ", stepNow);
  else if (doseMl > 0) snprintf(l2, 17, "Doza %3d/%3dml  ", (int)givenMl, (int)doseMl);
  else                 snprintf(l2, 17, "Dat %3d/%3d ml  ", (int)givenMl, (int)planMl);
  lcd.setCursor(0, 0); lcd.print(l1);
  lcd.setCursor(0, 1); lcd.print(l2);
}

void setup() {
  Serial.begin(115200);                    // USB + D1 către ESP32: 10 valori, de 10 ori pe secundă
#if ESP_CMD
  espCmd.begin(9600);
#endif
  pinMode(PIN_BUZZ, OUTPUT); pinMode(PIN_JOY_SW, INPUT_PULLUP);
#if USE_RELAY
  pinMode(PIN_RELAY, OUTPUT);
#endif
#if LCD_I2C
  lcd.init(); lcd.backlight();
#else
  lcd.begin(16, 2);
#endif
#if USE_STEPPER
  for (byte i = 0; i < 4; i++) pinMode(STEP_PINS[i], OUTPUT);
  coilsOff();
  unsigned int magic = 0; long cal = 0;     // STEPS_CLOSED calibrat cu K
  EEPROM.get(EE_CAL, magic); EEPROM.get(EE_CAL + 2, cal);
  if (magic == EE_MAGIC && cal >= 200 && cal <= STEPS_TRAVEL - 20) STEPS_CLOSED = cal;
#if HOME_AT_START
  lcd.print("Clema: homing...");
  homeClamp();                              // ~6 s: clema se deschide complet
#else
  EEPROM.get(EE_POS, stepNow);              // unde a rămas clema la ultima oprire
  if (stepNow < -100 || stepNow > STEPS_TRAVEL) stepNow = 0;   // EEPROM gol: considerăm clema deschisă
  stepGoal = stepNow;
#endif
  setClamp(START_POS);
  runToGoalBlocking();                      // ~3 s până la START_POS
#else
  servo.attach(PIN_SERVO);
  setClamp(START_POS);
#endif
  base = analogRead(PIN_DROP);
  lcd.clear();
  lcd.print("Agata punga..."); delay(8000);   // 8 s să agățați punga și să umpleți tubul
  airBase = analogRead(PIN_AIR);              // tubul trebuie să fie plin acum
}

void loop() {
  sampleDrop();
  stepperRun();
  static unsigned long t10 = 0, tPid = 0, tLcd = 0, tJoy = 0;
  unsigned long now = millis();

  if (now - t10 >= 100) {                  // 10 ori pe secundă
    t10 = now;
    givenMl = (drops - dropsAtStart) / DROPS_PER_ML;
    leftMl = BAG_ML - drops / DROPS_PER_ML;            // fără cântar: din picăturile numărate
    if (!latched && drops > 0) planMl += targetMlH / 36000.0;   // planul începe la prima picătură
    if (doseMl > 0) planMl = min(planMl, doseMl);
    dpm = dropsPerMin();
    checkSafety();
    // Protocol v3 (10 valori): dozaMl,restMl,mlh,tinta,pozitie,alarma,aer,datMl,planMl,secFaraPicatura
    Serial.print(doseMl); Serial.print(',');
    Serial.print(leftMl); Serial.print(',');
    Serial.print(dpm * 60 / DROPS_PER_ML); Serial.print(',');
    Serial.print(targetMlH); Serial.print(',');
    Serial.print(pos); Serial.print(',');
    Serial.print(alarm); Serial.print(',');
    Serial.print(abs(analogRead(PIN_AIR) - airBase)); Serial.print(',');
    Serial.print(givenMl); Serial.print(',');
    Serial.print(planMl); Serial.print(',');
    Serial.println(sinceDrop(), 1);
  }
  if (now - tJoy >= 200) { tJoy = now; readJoystick(); }
  readCommands();
  if (now - tPid >= 2000) { tPid = now; if (!latched) pidStep(2.0); }
  if (now - tLcd >= 500)  { tLcd = now; showLcd(); }
  if (digitalRead(PIN_JOY_SW) == LOW && alarm != OK) ack();
}

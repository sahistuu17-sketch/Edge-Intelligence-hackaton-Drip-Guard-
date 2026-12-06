// DripGuard v3 — Arduino Uno R3, doar cu piesele din kit. Versiunea de după feedbackul chirurgului (5 dec, seara).
// Ce face: DEBIT PRECIS pe o perfuzie gravitațională, ca o pompă ieftină.
//   Uno = DETECT + ACT: numără picăturile, reglează clema (PID), urmărește volumul dat față de plan,
//         oprește la aer / pungă goală / doză terminată, sună când perfuzia s-a oprit. Doar el mișcă clema.
//   ESP32 (firmware/esp32/dripguard_bridge) = PREDICT: când se termină punga/doza, când nu mai poate ține
//         debitul (ridicați punga), AI care recunoaște din timp blocarea branulei / tub îndoit / punga coborâtă.
// Fără senzor de temperatură, fără senzor de scurgere și (din 6 dec) fără senzor de aer (chirurgul: infiltrația pe căldură are prea multe erori).
// Schema: hardware/wiring/. Schimbă doar liniile de mai jos și valorile „calibrează”.
#define WITH_ESP32  1   // 1 = ESP32 legat (Uno D1 -> divizor -> ESP32, ESP32 -> Uno D6)
#define HAS_LCD     0   // 0 = fără ecran LCD (demo-ul minim: debitul se vede pe dashboard). 1 = LCD 1602 ca pe Placa 2
#define LCD_I2C     0   // 1 dacă LCD-ul are pe spate o plăcuță cu 4 pini (GND VCC SDA SCL)
#define USE_STEPPER 1   // 1 = clema printată cu motorul pas cu pas 28BYJ-48 + placa ULN2003; 0 = servo SG90
#define USE_RELAY   1   // releul = semnal pentru lampă / sistemul de apel al asistentei
#define USE_AIR     0   // senzorul de aer a fost scos (6 dec): alarma AER nu mai apare, coloana „aer” trimite 0
// Comenzile de la ESP32 vin pe D6 (motorul pas cu pas stă pe D9, A3, A4, A5; restul pinilor ca pe Placa 1/2/3).
#define ESP_CMD WITH_ESP32
#if ESP_CMD
  #include <SoftwareSerial.h>
  SoftwareSerial espCmd(6, 7);   // RX = D6 (de la ESP32). TX (D7) nu se folosește, nu-l legați.
#endif

#if !HAS_LCD
  struct NoLcd {                              // fără LCD: apelurile lcd.* nu fac nimic, pinii 2-5, 11, 12 rămân liberi
    void begin(int, int) {} void init() {} void backlight() {} void clear() {}
    void setCursor(int, int) {} template <class T> void print(T) {}
  } lcd;
#elif LCD_I2C
  #include <Wire.h>
  #include <LiquidCrystal_I2C.h>
  LiquidCrystal_I2C lcd(0x27, 16, 2);        // dacă nu merge, încearcă 0x3F
#else
  #include <LiquidCrystal.h>
  LiquidCrystal lcd(12, 11, 5, 4, 3, 2);     // RS, E, D4, D5, D6, D7
#endif
#include <EEPROM.h>
#if !USE_STEPPER
  #include <Servo.h>
  Servo servo;
#endif

#define PIN_DROP   A0   // LDR senzor picături
#define PIN_AIR    A1   // (scos) LDR senzor aer, doar cu USE_AIR 1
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
const long STEPS_PER_REV = 2048;   // 28BYJ-48, pas întreg: 2048 pași = 360°
const long STEPS_CLOSED = 1800;    // CALIBREAZĂ cu tests/test_clema_doar_motor: pasul la care nu mai picură deloc + 30 (max ~2000, cama e o tură)
const bool STEP_REVERSE = false;   // true dacă motorul se învârte invers (închide când ar trebui să deschidă)
const unsigned int STEP_US = 6000; // µs între pași: mai încet = cuplu mai mare (cama strânge tubul). Dacă tot sare pași → 8000
const unsigned int STEP_US_SLOW = 12000; // ultimii SLOW_STEPS pași spre închis: foarte încet = forță maximă pe tub
const long SLOW_STEPS = 400;
const int HOLD_PCT = 90;           // de la 90 % închis în sus bobinele rămân alimentate, ca motorul să țină tubul strâns
const int  START_POS = 50;         // poziția clemei la pornire, % închis
int   DROP_THR = 20;   // calibrează cu tests/test_drop_sensor
int   AIR_THR  = 100;  // calibrează cu tests/test_air
float EMPTY_ML = 15, LOW_ML = 40;  // pentru punga de 250 ml
float STOP_MIN_S = 6;              // „perfuzie oprită” după cel puțin 6 s fără picătură (sau 3 picături ratate); la 100 ml/h = 6 s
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
#if USE_STEPPER   // cama e abruptă: 1 % = 18 pași schimbă debitul mult, deci reglaj mai blând (testat în simulatorul v4)
float Kp = 0.4, Ki = 0.03, integ = 0;       // reglajul PID (calibrează la 60, 120, 200 ml/h)
#else
float Kp = 0.8, Ki = 0.05, integ = 0;
#endif
unsigned long lowFlowSince = 0, ackMs = 0;   // ackMs: după confirmare, timp ca picăturile să pornească iar

// Codul 4 (AER) rămâne rezervat ca protocolul să nu se schimbe, dar nu mai e folosit.
// ACEEAȘI ORDINE în dripguard_bridge (ALARM_TXT), laptop_ai.py (ALARMS), dashboard și simulator.
enum { OK, BAG_LOW, LOW_FLOW, DOSE_DONE, AIR, EMPTY, STOPPED, FREE_FLOW };
const char* TXT[] = {"OK", "PUNGA ~GOALA", "DEBIT MIC:RIDICA", "DOZA TERMINATA", "AER IN TUB!", "PUNGA GOALA!",
                     "PERFUZIE OPRITA", "CURGERE LIBERA"};
byte alarm = OK;
bool latched = false;
struct CmdBuf { char b[16]; byte n; };   // sus, ca Arduino IDE să-l vadă înaintea funcțiilor

// ---------- clema: servo sau pas cu pas, aceeași comandă ----------
void setClamp(float p) {                  // p = cât de închisă, 0–100 % (cu zecimale: la motor contează fiecare pas)
  p = constrain(p, 0, 100);
  pos = (int)(p + 0.5);
#if USE_STEPPER
  stepGoal = (long)(p * STEPS_CLOSED / 100 + 0.5);
#else
  servo.write(map(pos, 0, 100, ANGLE_OPEN, ANGLE_CLOSED));
#endif
}

// Starea se păstrează în EEPROM la 10 s: după o pană de curent / powerbank descărcat, Uno știe unde a rămas clema
// și cât a curs din pungă (altfel ar crede că punga e iar plină și PUNGA GOALA ar veni prea târziu).
// EEPROM.put scrie doar octeții schimbați. ~8600 scrieri pe zi: ajunge pentru hackathon și teste.
struct Saved { uint16_t magic; long step; unsigned long drops, dropsAtStart; float planMl, doseMl, targetMlH; byte alarm, latched; };
const uint16_t MAGIC = 0xD6A4;
void saveState() {
#if USE_STEPPER
  if (stepNow != stepGoal) return;         // nu în mijlocul unei mișcări
#endif
  Saved st = {MAGIC, stepNow, drops, dropsAtStart, planMl, doseMl, targetMlH, alarm, latched};
  EEPROM.put(0, st);
}

void stepperRun() {                        // un pas la 3 ms, fără să blocheze
#if USE_STEPPER
  static unsigned long tStep = 0;
  static const byte SEQ[4][4] = {{1,0,0,1},{1,1,0,0},{0,1,1,0},{0,0,1,1}};
  bool slow = stepGoal > stepNow && stepNow >= STEPS_CLOSED - SLOW_STEPS;   // strânge tubul: încet
  if (micros() - tStep < (slow ? STEP_US_SLOW : STEP_US)) return;
  tStep = micros();
  if (stepNow == stepGoal) {               // ajuns. Aproape închis: bobinele rămân pornite (țin tubul strâns);
    if (stepNow * 100 < (long)HOLD_PCT * STEPS_CLOSED)   // altfel se opresc (reductorul ține poziția, ~0 mA)
      for (byte i = 0; i < 4; i++) digitalWrite(STEP_PINS[i], LOW);
    return;
  }
  stepNow += stepNow < stepGoal ? 1 : -1;
  byte ph = (STEP_REVERSE ? -stepNow : stepNow) & 3;
  for (byte i = 0; i < 4; i++) digitalWrite(STEP_PINS[i], SEQ[ph][i]);
#endif
}

// ---------- senzori ----------
void registerDrop() {
  unsigned long now = micros();
  if (lastDropUs) {
    float iv = (now - lastDropUs) / 1e6;
    if (iv < 0.12) iv = 0.12;               // sub 0,12 s = zgomot (ar da >1500 ml/h), nu vârf pe grafic
    dropInterval = dropInterval == 0 ? iv : 0.7 * dropInterval + 0.3 * iv;
  }
  lastDropUs = now; lastDropMs = millis(); drops++;
}

// ---------- MOD DEMO fără perfuzie (comanda „S1” pornește, „S0” oprește) ----------
// Picăturile sunt calculate din poziția REALĂ a clemei (motorul se mișcă de-adevăratelea), ca o perfuzie de 210 ml/h
// cu clema deschisă. Evenimente: „Es” perfuzie oprită, „Eo” branula se înfundă treptat, „Ek” tub îndoit,
// „Ed” punga coborâtă, „Em” pacient mișcat, „El” punga ~goală, „Ee” punga goală, „Ef” tub scos din clemă,
// „Er” totul normal. LCD-ul și alarmele merg exact ca la o perfuzie reală.
bool simOn = false;
char simEv = 'r';
unsigned long simStart = 0, simAirUntil = 0;
float simAcc = 0;
float realPos() {
#if USE_STEPPER
  return constrain(stepNow * 100.0 / STEPS_CLOSED, 0, 100);
#else
  return pos;
#endif
}
void simEvent(char e) {
  simEv = e; simStart = millis();
  if (e == 'a') simAirUntil = millis() + 1500;
  if (e == 'l' || e == 'e') {                 // sare direct la 38 ml / 15,5 ml rămași în pungă
    long d = (long)((BAG_ML - (e == 'l' ? 38 : 14)) * DROPS_PER_ML) - (long)drops;
    if (d > 0) { drops += d; dropsAtStart += d; }
  }
}
void simDrops() {                           // la 20 ms
  static unsigned long t = 0;
  if (!simOn || millis() - t < 20) return;
  float dt = (millis() - t) / 1000.0; t = millis();
  unsigned long el = millis() - simStart;
  float head = 1, block = 1, bypass = 0;
  switch (simEv) {
    case 's': block = el < 30000UL ? 0 : 1; break;                               // 30 s oprită
    case 'o': block = el < 20000UL ? 1 - el / 20000.0 : (el < 45000UL ? 0 : 1); break;   // se înfundă în 20 s
    case 'k': block = (el / 2000) % 2 ? 0.25 : 1; if (el > 12000UL) block = 1; break;    // îndoit de 3 ori
    case 'd': head = el < 90000UL ? 0.25 : 1; break;                             // punga coborâtă 90 s
    case 'm': head = el < 4000UL ? ((el / 500) % 2 ? 0.5 : 1.4) : 1; break;      // mișcare scurtă
    case 'f': bypass = el < 20000UL ? 150 : 0; break;                            // 150 pic/min pe lângă clemă
  }
  float open = 1 - realPos() / 100.0;
  float dpm = 70.0 * pow(open, 1.6) * head * block + bypass;
  if (leftMl <= 0) dpm = 0;
  simAcc += dpm / 60.0 * dt;
  if (simAcc >= 1) { simAcc -= 1; registerDrop(); }
}
int airValue() {
#if USE_AIR
  if (simOn) return millis() < simAirUntil ? 999 : 3;
  return abs(analogRead(PIN_AIR) - airBase);
#else
  return 0;                                  // fără senzor de aer
#endif
}

void sampleDrop() {                       // rulează cât mai des
  if (simOn) { simDrops(); return; }
  int v = analogRead(PIN_DROP);
  float d = abs(v - base);
  if (!inDrop) base += 0.002 * (v - base);
  unsigned long now = micros();
  if (!inDrop && d > DROP_THR && now - lastDropUs > 80000UL) {
    inDrop = true;
    registerDrop();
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
float stopAfterS() { return max(STOP_MIN_S, 3 * 60.0f / targetDpm()); }   // 3 picături ratate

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
  float since = sinceDrop();
  float mlh = dpm * 60 / DROPS_PER_ML;
  int airDelta = airValue();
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
  if (USE_AIR && airDelta > AIR_THR)                        setAlarm(AIR, true);
  else if (leftMl < EMPTY_ML)                               setAlarm(EMPTY, true);
  else if (doseMl > 0 && givenMl >= doseMl)                 setAlarm(DOSE_DONE, true);   // doza a intrat: închidem
  else if (alarm == STOPPED && !dropsBack)                  { }                          // ține alarma
  else if (lastDropMs && pos < 95 && since > stopAfterS() && millis() - ackMs > stopAfterS() * 1000UL) setAlarm(STOPPED, false);   // branulă / tub blocat
  else if (freeSince && millis() - freeSince > 5000UL)      setAlarm(FREE_FLOW, false); // tubul a ieșit din clemă
  else if (lowFlowSince && millis() - lowFlowSince > (simOn ? 8 : LOWFLOW_S) * 1000UL) setAlarm(LOW_FLOW, false);   // în demo: 8 s
  else if (leftMl < LOW_ML)                                 setAlarm(BAG_LOW, false);
  else setAlarm(OK, false);
}

void resetVolume() { dropsAtStart = drops; planMl = 0; givenMl = 0; }

void ack() {                               // „am văzut alarma” (joystick apăsat, dashboard, laptop)
  if (alarm == EMPTY) { drops = 0; dropsAtStart = 0; planMl = 0; givenMl = 0; }   // pungă nouă
  if (alarm == DOSE_DONE) { doseMl = 0; resetVolume(); }
  latched = false; alarm = 255; setAlarm(OK, false); ackMs = millis();
  integ = (goodPos - START_POS) / Ki;     // reluăm de la poziția la care debitul era bun
  setClamp(goodPos);
}

void startDose(float ml, float minutes) {  // „D100,60” = 100 ml în 60 de minute
  if (ml <= 0 || minutes <= 0) { doseMl = 0; return; }   // „D0,0” = înapoi la debit continuu
  doseMl = ml;
  targetMlH = constrain(ml * 60.0 / minutes, 20, 250);
  resetVolume();
}

void handleChar(CmdBuf &cb, char c) {     // „T120” = țintă 120 ml/h, „D100,60” = doză, „A” = confirmare
  if (c == '\n' || c == '\r') {
    cb.b[cb.n] = 0;
    if (cb.b[0] == 'T') { targetMlH = constrain(atof(cb.b + 1), 20, 250); doseMl = 0; resetVolume(); }
    if (cb.b[0] == 'D') { char* comma = strchr(cb.b, ','); if (comma) startDose(atof(cb.b + 1), atof(comma + 1)); }
    if (cb.b[0] == 'A' && alarm != OK) ack();
    if (cb.b[0] == 'S') { simOn = cb.b[1] == '1'; if (simOn && simEv == 0) simEvent('r'); }   // mod demo fără perfuzie
    if (cb.b[0] == 'E' && cb.b[1]) simEvent(cb.b[1]);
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
  if (sinceDrop() > 3 * 60.0 / targetDpm()) {   // nu curge: nu deschidem clema la nesfârșit (anti-bolus)
    // Dar dacă NOI am închis clema (după CURGERE LIBERA, tubul pus la loc), o readucem la poziția bună,
    // altfel perfuzia ar rămâne oprită fără nicio alarmă.
    if (pos >= 95 && goodPos < 95) { integ = (goodPos - START_POS) / Ki; setClamp(goodPos); }
    return;
  }
  float catchUp = constrain((planMl - givenMl) * 60.0 / CATCHUP_MIN, -0.2 * targetMlH, 0.2 * targetMlH);
  if (doseMl > 0 && givenMl >= doseMl - 1) catchUp = 0;
  float target = (targetMlH + catchUp) * DROPS_PER_ML / 60.0;
  float err = dpm - target;               // prea repede → închide mai mult
  if (abs(err) < 0.1 * target) goodPos = 0.9 * goodPos + 0.1 * pos;
  if (abs(err) < 1) return;               // bandă moartă: clema nu tremură
  const float I_MAX = 100.0 / Ki;
  bool satClosed = pos >= 100 && err > 0, satOpen = pos <= 0 && err < 0;
  if (!satClosed && !satOpen) integ = constrain(integ + err * dt, -I_MAX, I_MAX);   // anti-windup
  setClamp(START_POS + Kp * err + Ki * integ);
}

unsigned long beepOffMs = 0;              // bip scurt la fiecare pas de joystick (fără LCD e singurul semn pe placă)
bool readJoystick() {                     // la 200 ms; schimbarea manuală anulează doza
  int y = analogRead(PIN_JOY_Y);
  float old = targetMlH;
  if (y < 300) { targetMlH += 5; doseMl = 0; }   // sus (dacă e invers la voi, schimbați + cu -)
  if (y > 700) { targetMlH -= 5; doseMl = 0; }   // jos
  targetMlH = constrain(targetMlH, 20, 250);
  if (targetMlH == old) return false;
  if (alarm < DOSE_DONE) { digitalWrite(PIN_BUZZ, HIGH); beepOffMs = millis() + 30; }
  return true;
}

void showLcd() {
  char l1[17], l2[17];
  snprintf(l1, 17, "%3d/%3d ml/h %2d", (int)(dpm * 60 / DROPS_PER_ML), (int)targetMlH, pos);
  if (alarm != OK)     snprintf(l2, 17, "%-16s", TXT[alarm]);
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
#if !HAS_LCD
#elif LCD_I2C
  lcd.init(); lcd.backlight();
#else
  lcd.begin(16, 2);
#endif
#if USE_STEPPER
  for (byte i = 0; i < 4; i++) pinMode(STEP_PINS[i], OUTPUT);
#else
  servo.attach(PIN_SERVO);
#endif
  // Repornire după pană de curent: continuăm de unde am rămas. Joystick apăsat în primele 8 s = pungă nouă.
  Saved st; EEPROM.get(0, st);
  bool resume = st.magic == MAGIC && st.step >= -100 && st.step <= STEPS_CLOSED + 100 && st.drops < 100000UL;
#if USE_STEPPER
  stepNow = stepGoal = resume ? st.step : 0;   // EEPROM gol: porniți cu clema deschisă (0 pași)
#endif
  if (resume) {
    drops = st.drops; dropsAtStart = st.dropsAtStart; planMl = st.planMl; doseMl = st.doseMl;
    targetMlH = constrain(st.targetMlH, 20, 250);
  }
  float startPos = START_POS;
#if USE_STEPPER
  if (resume) startPos = constrain(stepNow * 100.0 / STEPS_CLOSED, 0, 100);   // clema rămâne unde era
#endif
  setClamp(startPos);
  integ = (startPos - START_POS) / Ki;  goodPos = startPos;
  base = analogRead(PIN_DROP);
  char l2[17];
  snprintf(l2, 17, "Rest %3dml J=nou", (int)(BAG_ML - drops / DROPS_PER_ML));
  lcd.print(resume ? "Reluare perfuzie" : "Agata punga...");
  if (resume) { lcd.setCursor(0, 1); lcd.print(l2); }
  unsigned long t0 = millis();
#if USE_STEPPER
  // Probă la pornire: clema se mișcă 256 pași (45°) și revine. Dacă nu vedeți mișcarea, verificați motorul (tests/test_stepper_rotire).
  long wiggleFrom = stepNow, wiggleTo = stepNow + (stepNow + 256 <= STEPS_CLOSED ? 256 : -256);
  stepGoal = wiggleTo; bool wiggleBack = false;
#endif
  while (millis() - t0 < 8000UL) {             // 8 s să agățați punga și să umpleți tubul
#if USE_STEPPER
    if (!wiggleBack && stepNow == wiggleTo) { stepGoal = wiggleFrom; wiggleBack = true; }
    if (wiggleBack && stepNow == wiggleFrom) setClamp(startPos);   // apoi la poziția de start
#endif
    stepperRun();
    if (digitalRead(PIN_JOY_SW) == LOW && drops) {   // pungă nouă: de la zero
      drops = dropsAtStart = 0; planMl = 0; doseMl = 0;
      lcd.setCursor(0, 1); lcd.print("Punga noua 250ml");
    }
  }
  lcd.clear();
#if USE_AIR
  airBase = analogRead(PIN_AIR);              // tubul trebuie să fie plin acum
#endif
  // Dacă s-a stins în timp ce o alarmă ținea clema închisă (aer, pungă goală, doză gata), rămâne închisă până la confirmare.
  if (resume && drops && st.latched && st.alarm >= DOSE_DONE && st.alarm <= EMPTY) setAlarm(st.alarm, true);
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
    static byte tick = 0;
    if (++tick >= 100) { tick = 0; saveState(); }        // la 10 s
    checkSafety();
    // Protocol v3 (10 valori): dozaMl,restMl,mlh,tinta,pozitie,alarma,aer,datMl,planMl,secFaraPicatura
    Serial.print(doseMl); Serial.print(',');
    Serial.print(leftMl); Serial.print(',');
    Serial.print(dpm * 60 / DROPS_PER_ML); Serial.print(',');
    Serial.print(targetMlH); Serial.print(',');
    Serial.print(pos); Serial.print(',');
    Serial.print(alarm); Serial.print(',');
    Serial.print(airValue()); Serial.print(',');
    Serial.print(givenMl); Serial.print(',');
    Serial.print(planMl); Serial.print(',');
    Serial.println(sinceDrop(), 1);
  }
  if (now - tJoy >= 200) { tJoy = now; if (readJoystick()) tPid = now - 1500; }   // clema reacționează în 0,5 s
  if (beepOffMs && now >= beepOffMs) { beepOffMs = 0; if (alarm < DOSE_DONE) digitalWrite(PIN_BUZZ, LOW); }
  readCommands();
  if (now - tPid >= 2000) { tPid = now; if (!latched) pidStep(2.0); }
  if (now - tLcd >= 500)  { tLcd = now; showLcd(); }
  if (digitalRead(PIN_JOY_SW) == LOW && alarm != OK) ack();
}

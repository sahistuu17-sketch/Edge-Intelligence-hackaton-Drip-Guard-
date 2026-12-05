// DripGuard — Arduino Uno R3, doar cu piesele din kitul BIGLISTENING
// Schimbă doar cele 6 linii de mai jos și valorile marcate „calibrează”.
#define LCD_I2C     0   // 1 dacă LCD-ul are pe spate o plăcuță cu 4 pini (GND VCC SDA SCL)
#define USE_STEPPER 0   // 1 = clema cu motorul pas cu pas 28BYJ-48 în loc de servo SG90
#define HAS_SCALE   0   // 1 doar dacă aveți celula de sarcină + HX711
#define USE_RELAY   1   // releul = semnal pentru lampă / sistemul de apel al asistentei
#define SITE_TEMP   1   // senzorul de pe braț: 0 = niciunul, 1 = DS18B20, 2 = termistor NTC 10k
#define HAS_DHT     1   // 1 = DHT11 din kit, ca referință pentru temperatura camerei

#if USE_STEPPER && !LCD_I2C && HAS_SCALE
  #error "Motorul pas cu pas + LCD fara I2C + cantar nu incap pe Uno. Alegeti doua din trei."
#endif
#if SITE_TEMP == 2 && LCD_I2C
  #error "Termistorul NTC are nevoie de pinul analogic A4, ocupat de LCD-ul I2C. Folositi DS18B20."
#endif

#if LCD_I2C
  #include <Wire.h>
  #include <LiquidCrystal_I2C.h>
  LiquidCrystal_I2C lcd(0x27, 16, 2);        // dacă nu merge, încearcă 0x3F
#else
  #include <LiquidCrystal.h>
  LiquidCrystal lcd(12, 11, 5, 4, 3, 2);     // RS, E, D4, D5, D6, D7
#endif
#if HAS_SCALE
  #include <HX711.h>
  HX711 scale;
#endif
#if !USE_STEPPER
  #include <Servo.h>
  Servo servo;
#endif
#if LCD_I2C
  #define PIN_SITE 2    // senzorul de temperatură de pe braț
  #define PIN_DHT  3
#else
  #define PIN_SITE A4
  #define PIN_DHT  A5
#endif
#if SITE_TEMP == 1
  #include <OneWire.h>
  #include <DallasTemperature.h>
  OneWire oneWire(PIN_SITE);
  DallasTemperature ds(&oneWire);
#endif
#if HAS_DHT
  #include <DHT.h>
  DHT dht(PIN_DHT, DHT11);
#endif

#define PIN_DROP   A0   // LDR senzor picături
#define PIN_AIR    A1   // LDR senzor aer
#define PIN_JOY_Y  A2   // joystick, axa Y: sus/jos schimbă debitul
#define PIN_LEAK   A3   // senzorul de nivel apă, pus sub braț = senzor de scurgere
#define PIN_HX_DT  6
#define PIN_HX_SCK 7
#define PIN_BUZZ   8
#define PIN_SERVO  9
#define PIN_RELAY  10
#define PIN_JOY_SW 13   // apăsarea joystick-ului = „am văzut alarma”
#if LCD_I2C
  const byte STEP_PINS[4] = {9, 10, 12, 11};  // IN1..IN4 pe ULN2003
#else
  const byte STEP_PINS[4] = {9, 10, 6, 7};    // ia pinii cântarului (fără HX711)
#endif

const float DROPS_PER_ML = 20.0;   // scrie pe trusa de perfuzie
const float BAG_ML       = 500.0;  // volumul pungii puse
const float CAL_FACTOR   = 420.0;  // doar cu HX711
const int ANGLE_OPEN = 0, ANGLE_CLOSED = 90;   // calibrează (K2), servo
const long STEPS_CLOSED = 1200;    // calibrează (K2), pași de la deschis la închis
const int  START_POS = 50;         // poziția clemei la pornire, % închis
int   DROP_THR = 20;   // calibrează (K5)
int   AIR_THR  = 100;  // calibrează (K5)
int   LEAK_THR = 250;  // calibrează (K2): uscat ~0, ud peste 300
float EMPTY_ML = 20, LOW_ML = 60, OCCL_S = 45;
float INFIL_C = 1.5;   // cât se poate răci pielea față de început înainte de alarmă, °C

float base = 0, dropInterval = 0;
unsigned long lastDropMs = 0, lastDropUs = 0, drops = 0;
bool inDrop = false;
int airBase = 0, pos = START_POS;            // pos = cât de închisă e clema, 0–100 %
float leftMl = BAG_ML, flowW = 0, dpm = 0, targetMlH = 100;
long stepNow = 0, stepGoal = 0;
float Kp = 0.8, Ki = 0.05, integ = 0;   // reglajul PID
float tSite = NAN, tAmb = NAN, tBase = NAN, ambBase = NAN;  // temperaturi, °C
unsigned long tStart = 0;                // de când măsurăm pielea (pornire sau confirmare)

enum { OK, BAG_LOW, INFILTR, AIR, EMPTY, OCCLUSION, FREE_FLOW, LEAK };
const char* TXT[] = {"OK", "PUNGA ~GOALA", "INFILTRATIE?", "AER IN TUB!", "PUNGA GOALA!", "OCLUZIE!", "CURGERE LIBERA", "SCURGERE BRAT!"};
byte alarm = OK;
bool latched = false;

// ---------- clema: servo sau pas cu pas, aceeași comandă ----------
void setClamp(int p) {
  pos = constrain(p, 0, 100);
#if USE_STEPPER
  stepGoal = (long)pos * STEPS_CLOSED / 100;
#else
  servo.write(map(pos, 0, 100, ANGLE_OPEN, ANGLE_CLOSED));
#endif
}

void stepperRun() {                        // un pas la 3 ms, fără să blocheze
#if USE_STEPPER
  static unsigned long tStep = 0;
  static const byte SEQ[4][4] = {{1,0,0,1},{1,1,0,0},{0,1,1,0},{0,0,1,1}};
  if (micros() - tStep < 3000) return;
  tStep = micros();
  if (stepNow == stepGoal) {                // oprit: tăiem curentul, angrenajul ține poziția
    for (byte i = 0; i < 4; i++) digitalWrite(STEP_PINS[i], LOW);
    return;
  }
  stepNow += stepNow < stepGoal ? 1 : -1;
  byte ph = stepNow & 3;
  for (byte i = 0; i < 4; i++) digitalWrite(STEP_PINS[i], SEQ[ph][i]);
#endif
}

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

void readBag() {                           // cât a rămas în pungă, în ml (≈ grame)
#if HAS_SCALE
  if (scale.is_ready()) leftMl = scale.get_units(1);
#else
  leftMl = BAG_ML - drops / DROPS_PER_ML;  // fără cântar: din picăturile numărate
#endif
}

void readTemps() {                         // o dată pe secundă
#if SITE_TEMP == 1
  float t = ds.getTempCByIndex(0);         // rezultatul cererii de acum 1 s
  if (t > -50) tSite = t;
  ds.requestTemperatures();                // nu așteaptă: răspunsul vine până data viitoare
#elif SITE_TEMP == 2
  int a = analogRead(PIN_SITE);            // 5V ─ 10kΩ ─ A4 ─ NTC ─ GND
  if (a > 5 && a < 1018) {
    float r = 10000.0 * a / (1023 - a);
    tSite = 1.0 / (1.0 / 298.15 + log(r / 10000.0) / 3950.0) - 273.15;
  }
#endif
#if HAS_DHT
  static byte n = 0;
  if (++n % 2 == 0) { float a = dht.readTemperature(); if (!isnan(a)) tAmb = a; }  // DHT11: max o dată la 2 s
#endif
  // după 60 s pielea s-a încălzit sub senzor: acesta e punctul de plecare
  if (isnan(tBase) && !isnan(tSite) && millis() - tStart > 60000UL) { tBase = tSite; ambBase = tAmb; }
}

float expectedSite() {                     // cât ar trebui să aibă pielea, dacă nu curge nimic pe lângă
  if (isnan(tBase)) return NAN;
  float drift = (!isnan(tAmb) && !isnan(ambBase)) ? (tAmb - ambBase) * 0.3 : 0;  // camera s-a răcit sau încălzit
  return tBase + drift;
}

// ---------- alarme ----------
void setAlarm(byte a, bool closeTube) {
  if (a == alarm) return;
  alarm = a;
  if (closeTube) { setClamp(100); latched = true; }
  bool loud = a >= INFILTR;
  digitalWrite(PIN_BUZZ, loud ? HIGH : LOW);
#if USE_RELAY && !USE_STEPPER
  digitalWrite(PIN_RELAY, loud ? HIGH : LOW);
#endif
}

void checkSafety() {
  if (latched) return;
  float since = (millis() - lastDropMs) / 1000.0;
  float target = targetMlH * DROPS_PER_ML / 60.0;
  int airDelta = abs(analogRead(PIN_AIR) - airBase);
  if (airDelta > AIR_THR)                            setAlarm(AIR, true);
  else if (analogRead(PIN_LEAK) > LEAK_THR)          setAlarm(LEAK, true);
  else if (leftMl < EMPTY_ML)                        setAlarm(EMPTY, true);
  else if (pos <= 5 && since > OCCL_S)               setAlarm(OCCLUSION, false);
  else if (pos >= 95 && dpm > 1.5 * target)          setAlarm(FREE_FLOW, false);
  else if (expectedSite() - tSite > INFIL_C)         setAlarm(INFILTR, false);  // un singur semn: doar alarmă
  else if (leftMl < LOW_ML)                          setAlarm(BAG_LOW, false);
  else setAlarm(OK, false);
}

void ack() {                               // „am văzut alarma”
  if (alarm == EMPTY) drops = 0;           // pungă nouă (fără cântar)
  if (alarm == INFILTR) { tBase = NAN; tStart = millis(); }  // branulă mutată: măsurăm din nou
  latched = false; alarm = 255; setAlarm(OK, false);
  integ = 0; setClamp(START_POS);
}

void readCommands() {                      // de la laptop: „T120” = țintă 120 ml/h, „A” = confirmare
  static char buf[12]; static byte n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') {
      buf[n] = 0;
      if (buf[0] == 'T') targetMlH = constrain(atof(buf + 1), 20, 250);
      if (buf[0] == 'A' && alarm != OK) ack();
      n = 0;
    } else if (n < sizeof(buf) - 1) buf[n++] = c;
  }
}

// ---------- reglaj ----------
void pidStep(float dt) {                  // la 2 secunde
  float target = targetMlH * DROPS_PER_ML / 60.0;
  float err = dpm - target;               // prea repede → închide mai mult
  if (abs(err) < 2) return;               // bandă moartă: clema nu tremură
  integ = constrain(integ + err * dt, -1000, 1000);
  setClamp((int)(START_POS + Kp * err + Ki * integ));
}

void readJoystick() {                     // la 200 ms
  int y = analogRead(PIN_JOY_Y);
  if (y < 300) targetMlH += 5;            // sus (dacă e invers la voi, schimbați + cu -)
  if (y > 700) targetMlH -= 5;            // jos
  targetMlH = constrain(targetMlH, 20, 250);
}

void showLcd() {
  char l1[17], l2[17];
  snprintf(l1, 17, "%3d/%3d ml/h %2d", (int)(dpm * 60 / DROPS_PER_ML), (int)targetMlH, pos);
  if (alarm == OK) snprintf(l2, 17, "Punga: %4d ml  ", (int)leftMl);
  else             snprintf(l2, 17, "%-16s", TXT[alarm]);
  lcd.setCursor(0, 0); lcd.print(l1);
  lcd.setCursor(0, 1); lcd.print(l2);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUZZ, OUTPUT); pinMode(PIN_JOY_SW, INPUT_PULLUP);
#if USE_RELAY && !USE_STEPPER
  pinMode(PIN_RELAY, OUTPUT);
#endif
#if LCD_I2C
  lcd.init(); lcd.backlight();
#else
  lcd.begin(16, 2);
#endif
#if SITE_TEMP == 1
  ds.begin(); ds.setWaitForConversion(false); ds.requestTemperatures();
#endif
#if HAS_DHT
  dht.begin();
#endif
#if HAS_SCALE
  scale.begin(PIN_HX_DT, PIN_HX_SCK); scale.set_scale(CAL_FACTOR); scale.tare();  // FĂRĂ pungă!
#endif
#if USE_STEPPER
  for (byte i = 0; i < 4; i++) pinMode(STEP_PINS[i], OUTPUT);
  stepNow = 0;                              // porniți cu clema deschisă de mână (K2)
#else
  servo.attach(PIN_SERVO);
#endif
  setClamp(START_POS);
  base = analogRead(PIN_DROP);
  lcd.print("Agata punga..."); delay(8000);   // 8 s să agățați punga și să umpleți tubul
  airBase = analogRead(PIN_AIR);              // tubul trebuie să fie plin acum
  tStart = millis();
}

void loop() {
  sampleDrop();
  stepperRun();
  static unsigned long t10 = 0, tPid = 0, tLcd = 0, tW = 0, tJoy = 0, tTemp = 0;
  static float wPrev = 0;
  unsigned long now = millis();

  if (now - t10 >= 100) {                  // 10 ori pe secundă
    t10 = now;
    readBag();
    dpm = dropsPerMin();
    checkSafety();
    Serial.print(dpm); Serial.print(',');  Serial.print(leftMl); Serial.print(',');
    Serial.print(flowW); Serial.print(','); Serial.print(abs(analogRead(PIN_AIR) - airBase)); Serial.print(',');
    Serial.print(pos); Serial.print(','); Serial.print(targetMlH); Serial.print(',');
    Serial.print(alarm); Serial.print(','); Serial.print(analogRead(PIN_LEAK)); Serial.print(',');
    Serial.print(tSite); Serial.print(','); Serial.println(expectedSite());   // „nan” până avem valori
  }
  if (now - tW >= 5000) {                  // debit din cântar, la 5 s (fără cântar rămâne 0)
#if HAS_SCALE
    if (tW) flowW = 0.8 * flowW + 0.2 * ((wPrev - leftMl) / 5.0 * 3600.0);
#endif
    wPrev = leftMl; tW = now;
  }
  if (now - tJoy >= 200) { tJoy = now; readJoystick(); }
  if (now - tTemp >= 1000) { tTemp = now; readTemps(); }
  readCommands();
  if (now - tPid >= 2000) { tPid = now; if (!latched) pidStep(2.0); }
  if (now - tLcd >= 500)  { tLcd = now; showLcd(); }
  if (digitalRead(PIN_JOY_SW) == LOW && alarm != OK) ack();
}

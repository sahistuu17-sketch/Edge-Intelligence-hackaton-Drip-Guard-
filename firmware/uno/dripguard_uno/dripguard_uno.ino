// DripGuard Etapa 1 — Arduino Uno R3
#include <Servo.h>
#include <HX711.h>
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

#define PIN_DROP   A0
#define PIN_AIR    A1
#define PIN_POT    A2
#define PIN_HX_DT  4
#define PIN_HX_SCK 5
#define PIN_BTN    7
#define PIN_BUZZ   8
#define PIN_SERVO  9

const float DROPS_PER_ML = 20.0;   // scrie pe trusa de perfuzie
const float CAL_FACTOR   = 420.0;  // calibrează (U7)
const int ANGLE_OPEN = 0, ANGLE_CLOSED = 90, ANGLE_START = 45;  // calibrează (U5)
int   DROP_THR = 20;   // calibrează (U4)
int   AIR_THR  = 100;  // calibrează (U4)
float EMPTY_G = 40, LOW_G = 100, OCCL_S = 45;

LiquidCrystal_I2C lcd(0x27, 16, 2);  // dacă nu merge, încearcă 0x3F
Servo servo;
HX711 scale;

float base = 0, dropInterval = 0;
unsigned long lastDropMs = 0, lastDropUs = 0;
bool inDrop = false;
int airBase = 0, angle = ANGLE_START;
float weightG = 0, flowW = 0, dpm = 0, targetMlH = 100;

enum { OK, BAG_LOW, AIR, EMPTY, OCCLUSION, FREE_FLOW };
const char* TXT[] = {"OK", "PUNGA ~GOALA", "AER IN TUB!", "PUNGA GOALA!", "OCLUZIE!", "CURGERE LIBERA"};
byte alarm = OK;
bool latched = false;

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
    lastDropUs = now; lastDropMs = millis();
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

void setAlarm(byte a, bool closeTube) {
  if (a == alarm) return;
  alarm = a;
  if (closeTube) { angle = ANGLE_CLOSED; servo.write(angle); latched = true; }
  digitalWrite(PIN_BUZZ, a >= AIR ? HIGH : LOW);
}

void checkSafety() {
  if (latched) return;
  float since = (millis() - lastDropMs) / 1000.0;
  float target = targetMlH * DROPS_PER_ML / 60.0;
  int airDelta = abs(analogRead(PIN_AIR) - airBase);
  if (airDelta > AIR_THR)                                   setAlarm(AIR, true);
  else if (weightG < EMPTY_G)                               setAlarm(EMPTY, true);
  else if (angle <= ANGLE_OPEN + 5 && since > OCCL_S)       setAlarm(OCCLUSION, false);
  else if (angle >= ANGLE_CLOSED - 5 && dpm > 1.5 * target) setAlarm(FREE_FLOW, false);
  else if (weightG < LOW_G)                                 setAlarm(BAG_LOW, false);
  else { alarm = OK; digitalWrite(PIN_BUZZ, LOW); }
}

float Kp = 0.8, Ki = 0.05, integ = 0;
void pidStep(float dt) {                  // la 2 secunde
  float target = targetMlH * DROPS_PER_ML / 60.0;
  float err = dpm - target;               // prea repede → închide
  if (abs(err) < 2) return;               // bandă moartă: servo-ul nu tremură
  integ = constrain(integ + err * dt, -300, 300);
  angle = constrain((int)(ANGLE_START + Kp * err + Ki * integ), ANGLE_OPEN, ANGLE_CLOSED);
  servo.write(angle);
}

void showLcd() {
  char l1[17], l2[17];
  snprintf(l1, 17, "%3d/%3d ml/h %2d", (int)(dpm * 60 / DROPS_PER_ML), (int)targetMlH, angle);
  if (alarm == OK) snprintf(l2, 17, "Punga: %4d g   ", (int)weightG);
  else             snprintf(l2, 17, "%-16s", TXT[alarm]);
  lcd.setCursor(0, 0); lcd.print(l1);
  lcd.setCursor(0, 1); lcd.print(l2);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BUZZ, OUTPUT); pinMode(PIN_BTN, INPUT_PULLUP);
  lcd.init(); lcd.backlight();
  scale.begin(PIN_HX_DT, PIN_HX_SCK); scale.set_scale(CAL_FACTOR); scale.tare();  // FĂRĂ pungă!
  servo.attach(PIN_SERVO); servo.write(ANGLE_START);
  base = analogRead(PIN_DROP);
  lcd.print("Agata punga..."); delay(8000);   // 8 s să agățați punga și să umpleți tubul
  airBase = analogRead(PIN_AIR);              // tubul trebuie să fie plin acum
}

void loop() {
  sampleDrop();
  static unsigned long t10 = 0, tPid = 0, tLcd = 0, tW = 0;
  static float wPrev = 0;
  unsigned long now = millis();

  if (now - t10 >= 100) {                  // 10 ori pe secundă
    t10 = now;
    if (scale.is_ready()) weightG = scale.get_units(1);
    targetMlH = map(analogRead(PIN_POT), 0, 1023, 20, 250);
    dpm = dropsPerMin();
    checkSafety();
    Serial.print(dpm); Serial.print(',');  Serial.print(weightG); Serial.print(',');
    Serial.print(flowW); Serial.print(','); Serial.print(abs(analogRead(PIN_AIR) - airBase)); Serial.print(',');
    Serial.print(angle); Serial.print(','); Serial.print(targetMlH); Serial.print(',');
    Serial.println(alarm);
  }
  if (now - tW >= 5000) {                  // debit din greutate, la 5 s
    if (tW) flowW = 0.8 * flowW + 0.2 * ((wPrev - weightG) / 5.0 * 3600.0);
    wPrev = weightG; tW = now;
  }
  if (now - tPid >= 2000) { tPid = now; if (!latched) pidStep(2.0); }
  if (now - tLcd >= 500)  { tLcd = now; showLcd(); }
  if (digitalRead(PIN_BTN) == LOW) {       // „am văzut alarma”
    alarm = OK; latched = false; digitalWrite(PIN_BUZZ, LOW);
    angle = ANGLE_START; servo.write(angle); integ = 0;
  }
}
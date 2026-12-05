#include <dummy.h>

// DripGuard v0.1 — ESP32-S3, Arduino core 3.x
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <WebSocketsServer.h>
#include <ESP32Servo.h>
//#include "HX711.h"

// ---------- pini ----------
#define PIN_DROP      1
#define PIN_AIR       2
#define PIN_HX_DT     4
#define PIN_HX_SCK    5
#define PIN_NTC_SITE  6
#define PIN_NTC_REF   7
#define PIN_Z_SENSE   8
#define PIN_Z_DRIVE   9
#define PIN_SERVO    15
#define PIN_BUZZ     16
#define PIN_BTN       0
#define LOG_CSV       1      // 1 = trimite CSV pe Serial (colectare date)

// ---------- configurare ----------
// Wi-Fi și topicul ntfy stau în secrets.h (copiază secrets.example.h -> secrets.h).
// secrets.h e în .gitignore, deci parola hotspot-ului nu ajunge pe GitHub.
#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif
const float DROPS_PER_ML = 20.0;   // scris pe trusa de perfuzie
float targetMlH = 100.0;            // debitul dorit
const int ANGLE_OPEN = 0, ANGLE_CLOSED = 90, ANGLE_START = 45;
const float CAL_FACTOR = 420.0;     // calibrează: HX711

// ---------- praguri (calibrează pe banc) ----------
float DROP_THR   = 60;    // unități ADC față de baseline
float AIR_THR    = 300;   // abatere față de „tub plin”
float EMPTY_G    = 40;    // grame rămase = pungă goală
float LOW_G      = 100;   // avertizare
float OCCL_S     = 45;    // secunde fără picături cu servo deschis
float DT_INFILTR = 1.5;   // °C, referință minus branulă
float Z_DROP_PCT = 15;    // % scădere a amplitudinii față de baseline
float Z_OPEN     = 1800;  // amplitudine cu electrodul în aer


Servo servo;
WebSocketsServer ws(81);

// ---------- numărare picături (nucleul 0, ~1 kHz) ----------
volatile float    dropInterval = 0;  // s, mediat
volatile uint32_t lastDropMs = 0, dropCount = 0;

void dropTask(void*) {
  float base = analogRead(PIN_DROP);
  bool inDrop = false;
  uint32_t lastUs = 0;
  for (;;) {
    int v = analogRead(PIN_DROP);
    float d = fabsf(v - base);
    if (!inDrop) base += 0.002f * (v - base);       // baseline lent
    uint32_t now = micros();
    if (!inDrop && d > DROP_THR && now - lastUs > 80000) {  // 80 ms refractar
      inDrop = true;
      if (lastUs) {
        float iv = (now - lastUs) / 1e6f;
        dropInterval = dropInterval == 0 ? iv : 0.7f * dropInterval + 0.3f * iv;
      }
      lastUs = now; lastDropMs = millis(); dropCount++;
    } else if (inDrop && d < DROP_THR * 0.5f) {
      inDrop = false;
    }
    vTaskDelay(1);
  }
}

float dropsPerMin() {
  if (lastDropMs == 0) return 0;
  float since = (millis() - lastDropMs) / 1000.0f;
  float iv = max((float)dropInterval, since);   // dacă se opresc, debitul scade
  return iv > 0 ? 60.0f / iv : 0;
}

// ---------- senzori lenți ----------
float ntcC(int pin) {
  float mv = analogReadMilliVolts(pin);
  float r = 10000.0f * mv / (3300.0f - mv);       // NTC la GND, 10k la 3V3
  float tK = 1.0f / (1.0f / 298.15f + logf(r / 10000.0f) / 3950.0f);
  return tK - 273.15f;
}

float zAmp() {                 // mai mic = impedanță mai mică
  long hi = 0, lo = 0;
  for (int i = 0; i < 32; i++) {   // 32 de perioade la 1 kHz
    digitalWrite(PIN_Z_DRIVE, HIGH); delayMicroseconds(400); hi += analogRead(PIN_Z_SENSE); delayMicroseconds(100);
    digitalWrite(PIN_Z_DRIVE, LOW);  delayMicroseconds(400); lo += analogRead(PIN_Z_SENSE); delayMicroseconds(100);
  }
  return (hi - lo) / 32.0f;
}

// ---------- stare ----------
float weightG = 0, flowWmlH = 0, airBase = 0, airDelta = 0;
float tSite = 0, tRef = 0, zA = 0, zBase = 0, dpm = 0;
int servoAngle = ANGLE_START;

enum Alarm { OK, BAG_LOW, AIR, EMPTY, OCCLUSION, FREE_FLOW, INFILTRATION, LINE_PULLED };
const char* ALARM_TXT[] = {"OK", "Punga aproape goala", "AER IN TUB", "PUNGA GOALA",
                           "OCLUZIE", "CURGERE LIBERA", "POSIBILA INFILTRATIE", "LINIE SMULSA"};
Alarm curAlarm = OK;
bool latched = false;   // alarmă care a închis tubul, așteaptă confirmare

void notifyPhone(const char* msg) {
  if (WiFi.status() != WL_CONNECTED) return;
  WiFiClientSecure c; c.setInsecure();
  HTTPClient http;
  http.begin(c, NTFY_URL);
  http.addHeader("Title", "DripGuard");
  http.addHeader("Priority", "urgent");
  http.POST(msg);
  http.end();
}

void raiseAlarm(Alarm a, bool closeTube) {
  if (a == curAlarm) return;               // deja raportată
  curAlarm = a;
  if (closeTube) { servoAngle = ANGLE_CLOSED; servo.write(servoAngle); latched = true; }
  digitalWrite(PIN_BUZZ, a >= AIR ? HIGH : LOW);
  notifyPhone(ALARM_TXT[a]);
}

void ackAlarm() {                         // butonul BOOT
  curAlarm = OK; latched = false;
  digitalWrite(PIN_BUZZ, LOW);
  zBase = zAmp();
}

// ---------- PID debit ----------
float Kp = 0.8, Ki = 0.05, Kd = 0.0, integ = 0, prevErr = 0;

void pidStep(float dt) {
  float target = targetMlH * DROPS_PER_ML / 60.0f;   // picături/min
  float err = dpm - target;                           // prea repede → închide
  integ = constrain(integ + err * dt, -300.0f, 300.0f);
  float der = (err - prevErr) / dt; prevErr = err;
  float out = ANGLE_START + Kp * err + Ki * integ + Kd * der;
  servoAngle = constrain((int)out, ANGLE_OPEN, ANGLE_CLOSED);
  servo.write(servoAngle);
}

// ---------- praguri de siguranță (10 Hz) ----------
void checkSafety() {
  float since = (millis() - lastDropMs) / 1000.0f;
  float target = targetMlH * DROPS_PER_ML / 60.0f;
  if (latched) return;
  if (airDelta > AIR_THR)                                         raiseAlarm(AIR, true);
  else if (weightG < EMPTY_G)                                     raiseAlarm(EMPTY, true);
  else if (zA > Z_OPEN)                                           raiseAlarm(LINE_PULLED, true);
  else if (servoAngle <= ANGLE_OPEN + 5 && since > OCCL_S)        raiseAlarm(OCCLUSION, false);
  else if (servoAngle >= ANGLE_CLOSED - 5 && dpm > 1.5f * target) raiseAlarm(FREE_FLOW, false);
  else if (tRef - tSite > DT_INFILTR && zA < zBase * (1 - Z_DROP_PCT / 100)) raiseAlarm(INFILTRATION, false);
  else if (weightG < LOW_G)                                       raiseAlarm(BAG_LOW, false);
  else if (curAlarm != OK && curAlarm != INFILTRATION)            { curAlarm = OK; digitalWrite(PIN_BUZZ, LOW); }
}

void readSensors() {
  static uint8_t n = 0;
  static float wPrev = 0; static uint32_t tPrev = 0;
  if (scale.is_ready()) weightG = scale.get_units(1);
  if (millis() - tPrev >= 5000) {                     // debit din greutate
    if (tPrev) flowWmlH = 0.8f * flowWmlH + 0.2f * ((wPrev - weightG) / 5.0f * 3600.0f);
    wPrev = weightG; tPrev = millis();
  }
  airDelta = fabsf(analogRead(PIN_AIR) - airBase);
  tSite = ntcC(PIN_NTC_SITE); tRef = ntcC(PIN_NTC_REF);
  if (++n % 10 == 0) zA = zAmp();                     // o dată pe secundă
  dpm = dropsPerMin();
}

void logCsv() {   // 10 Hz, doar numere: formatul cerut de Edge Impulse
  Serial.printf("%.2f,%.1f,%.1f,%.0f,%.2f,%.2f,%.0f,%d\n",
    dpm, weightG, flowWmlH, airDelta, tSite, tRef, zA, servoAngle);
}

void broadcast() {   // 2 Hz, pentru dashboard
  char b[300];
  snprintf(b, sizeof(b),
    "{\"dpm\":%.1f,\"mlh\":%.0f,\"flowW\":%.0f,\"w\":%.0f,\"air\":%.0f,\"tS\":%.2f,\"tR\":%.2f,"
    "\"z\":%.0f,\"zB\":%.0f,\"ang\":%d,\"alarm\":\"%s\",\"target\":%.0f}",
    dpm, dpm * 60 / DROPS_PER_ML, flowWmlH, weightG, airDelta, tSite, tRef,
    zA, zBase, servoAngle, ALARM_TXT[curAlarm], targetMlH);
  ws.broadcastTXT(b);
}

void onWs(uint8_t id, WStype_t type, uint8_t* p, size_t len) {
  if (type == WStype_TEXT) {                  // comenzi de la dashboard
    String s((char*)p, len);
    if (s.startsWith("target:")) targetMlH = s.substring(7).toFloat();
    if (s == "ack") ackAlarm();
  }
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  pinMode(PIN_Z_DRIVE, OUTPUT); pinMode(PIN_BUZZ, OUTPUT); pinMode(PIN_BTN, INPUT_PULLUP);
  scale.begin(PIN_HX_DT, PIN_HX_SCK); scale.set_scale(CAL_FACTOR); scale.tare();  // fără pungă!
  servo.setPeriodHertz(50); servo.attach(PIN_SERVO, 500, 2400); servo.write(ANGLE_START);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  ws.begin(); ws.onEvent(onWs);
  xTaskCreatePinnedToCore(dropTask, "drop", 4096, NULL, 3, NULL, 0);
  delay(500);
  airBase = analogRead(PIN_AIR);   // tubul trebuie să fie plin la pornire
  zBase = zAmp();
}

void loop() {
  ws.loop();
  static uint32_t t10 = 0, tPid = 0, tWs = 0;
  uint32_t now = millis();
  if (now - t10 >= 100)  { t10 = now; readSensors(); checkSafety(); if (LOG_CSV) logCsv(); }
  if (now - tPid >= 2000) { tPid = now; if (!latched) pidStep(2.0f); }
  if (now - tWs >= 500)  { tWs = now; broadcast(); }
  if (digitalRead(PIN_BTN) == LOW) ackAlarm();
}
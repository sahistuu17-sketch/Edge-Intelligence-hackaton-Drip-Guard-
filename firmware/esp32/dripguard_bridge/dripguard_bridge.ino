// DripGuard v3 — ESP32 „bridge”: PREDICT + alertă. Lucrează lângă Arduino Uno (dripguard_uno_kit v3).
//
//   Uno (dripguard_uno_kit) = DETECT + ACT: picături, clemă (PID pe debit și pe volum), buzzer, LCD.
//                             Doar el închide clema, după praguri fixe.
//   ESP32 (acest sketch)    = PREDICT, pe cip, fără internet:
//       - în câte minute se termină punga și doza;
//       - în câte minute clema ajunge complet deschisă = „ridicați punga” ÎNAINTE ca debitul să scadă;
//       - precizia: cât a intrat față de cât trebuia (%);
//       - AI (RandomForest) care recunoaște din timp: branula se înfundă, tub îndoit, punga coborâtă, pacient mișcat.
//     Wi-Fi: dashboard (WebSocket port 81) și alertă pe telefon (ntfy). AI-ul DOAR avertizează, nu mișcă clema.
//   Fără senzori de temperatură din 5 dec seara (feedbackul chirurgului).
//
// Legături (hardware/wiring/breadboard_placa3_esp32s3_v3_flux.png):
//   Uno D1 (TX, 5 V) -> 1 kΩ -> RX ESP32 -> 2 kΩ -> GND   (divizor: ESP32 suportă doar 3,3 V!)
//   TX ESP32 -> Uno D6                                     (comenzi T / D / A; 3,3 V e citit corect de Uno)
//   GND ESP32 <-> GND Uno                                  (obligatoriu)
//   S3: RX = GPIO18, TX = GPIO17, LED = GPIO2.  ESP32 clasic: RX = GPIO16, TX = GPIO17, LED = 2.
//
// Arduino IDE: placa „ESP32S3 Dev Module” (sau „ESP32 Dev Module”), core „esp32 by Espressif” 3.x.
// Bibliotecă: „WebSockets” (Markus Sattler). Atât.
// Copiați secrets.example.h ca secrets.h și completați hotspot-ul și adresa ntfy. secrets.h nu se urcă pe GitHub.
// Pe USB, ESP32 retrimite linia Uno-ului: pe ea rulează ml/laptop_ai.py collect / run (Plan B).

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <WebSocketsServer.h>
#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif
#include "dg_features.h"
#include "dg_model.h"   // generat cu: python ml/laptop_ai.py export

// ---------- configurare ----------
const float ML_MIN_CONF = 0.70;   // alertă AI doar peste 70 % (ca pe laptop)
const float EMPTY_ML    = 15;     // ca în sketch-ul Uno
const float RAISE_WARN_MIN = 15;  // „ridicați punga” când clema ajunge complet deschisă în mai puțin de atât

#if CONFIG_IDF_TARGET_ESP32S3
  #define PIN_UNO_RX 18
  #define PIN_UNO_TX 17
  #define PIN_LED    2     // LED extern + 220 Ω (pe S3, LED-ul de pe placă e RGB)
#else
  #define PIN_UNO_RX 16
  #define PIN_UNO_TX 17
  #define PIN_LED    2
#endif

// aceeași ordine ca TXT[] din sketch-ul Uno și ALARMS din laptop_ai.py
const char* const ALARM_TXT[] = {"OK", "PUNGA ~GOALA", "DEBIT MIC:RIDICA", "DOZA TERMINATA", "AER IN TUB!" /* nefolosit din 6 dec */,
                                 "PUNGA GOALA!", "PERFUZIE OPRITA", "CURGERE LIBERA"};
const int N_ALARMS = sizeof(ALARM_TXT) / sizeof(ALARM_TXT[0]);
enum { C_DOSE, C_LEFT, C_MLH, C_TARGET, C_POS, C_ALARM, C_AIR, C_GIVEN, C_PLAN, C_SINCE };

HardwareSerial UnoSer(1);   // DOAR RX: datele de la Uno D1, 115200
HardwareSerial UnoCmd(2);   // DOAR TX: comenzi spre Uno D6 (SoftwareSerial pe Uno = 9600!)
WebSocketsServer ws(81);

// ---------- stare ----------
MlRow win[ML_WIN];             // ultimele 20 s, buffer circular
int winHead = 0, winCount = 0;
unsigned long rowsSeen = 0, lastUnoMs = 0;
MlRow cur;
bool haveRow = false;
const char* mlClass = "se incalzeste";
float mlConf = 0;
const char* lastMlAlert = "normal";
int lastAlarm = 0;
unsigned long alarmSentMs[16];     // ultima notificare trimisă pentru fiecare alarmă (anti-spam)
// pentru „ridicați punga”: poziția clemei la fiecare 10 s, ultimele 5 minute
#define POS_N 30
float posHist[POS_N]; int posHead = 0, posCount = 0;
float raiseIn = NAN;           // minute până la clemă complet deschisă
bool raiseWarned = false;

// ---------- alerta pe telefon, pe un fir separat (nu blochează citirea Uno-ului) ----------
struct Note { char title[48]; char body[140]; };
QueueHandle_t notes;

void notifyTask(void*) {
  Note n;
  for (;;) {
    if (xQueueReceive(notes, &n, portMAX_DELAY) != pdTRUE) continue;
    if (WiFi.status() != WL_CONNECTED) { Serial.println("# ntfy: fara Wi-Fi, alerta doar locala"); continue; }
    WiFiClientSecure c; c.setInsecure();
    HTTPClient http;
    http.begin(c, NTFY_URL);
    http.addHeader("Title", n.title);      // doar ASCII în titlu
    http.addHeader("Priority", "urgent");
    int code = http.POST((uint8_t*)n.body, strlen(n.body));
    http.end();
    Serial.printf("# ntfy: %s -> %d\n", n.title, code);
  }
}

void notify(const char* title, const char* body) {
  Note n;
  strlcpy(n.title, title, sizeof(n.title));
  strlcpy(n.body, body, sizeof(n.body));
  xQueueSend(notes, &n, 0);                // dacă coada e plină, o pierdem: nu blocăm
}

// ---------- predicții simple (fără AI): timp rămas, precizie, „ridicați punga” ----------
float etaBagMin()  { float q = cur.v[C_MLH]; return q > 5 ? (cur.v[C_LEFT] - EMPTY_ML) / q * 60 : NAN; }
float etaDoseMin() {
  float q = cur.v[C_MLH], d = cur.v[C_DOSE];
  if (d <= 0 || q <= 5) return NAN;
  return max(0.0f, d - cur.v[C_GIVEN]) / q * 60;
}
float accuracyPct() { float p = cur.v[C_PLAN]; return p >= 5 ? (cur.v[C_GIVEN] - p) / p * 100 : NAN; }

// Dreapta prin pozițiile clemei din ultimele 5 minute. Dacă se deschide constant (punga se golește,
// presiunea scade, vena „strânge”), estimăm când ajunge la 0 % = nu mai poate ține debitul.
void updateRaise() {
  posHist[posHead] = cur.v[C_POS]; posHead = (posHead + 1) % POS_N;
  if (posCount < POS_N) posCount++;
  raiseIn = NAN;
  if (posCount < 6 || cur.v[C_ALARM] >= 3) return;   // minim 1 minut de date, fără alarmă care închide
  double sx = 0, sy = 0, sxx = 0, sxy = 0;
  int start = (posHead - posCount + POS_N) % POS_N;
  for (int i = 0; i < posCount; i++) {
    double x = i * 10.0 / 60.0, y = posHist[(start + i) % POS_N];   // x în minute
    sx += x; sy += y; sxx += x * x; sxy += x * y;
  }
  double slope = (posCount * sxy - sx * sy) / (posCount * sxx - sx * sx);   // % pe minut
  if (slope < -0.3) {
    float m = cur.v[C_POS] / -slope;
    if (m < 60) raiseIn = m;
  }
  if (!isnan(raiseIn) && raiseIn < RAISE_WARN_MIN && !raiseWarned) {
    char body[140];
    snprintf(body, sizeof(body), "Clema se deschide constant: in ~%.0f min nu mai poate tine debitul. Ridicati punga sau verificati branula.", raiseIn);
    notify("DripGuard: ridicati punga", body);
    raiseWarned = true;
  }
  if (isnan(raiseIn) || raiseIn > 2 * RAISE_WARN_MIN) raiseWarned = false;
}

// ---------- AI ----------
void runAi() {
  float f[ML_N_FEAT];
  mlFeatures(win, winHead, f);             // winHead = cel mai vechi rând când bufferul e plin
  int c = mlPredict(f, &mlConf);
  mlClass = ML_CLASSES[c];
  bool sure = mlConf >= ML_MIN_CONF;
  bool problem = sure && strcmp(mlClass, "normal") != 0;
  digitalWrite(PIN_LED, problem ? HIGH : LOW);
  if (problem && strcmp(mlClass, lastMlAlert) != 0) {
    char body[140];
    snprintf(body, sizeof(body), "AI pe dispozitiv: posibil %s (%.0f%%). Doar avertizare, clema nu a fost atinsa.", mlClass, mlConf * 100);
    notify("DripGuard: verificati perfuzia", body);
  }
  if (sure) lastMlAlert = mlClass;
  Serial.printf("# AI: %s %.2f\n", mlClass, mlConf);
}

// ---------- datele de la Uno ----------
bool parseLine(char* s, MlRow& r) {        // „dozaMl,restMl,mlh,tinta,pozitie,alarma,aer,datMl,planMl,secFaraPicatura”
  int n = 0;
  char* p = s;
  while (n < ML_COLS) {
    char* end;
    r.v[n] = strtof(p, &end);
    if (end == p) return false;
    n++;
    p = end;
    if (*p == ',') p++;
    else break;
  }
  return n == ML_COLS;
}

void onUnoRow(MlRow& r) {
  cur = r; haveRow = true; lastUnoMs = millis();
  win[winHead] = r;
  winHead = (winHead + 1) % ML_WIN;
  if (winCount < ML_WIN) winCount++;
  rowsSeen++;
  for (int i = 0; i < ML_COLS; i++) {      // linia pe USB, pentru laptop_ai.py collect / run
    Serial.print(r.v[i], 2);
    Serial.print(i < ML_COLS - 1 ? ',' : '\n');
  }
  int a = (int)r.v[C_ALARM];
  // aceeași alarmă cel mult o dată la 2 minute (o alarmă care „pâlpâie” nu umple telefonul)
  if (a != lastAlarm && a >= 2 && a < N_ALARMS && a < 16 &&
      (alarmSentMs[a] == 0 || millis() - alarmSentMs[a] > 120000UL)) {
    alarmSentMs[a] = millis() | 1;
    char title[48];
    snprintf(title, sizeof(title), "ALARMA: %s", ALARM_TXT[a]);
    notify(title, "Dispozitivul a reactionat local (praguri fixe). Verificati perfuzia.");
  }
  lastAlarm = a;
  if (rowsSeen % 100 == 0) updateRaise();                   // la 10 s
  if (winCount == ML_WIN && rowsSeen % 20 == 0) runAi();   // o predicție la 2 s, pe ultimele 20 s
}

void readUno() {
  static char buf[128];
  static int n = 0;
  while (UnoSer.available()) {
    char c = UnoSer.read();
    if (c == '\n') {
      buf[n] = 0; n = 0;
      MlRow r;
      if (parseLine(buf, r)) onUnoRow(r);
    } else if (c != '\r' && n < (int)sizeof(buf) - 1) buf[n++] = c;
    else if (n >= (int)sizeof(buf) - 1) n = 0;   // linie stricată: o aruncăm
  }
}

// ---------- dashboard ----------
void jnum(char* out, size_t sz, float v) {   // NaN devine null, altfel JSON-ul e invalid
  if (isnan(v)) strlcpy(out, "null", sz); else snprintf(out, sz, "%.1f", v);
}

void broadcast() {                         // de 2 ori pe secundă
  char b[520], acc[16], eb[16], ed[16], ri[16];
  bool stale = !haveRow || millis() - lastUnoMs > 2000;
  int a = (int)cur.v[C_ALARM];
  const char* alarm = stale ? "FARA DATE DE LA UNO" : (a >= 0 && a < N_ALARMS ? ALARM_TXT[a] : "?");
  jnum(acc, sizeof(acc), accuracyPct()); jnum(eb, sizeof(eb), etaBagMin());
  jnum(ed, sizeof(ed), etaDoseMin());    jnum(ri, sizeof(ri), raiseIn);
  snprintf(b, sizeof(b),
    "{\"dose\":%.0f,\"left\":%.1f,\"mlh\":%.1f,\"target\":%.0f,\"pos\":%.0f,\"alarm\":\"%s\",\"air\":%.0f,"
    "\"given\":%.1f,\"plan\":%.1f,\"since\":%.1f,\"acc\":%s,\"etaBag\":%s,\"etaDose\":%s,\"raiseIn\":%s,"
    "\"ml\":\"%s\",\"mlc\":%.2f,\"sim\":false}",
    cur.v[C_DOSE], cur.v[C_LEFT], cur.v[C_MLH], cur.v[C_TARGET], cur.v[C_POS], alarm, cur.v[C_AIR],
    cur.v[C_GIVEN], cur.v[C_PLAN], cur.v[C_SINCE], acc, eb, ed, ri, mlClass, mlConf);
  ws.broadcastTXT(b);
}

void onWs(uint8_t id, WStype_t type, uint8_t* p, size_t len) {
  if (type != WStype_TEXT) return;
  String s((char*)p, len);
  if (s.startsWith("target:")) {           // ținta merge la Uno; Uno o limitează la 20–250 ml/h
    UnoCmd.printf("T%ld\n", (long)s.substring(7).toInt());
  } else if (s.startsWith("dose:")) {      // „dose:100,60” = 100 ml în 60 min
    UnoCmd.printf("D%s\n", s.substring(5).c_str());
  } else if (s == "ack") {                 // „am văzut alarma”
    UnoCmd.print("A\n");
    lastMlAlert = "normal"; posCount = 0; raiseWarned = false;
  }
}

// Comenzi venite pe USB (dashboard/demo_live.html sau ml/laptop_ai.py run): T, D, A, S, E merg mai departe la Uno.
void readUsbCmds() {
  static char b[20]; static uint8_t n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') { if (n < sizeof(b) - 1) b[n++] = c; continue; }
    b[n] = 0; n = 0;
    if ((b[0] == 'T' || b[0] == 'D' || b[0] == 'S' || b[0] == 'E') && b[1]) { UnoCmd.print(b); UnoCmd.print('\n'); }   // S/E = mod demo fără perfuzie
    else if (b[0] == 'A' && !b[1]) UnoCmd.print("A\n");
  }
}

void setup() {
  Serial.begin(115200);
  UnoSer.setRxBufferSize(2048);            // ~6 s de date, dacă loop-ul întârzie
  UnoSer.begin(115200, SERIAL_8N1, PIN_UNO_RX, -1);   // Uno trimite la 115200 (Serial hardware)
  UnoCmd.begin(9600, SERIAL_8N1, -1, PIN_UNO_TX);     // Uno citește pe D6 cu SoftwareSerial la 9600
  pinMode(PIN_LED, OUTPUT);
  for (int i = 0; i < ML_WIN; i++) for (int j = 0; j < ML_COLS; j++) win[i].v[j] = 0;
  for (int j = 0; j < ML_COLS; j++) cur.v[j] = 0;
  notes = xQueueCreate(6, sizeof(Note));
  xTaskCreatePinnedToCore(notifyTask, "ntfy", 8192, NULL, 1, NULL, 0);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);        // nu așteptăm: AI-ul și alertele locale merg și fără Wi-Fi
  ws.begin(); ws.onEvent(onWs);
  Serial.println("# DripGuard v3 ESP32 pornit. Astept datele de la Uno pe GPIO" + String(PIN_UNO_RX));
}

void loop() {
  ws.loop();
  readUno();
  readUsbCmds();
  static unsigned long tB = 0, tW = 0;
  static bool wasOnline = false;
  unsigned long now = millis();
  if (now - tB >= 500) { tB = now; broadcast(); }
  if (now - tW >= 10000 || (WiFi.status() == WL_CONNECTED) != wasOnline) {
    tW = now;
    wasOnline = WiFi.status() == WL_CONNECTED;
    if (wasOnline) Serial.printf("# Wi-Fi OK. Dashboard: dashboard/index.html?ip=%s\n", WiFi.localIP().toString().c_str());
    else Serial.println("# Wi-Fi: ma conectez la hotspot...");
  }
}

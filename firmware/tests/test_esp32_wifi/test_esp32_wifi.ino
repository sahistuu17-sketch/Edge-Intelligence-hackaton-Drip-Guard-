// TEST 10 — Wi-Fi și alerta pe telefon (ESP32). Copiați ../../esp32/dripguard_bridge/secrets.example.h aici ca secrets.h
// și completați hotspot-ul telefonului și adresa ntfy. Pe telefon: aplicația ntfy, abonată la același topic.
// Hotspot-ul trebuie să fie pe 2,4 GHz (ESP32 nu vede 5 GHz).
// Gata când: Serial Monitor arată IP-ul, iar pe telefon apare „Test DripGuard”.
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#if __has_include("secrets.h")
#include "secrets.h"
#else
const char* WIFI_SSID = "hotspot-echipa";
const char* WIFI_PASS = "parola";
const char* NTFY_URL  = "https://ntfy.sh/dripguard-echipa-7391";
#endif
void setup() {
  Serial.begin(115200);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Ma conectez");
  while (WiFi.status() != WL_CONNECTED) { delay(500); Serial.print("."); }
  Serial.print("\nIP: "); Serial.println(WiFi.localIP().toString());
  WiFiClientSecure c; c.setInsecure();
  HTTPClient http; http.begin(c, NTFY_URL);
  http.addHeader("Title", "Test DripGuard");
  Serial.print("ntfy raspuns: "); Serial.println(http.POST("Merge! Alerta trimisa direct de pe ESP32."));
  http.end();
}
void loop() {}

// DIAGNOSTIC ULN2003 — 1 minut. Aprinde pe rând IN1, IN2, IN3, IN4 câte 1 secundă.
// Fire: IN1 → D9, IN2 → A3, IN3 → A4, IN4 → A5. ULN2003 „+” → 5V Uno, „−” → GND Uno.
// Ce trebuie să vezi pe placa ULN2003: LED-urile A, B, C, D se aprind pe rând, iar axul motorului face un mic „clic” la fiecare.
//  - NICIUN LED nu se aprinde → nu ajung 5 V pe „+” / „−” (sau jumperul de lângă „+ −” lipsește).
//  - Un LED nu se aprinde → firul acelui IN e greșit / desfăcut.
//  - LED-urile merg, dar motorul nu face nimic → mufa albă a motorului nu e băgată bine.
const byte P[4] = {9, A3, A4, A5};
void setup() { Serial.begin(115200); for (byte i = 0; i < 4; i++) pinMode(P[i], OUTPUT); }
void loop() {
  for (byte i = 0; i < 4; i++) {
    for (byte j = 0; j < 4; j++) digitalWrite(P[j], j == i ? HIGH : LOW);
    Serial.print("IN"); Serial.print(i + 1); Serial.println(" aprins");
    delay(1000);
  }
}

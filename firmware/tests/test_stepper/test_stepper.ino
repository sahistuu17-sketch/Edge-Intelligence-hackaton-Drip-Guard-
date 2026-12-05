// TEST 1b — clema printată cu motor pas cu pas 28BYJ-48 + placa ULN2003 (Uno).
// Fire: ULN2003 IN1 → D9, IN2 → A3, IN3 → A4, IN4 → A5, „+” → 5V, „−” → GND. Mufa albă a motorului în placa ULN2003.
// Joystick (VRy → A2, SW → D13): sus/jos mișcă motorul. Apăsat = „aici e DESCHIS” (pașii se pun pe 0).
// Serial Monitor 115200 arată pașii.
// Pași: 1) puneți tubul în clemă, cu apă curgând. 2) mergeți până când cama NU atinge tubul, apăsați joystick-ul (= 0).
//       3) mergeți spre închis până nu mai cade nicio picătură 30 s. Numărul afișat + 50 = STEPS_CLOSED în sketch-ul mare.
//       4) dacă „sus” închide în loc să deschidă, puneți STEP_REVERSE = true în sketch-ul mare.
// Gata când: deschide și închide complet de 10 ori la rând, iar numărul de pași rămâne același (nu sare pași).
const byte P[4] = {9, A3, A4, A5};
const byte SEQ[4][4] = {{1,0,0,1},{1,1,0,0},{0,1,1,0},{0,0,1,1}};
long stepNow = 0;
void setup() { Serial.begin(115200); for (byte i = 0; i < 4; i++) pinMode(P[i], OUTPUT); pinMode(13, INPUT_PULLUP); }
void loop() {
  int y = analogRead(A2);
  int dir = y < 300 ? 1 : (y > 700 ? -1 : 0);
  if (digitalRead(13) == LOW) { stepNow = 0; Serial.println("# DESCHIS = 0"); delay(300); }
  if (dir == 0) { for (byte i = 0; i < 4; i++) digitalWrite(P[i], LOW); return; }   // bobinele oprite
  stepNow += dir;
  byte ph = stepNow & 3;
  for (byte i = 0; i < 4; i++) digitalWrite(P[i], SEQ[ph][i]);
  delay(3);
  static unsigned long t = 0;
  if (millis() - t > 200) { t = millis(); Serial.print("pasi: "); Serial.println(stepNow); }
}

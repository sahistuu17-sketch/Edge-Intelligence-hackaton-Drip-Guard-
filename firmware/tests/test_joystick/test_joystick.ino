// TEST 5 — joystick-ul (Uno). VRy → A2, SW → D13, +5V → 5V, GND → GND. (VRx nu se folosește.)
// Gata când: sus < 300, jos > 700, la mijloc ~512, iar apăsarea arată buton:1.
void setup() { Serial.begin(115200); pinMode(13, INPUT_PULLUP); }
void loop() {
  Serial.print("Y:"); Serial.print(analogRead(A2));
  Serial.print(",buton:"); Serial.println(digitalRead(13) == LOW ? 1 : 0);
  delay(100);
}

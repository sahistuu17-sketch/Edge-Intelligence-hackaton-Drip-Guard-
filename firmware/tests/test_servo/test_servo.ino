// TEST 1 — clema (Uno). Servo SG90: maro → GND, roșu → 5V, portocaliu → D9. Condensator 470–1000 µF între 5V și GND, lângă servo.
// Joystick-ul pe A2 mișcă servo-ul (sus/jos). Serial Monitor (115200) arată unghiul.
// Notați: unghiul la care tubul e complet deschis (ANGLE_OPEN) și cel la care nu mai trece nicio picătură (ANGLE_CLOSED).
// Gata când: clema deschide și închide complet tubul de 10 ori la rând, cu apa curgând, iar Uno nu se resetează.
#include <Servo.h>
Servo s;
void setup() { s.attach(9); Serial.begin(115200); }
void loop() {
  int a = map(analogRead(A2), 0, 1023, 0, 120);
  s.write(a); Serial.print("unghi: "); Serial.println(a); delay(50);
}

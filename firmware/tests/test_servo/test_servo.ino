#include <Servo.h>
Servo s;
void setup() { s.attach(9); Serial.begin(115200); }
void loop() {
  int a = map(analogRead(A2), 0, 1023, 0, 120);
  s.write(a); Serial.println(a); delay(50);
}
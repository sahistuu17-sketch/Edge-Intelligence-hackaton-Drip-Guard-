// TEST 1c — motorul 28BYJ-48 se învârte singur, fără joystick: 1 tură (2048 pași = 360°) într-un sens, apoi înapoi.
// Folosește biblioteca standard „Stepper” (vine cu Arduino IDE), deci dacă aici nu se mișcă, problema e de cablaj sau curent.
// Fire (ca pe Placa 1 v4): ULN2003 IN1 → D9, IN2 → A3, IN3 → A4, IN4 → A5, „+” → 5V, „−” → GND, mufa albă a motorului în ULN2003.
// Gata când: LED-urile A B C D de pe ULN2003 clipesc pe rând și axul face o tură întreagă într-un sens și una înapoi.
// LED-urile clipesc dar axul doar vibrează: curent prea mic (folosiți alt port USB / powerbank) sau viteza prea mare (puneți 6).
// LED-urile NU clipesc: firele IN1–IN4 nu sunt pe pinii de mai sus. Nu se aprinde nimic pe ULN2003: lipsește „+” / „−” sau jumperul.
#include <Stepper.h>
const int STEPS_PER_REV = 2048;                 // 28BYJ-48: 32 pași × reductor 1:64 = 2048 pași pe 360° (pas întreg)
Stepper motor(STEPS_PER_REV, 9, A4, A3, A5);     // ordinea cerută de bibliotecă: IN1, IN3, IN2, IN4
void setup() { Serial.begin(115200); motor.setSpeed(10); }   // 10 rotații/minut (maxim ~15)
void loop() {
  Serial.println("360 grade inainte (2048 pasi)"); motor.step(STEPS_PER_REV);  delay(1000);
  Serial.println("360 grade inapoi");              motor.step(-STEPS_PER_REV); delay(1000);
}

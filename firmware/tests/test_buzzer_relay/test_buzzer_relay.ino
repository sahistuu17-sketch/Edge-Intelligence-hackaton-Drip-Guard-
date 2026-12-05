// TEST 6 — buzzer (D8) și releu (D10) (Uno). Buzzer activ: + la D8, - la GND. Releu: IN → D10, VCC → 5V, GND → GND.
// Pe contactele releului (COM + NO) legați un LED mare cu rezistor și o baterie = „lampa de apel”.
// Gata când: o dată pe secundă se aude bipul și releul face clic (LED-ul lui se aprinde).
void setup() { pinMode(8, OUTPUT); pinMode(10, OUTPUT); }
void loop() {
  digitalWrite(8, HIGH); digitalWrite(10, HIGH); delay(300);
  digitalWrite(8, LOW);  digitalWrite(10, LOW);  delay(700);
}

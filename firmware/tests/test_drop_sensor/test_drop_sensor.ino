// TEST 2 — senzorul de picături (Uno). LDR pe A0: 5V ─ LDR ─ A0 ─ 10kΩ ─ GND. LED alb: 5V ─ 220Ω ─ LED ─ GND.
// Deschideți Tools → Serial Plotter (115200). Fiecare picătură = un vârf. Pe Serial Monitor vedeți numărătoarea.
// Gata când: numărul de picături în 60 s = cât numărați voi cu ochii (±1). Pragul bun îl scrieți în DROP_THR din sketch.
int DROP_THR = 20;              // schimbați până numără corect
float base; unsigned long drops = 0, lastUs = 0, t0; bool inDrop = false;
void setup() { Serial.begin(115200); base = analogRead(A0); t0 = millis(); }
void loop() {
  int v = analogRead(A0);
  float d = abs(v - base);
  if (!inDrop) base += 0.002 * (v - base);
  if (!inDrop && d > DROP_THR && micros() - lastUs > 80000UL) { inDrop = true; drops++; lastUs = micros(); }
  else if (inDrop && d < DROP_THR / 2) inDrop = false;
  static unsigned long tp = 0;
  if (millis() - tp >= 20) { tp = millis(); Serial.print("semnal:"); Serial.print(v); Serial.print(",baza:"); Serial.print(base);
    Serial.print(",picaturi:"); Serial.println(drops % 100); }
  if (millis() - t0 >= 60000UL) { Serial.print("# picaturi in 60 s: "); Serial.println(drops); drops = 0; t0 = millis(); }
}

// TEST 3 — senzorul de aer (Uno). LDR pe A1, la fel ca la picături, pe tub, sub camera de picurare.
// Porniți cu tubul PLIN de apă colorată. Apoi trageți o bulă de aer cu seringa.
// Gata când: „diferenta” sare peste 100 la bulă și stă sub 30 cu tub plin. Valoarea bună merge în AIR_THR.
int base;
void setup() { Serial.begin(115200); delay(500); base = analogRead(A1); }
void loop() {
  int v = analogRead(A1);
  Serial.print("aer:"); Serial.print(v); Serial.print(",diferenta:"); Serial.println(abs(v - base));
  delay(50);
}

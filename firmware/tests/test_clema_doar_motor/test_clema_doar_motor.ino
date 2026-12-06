// TEST CLEMĂ — doar motorul 28BYJ-48 + ULN2003, nimic altceva. Pentru a găsi STEPS_CLOSED real.
// Fire (ca în sketch-ul mare): IN1 → D9, IN2 → A3, IN3 → A4, IN4 → A5. Joystick VRy → A2, SW → D13 (opțional).
// ULN2003 „+” de preferat de la o sursă separată de 5 V (powerbank / modul de alimentare), „−” la GND comun cu Uno.
//
// Serial Monitor 115200, „Newline”. Comenzi:
//   +  / -      10 pași spre închis / deschis        ]  / [   100 pași spre închis / deschis
//   g1800       mergi la pasul 1800                   z        AICI e DESCHIS (pasul devine 0)
//   s5000       pauza între pași în µs (mai mare = mai încet, cuplu mai mare; 4000–8000)
//   f1400       de la pasul 1400 în sus închide FOARTE încet (12 ms/pas = forță maximă)
//   l12000      pauza în zona lentă, µs (8000–20000)
//   h           ține bobinele alimentate (on/off)     o        oprește bobinele acum
//   t           test: 0 → pasul curent de închis → 0, de 5 ori (vezi dacă revine exact la cama deschisă)
// Joystick: sus = închide, jos = deschide (câte 1 pas), apăsat = z.
//
// Cum găsiți STEPS_CLOSED:
//  1. Tubul în clemă, serul curge. Mergeți cu [ / ] până când cama NU atinge tubul → z.
//  2. Închideți cu ] apoi + până nu mai cade NICIO picătură 30 s. Notați pasul afișat.
//  3. STEPS_CLOSED în dripguard_uno_kit = acel număr + 30.
//  4. Dacă ați trecut de 2048 și tot picură: cama nu apasă destul (tubul prea departe) — vezi sfaturile.
//  5. Dacă „]” deschide în loc să închidă: STEP_REVERSE = true în sketch-ul mare (și aici REV = true).
const byte P[4] = {9, A3, A4, A5};
const bool REV = false;
#define USE_JOY 1   // 0 dacă joystick-ul NU e legat (A2 în aer dă valori aleatoare și motorul doar tremură)
const byte SEQ[4][4] = {{1,0,0,1},{1,1,0,0},{0,1,1,0},{0,0,1,1}};   // pas întreg, 2 bobine = cuplu maxim
long stepNow = 0, closedMark = 1800;
unsigned int stepUs = 6000;            // pauza normală între pași
unsigned int slowUs = 12000;           // pauza în zona de strângere: foarte încet = cuplu maxim
long slowFrom = 1400;                  // de la acest pas în sus (spre închis) merge încet
bool hold = true;

void coils(bool on) {
  byte ph = (REV ? -stepNow : stepNow) & 3;
  for (byte i = 0; i < 4; i++) digitalWrite(P[i], on ? SEQ[ph][i] : LOW);
}
void stepOnce(int dir) {
  stepNow += dir; coils(true);
  unsigned int us = (dir > 0 && stepNow >= slowFrom) ? slowUs : stepUs;   // spre închis, în zona tubului: încet
  delay(us / 1000); delayMicroseconds(us % 1000);
}
void moveTo(long goal) {
  while (stepNow != goal) stepOnce(goal > stepNow ? 1 : -1);
  if (!hold) coils(false);
  Serial.print("pas: "); Serial.println(stepNow);
}

void setup() {
  Serial.begin(115200);
  for (byte i = 0; i < 4; i++) pinMode(P[i], OUTPUT);
  pinMode(13, INPUT_PULLUP);
  Serial.println("# Test clema. Comenzi: + - [ ] g<N> z s<us> h o t");
  coils(hold);
  Serial.println("# proba la pornire: 512 pasi (90 grade) inainte si inapoi");
  moveTo(512); delay(300); moveTo(0);      // dacă nu vedeți asta, problema e de curent / fire, nu de cod
  Serial.println("# acum asteapta comenzi in Serial Monitor (sau joystick)");
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == '+') moveTo(stepNow + 10);
    else if (c == '-') moveTo(stepNow - 10);
    else if (c == ']') moveTo(stepNow + 100);
    else if (c == '[') moveTo(stepNow - 100);
    else if (c == 'g') { long n = Serial.parseInt(); closedMark = n; moveTo(n); }
    else if (c == 'z') { stepNow = 0; Serial.println("# DESCHIS = 0"); }
    else if (c == 's') { stepUs = constrain(Serial.parseInt(), 2500, 30000); Serial.print("# pauza pas us: "); Serial.println((long)stepUs); }
    else if (c == 'f') { slowFrom = Serial.parseInt(); Serial.print("# zona lenta de la pasul "); Serial.println(slowFrom); }
    else if (c == 'l') { slowUs = constrain(Serial.parseInt(), 6000, 30000); Serial.print("# pauza lenta us: "); Serial.println((long)slowUs); }
    else if (c == 'h') { hold = !hold; coils(hold); Serial.println(hold ? "# bobine TINUTE" : "# bobine libere"); }
    else if (c == 'o') { coils(false); Serial.println("# bobine oprite"); }
    else if (c == 't') { long m = stepNow > 0 ? stepNow : closedMark;
      for (byte k = 0; k < 5; k++) { moveTo(0); delay(500); moveTo(m); delay(1500); }
      moveTo(0); Serial.println("# test gata: cama e exact unde era la 0? daca nu, motorul sare pasi -> s7000 sau sursa separata"); }
  }
#if USE_JOY
  int y = analogRead(A2);
#else
  int y = 512;
#endif
  if (y < 300) stepOnce(1);
  else if (y > 700) stepOnce(-1);
  static bool moving = false;
  bool now = (y < 300 || y > 700);
  if (moving && !now) { if (!hold) coils(false); Serial.print("pas: "); Serial.println(stepNow); }
  moving = now;
  if (digitalRead(13) == LOW) { stepNow = 0; Serial.println("# DESCHIS = 0"); delay(300); }
}

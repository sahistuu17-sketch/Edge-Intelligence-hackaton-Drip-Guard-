// TEST CLEMĂ DE PRECIZIE — 28BYJ-48 + ULN2003, doar motorul.
// Fire: IN1 → D9, IN2 → A3, IN3 → A4, IN4 → A5. ULN2003 „+” → 5V Uno, „−” → GND Uno. Joystick VRy → A2, SW → D13 (opțional).
// Precizie:
//  - JUMĂTATE DE PAS: 4096 pași pe 360° (0,088° pe pas), de 2 ori mai fin decât pasul întreg.
//  - JOC DIN REDUCTOR compensat: orice poziție e atinsă mereu din aceeași direcție (dinspre „deschis”),
//    deci cama ajunge în același loc de fiecare dată. Reglați JOC (pași) cu testul „j” de mai jos.
//  - Se apropie ÎNCET de țintă (ultimii 60 de pași) și ține bobinele alimentate la oprire.
//
// Serial Monitor 115200, „Newline”. Comenzi (pașii sunt jumătăți de pas, 4096 = o tură):
//   g3600   mergi la pasul 3600          p50     mergi la 50 % din ÎNCHIS (pasul ÎNCHIS e setat cu c)
//   + / -   1 pas                        ] / [   50 pași              } / {   500 pași
//   z       aici e DESCHIS (0)           c       aici e ÎNCHIS (nu mai picură) → STEPS_CLOSED
//   t       repetabilitate: 0 → ÎNCHIS de 5 ori; cama trebuie să revină exact în același loc
//   j20     setează jocul reductorului (pași)       s4000   pauza între pași, µs (mai mare = forță mai mare)
//   h       bobine ținute / libere       ?       arată starea
// Joystick: sus = închide, jos = deschide (pas cu pas, încet), apăsat = z.
// La pornire face singur 1/4 de tură (90°) înainte și înapoi: dacă nu vedeți asta, e problemă de curent / fire.
// STEPS_CLOSED pentru dripguard_uno_kit (care merge cu PAS ÎNTREG, 2048/tură) = pasul ÎNCHIS de aici / 2.

#define USE_JOY 1                 // 0 dacă joystick-ul nu e legat (A2 în aer face motorul să tremure)
const byte P[4] = {9, A3, A4, A5};
const bool REV = false;           // true dacă „]” deschide în loc să închidă
// jumătate de pas: 8 faze (1 bobină, 2 bobine, 1 bobină ...)
const byte SEQ[8][4] = {{1,0,0,0},{1,1,0,0},{0,1,0,0},{0,1,1,0},{0,0,1,0},{0,0,1,1},{0,0,0,1},{1,0,0,1}};
long stepNow = 0, closedStep = 3600;
int  joc = 20;                    // pași de joc în reductor (28BYJ-48: tipic 10–40 jumătăți de pas)
unsigned int stepUs = 3000;       // pauza normală (jumătate de pas)
unsigned int slowUs = 8000;       // pauza la apropierea de țintă
bool hold = true;

void coils(bool on) {
  byte ph = (REV ? -stepNow : stepNow) & 7;
  for (byte i = 0; i < 4; i++) digitalWrite(P[i], on ? SEQ[ph][i] : LOW);
}
void wait(unsigned int us) { delay(us / 1000); delayMicroseconds(us % 1000); }
void rawMove(long goal) {               // mers simplu, încetinește în ultimii 60 de pași
  while (stepNow != goal) {
    stepNow += goal > stepNow ? 1 : -1;
    coils(true);
    wait(labs(goal - stepNow) < 60 ? slowUs : stepUs);
  }
}
void moveTo(long goal) {                // precizie: ajunge mereu dinspre „deschis” (pași mai mici)
  if (goal < stepNow) rawMove(goal - joc);   // depășește spre deschis, ca să ia jocul
  rawMove(goal);
  if (!hold) coils(false);
  Serial.print("pas: "); Serial.print(stepNow);
  Serial.print("  (");  Serial.print(stepNow * 360.0 / 4096, 1); Serial.print(" grade, ");
  Serial.print(closedStep ? stepNow * 100.0 / closedStep : 0, 1); Serial.println(" % inchis)");
}
void status() {
  Serial.print("# pas "); Serial.print(stepNow); Serial.print(" | INCHIS = "); Serial.print(closedStep);
  Serial.print(" (STEPS_CLOSED in sketch-ul mare = "); Serial.print(closedStep / 2); Serial.print(") | joc ");
  Serial.print(joc); Serial.print(" | pauza "); Serial.print((long)stepUs); Serial.println(hold ? " us | bobine tinute" : " us | bobine libere");
}

void setup() {
  Serial.begin(115200);
  for (byte i = 0; i < 4; i++) pinMode(P[i], OUTPUT);
  pinMode(13, INPUT_PULLUP);
  Serial.println("# Test clema de precizie (jumatate de pas, 4096 pasi = 360 grade)");
  coils(true);
  rawMove(1024); delay(300); rawMove(0);      // proba: 1/4 de tură (90°) înainte și înapoi
  if (!hold) coils(false);
  Serial.println("# Comenzi: g<N> p<%> + - ] [ } { z c t j<N> s<us> h ?");
  status();
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if      (c == '+') moveTo(stepNow + 1);
    else if (c == '-') moveTo(stepNow - 1);
    else if (c == ']') moveTo(stepNow + 50);
    else if (c == '[') moveTo(stepNow - 50);
    else if (c == '}') moveTo(stepNow + 500);
    else if (c == '{') moveTo(stepNow - 500);
    else if (c == 'g') moveTo(Serial.parseInt());
    else if (c == 'p') moveTo((long)(Serial.parseInt() * closedStep / 100));
    else if (c == 'z') { stepNow = 0; Serial.println("# DESCHIS = 0"); }
    else if (c == 'c') { closedStep = stepNow; status(); }
    else if (c == 'j') { joc = constrain(Serial.parseInt(), 0, 200); status(); }
    else if (c == 's') { stepUs = constrain(Serial.parseInt(), 1500, 20000); status(); }
    else if (c == 'h') { hold = !hold; coils(hold); status(); }
    else if (c == '?') status();
    else if (c == 't') {
      for (byte k = 0; k < 5; k++) { moveTo(0); delay(400); moveTo(closedStep); delay(1200); }
      moveTo(0);
      Serial.println("# repetabilitate: cama e exact in acelasi loc la fiecare INCHIS? daca nu -> s5000 sau j mai mare");
    }
  }
#if USE_JOY
  int y = analogRead(A2);
  if (y < 300)      { stepNow++; coils(true); wait(slowUs); }      // manual: încet, pas cu pas
  else if (y > 700) { stepNow--; coils(true); wait(slowUs); }
  static bool moving = false;
  bool m = (y < 300 || y > 700);
  if (moving && !m) { if (!hold) coils(false); status(); }
  moving = m;
#endif
  if (digitalRead(13) == LOW) { stepNow = 0; Serial.println("# DESCHIS = 0"); delay(300); }
}

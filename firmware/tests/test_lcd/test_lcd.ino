// TEST 7 — LCD 1602 fără plăcuță I2C (Uno). RS→D12, E→D11, D4→D5, D5→D4, D6→D3, D7→D2,
// VSS→GND, VDD→5V, V0→cursorul potențiometrului 10 kΩ, RW→GND, A→5V prin 220 Ω, K→GND.
// Gata când: apare textul. Dacă vedeți doar pătrate sau nimic, rotiți potențiometrul (contrastul).
#include <LiquidCrystal.h>
LiquidCrystal lcd(12, 11, 5, 4, 3, 2);
void setup() { lcd.begin(16, 2); lcd.print("DripGuard OK"); }
void loop() { lcd.setCursor(0, 1); lcd.print(millis() / 1000); lcd.print(" s   "); delay(500); }

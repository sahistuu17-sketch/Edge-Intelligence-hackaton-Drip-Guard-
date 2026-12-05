// TEST 8b — legătura cu Uno, partea de ESP32 (placa „ESP32 Dev Module” sau „ESP32S3 Dev Module”). Afișează pe USB ce trimite Uno-ul
// și trimite „T120” la fiecare 5 s. Pe Uno: test_uno_to_esp32 (sau sketch-ul mare).
// ÎNAINTE de a lega firul: măsurați cu multimetrul la GPIO16 (pe S3: GPIO18), cu Uno pornit. Trebuie sub 3,4 V.
// Gata când: în Serial Monitor (115200) apar 10 linii pe secundă cu câte 10 valori.
#if CONFIG_IDF_TARGET_ESP32S3
  #define PIN_RX 18
#else
  #define PIN_RX 16
#endif
#define PIN_TX 17
HardwareSerial UnoSer(1);   // RX 115200 de la Uno D1
HardwareSerial UnoCmd(2);   // TX 9600 spre Uno D6 (SoftwareSerial)
void setup() { Serial.begin(115200); UnoSer.begin(115200, SERIAL_8N1, PIN_RX, -1); UnoCmd.begin(9600, SERIAL_8N1, -1, PIN_TX); Serial.println("# astept Uno..."); }
void loop() {
  while (UnoSer.available()) Serial.write(UnoSer.read());
  static unsigned long t = 0;
  if (millis() - t >= 5000) { t = millis(); UnoCmd.print("T120\n"); Serial.println("# am trimis T120"); }
}

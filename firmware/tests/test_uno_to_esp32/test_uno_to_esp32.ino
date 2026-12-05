// TEST 8a — legătura cu ESP32, partea de Uno. Trimite linii false cu 10 valori (exact formatul sketch-ului mare, protocol v3)
// și afișează pe USB comenzile primite de la ESP32 pe D6.
// Fire: Uno D1 → 1 kΩ → ESP32 GPIO18 (ESP32 clasic: GPIO16), același pin → 2 kΩ → GND; ESP32 GPIO17 → Uno D6; GND comun.
// Pe ESP32 urcați test_esp32_link. Gata când: ESP32 afișează liniile, iar aici apare „comanda de la ESP32: T120”.
#include <SoftwareSerial.h>
SoftwareSerial espCmd(6, 7);
void setup() { Serial.begin(115200); espCmd.begin(9600); }
void loop() {
  static unsigned long t = 0; static int k = 0;
  if (millis() - t >= 100) { t = millis(); k++;
    // protocol v3: doza,rest,mlh,tinta,pozitie,alarma,aer,dat,plan,secFaraPicatura
    Serial.print("0.00,240.00,"); Serial.print(98.0 + k % 5); Serial.print(",100.00,50,0,5,10.00,10.20,0.8\n");
  }
  static char buf[12]; static byte n = 0;
  while (espCmd.available()) {
    char c = espCmd.read();
    if (c == '\n') { buf[n] = 0; Serial.print("# comanda de la ESP32: "); Serial.println(buf); n = 0; }
    else if (n < 11) buf[n++] = c;
  }
}

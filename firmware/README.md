# Firmware

**Versiunea de hackathon v3 (5 decembrie seara): Uno + ESP32, fără cântar și fără senzori de temperatură; focus pe debit precis.** Pașii completi, protocolul și testele: [`../docs/montaj.md`](../docs/montaj.md). Schema: [Uno](../hardware/wiring/breadboard_placa1_uno_fara_scurgere.png), [LCD](../hardware/wiring/breadboard_placa2_lcd.png), [ESP32-S3](../hardware/wiring/breadboard_placa3_esp32s3_v3_flux.png).

| Placă | Sketch |
|---|---|
| Arduino Uno | `uno/dripguard_uno_kit/` (punga de 250 ml, `WITH_ESP32 1`) |
| ESP32 | `esp32/dripguard_bridge/` (AI pe cip, Wi-Fi, ntfy; modelul în `dg_model.h`) |
| Teste pe piese | `tests/test_*` (Uno: joystick, servo, picături, aer, buzzer/releu, LCD, legătura; ESP32: legătura, Wi-Fi) |

Secțiunile de mai jos descriu prima variantă (`uno/dripguard_uno/` și `esp32/dripguard_esp32/`, cu cântar HX711) și rămân doar ca referință.

Regula de aur: **o piesă odată.** Legați o piesă, urcați sketch-ul ei de test din `tests/`, vedeți în Serial Plotter că merge, apoi treceți la următoarea.

## Etapa 1: Arduino Uno (`uno/dripguard_uno/`)
1. Arduino IDE 2 → Tools → Board → „Arduino Uno”, Port → portul plăcii.
2. Library Manager: „HX711” (Bogdan Necula), „LiquidCrystal I2C” (Frank de Brabander). „Servo” e deja instalată.
3. Schimbați valorile marcate „calibrează” (`CAL_FACTOR`, `DROP_THR`, `AIR_THR`, unghiurile servo-ului).
4. Pornire: **fără pungă pe cântar** (tare), apoi aveți 8 s să agățați punga și să umpleți tubul.

Pini: picături A0, aer A1, potențiometru A2, HX711 DT 4 / SCK 5, buton 7, buzzer 8, servo 9. LCD pe I2C (0x27 sau 0x3F).
Uno trimite pe Serial `dpm,greutate,debitCantar,aer,unghi,tinta,alarma` de 10 ori pe secundă; dashboard-ul le citește cu butonul „Conectează Uno (USB)”.

## Etapa 2: ESP32-S3 (`esp32/dripguard_esp32/`)
1. Boards Manager: „esp32 by Espressif Systems” 3.x. Placă: „ESP32S3 Dev Module”, PSRAM „OPI PSRAM” (N16R8).
2. Biblioteci: „HX711” (Bogdan Necula), „ESP32Servo”, „WebSockets” (Markus Sattler).
3. Copiați `secrets.example.h` ca `secrets.h` în același folder și completați Wi-Fi-ul și topicul ntfy. `secrets.h` nu se urcă pe GitHub.
4. ESP32 e pe **3,3 V**. Toate intrările analogice sunt pe ADC1 (GPIO 1–10), pentru că ADC2 nu merge cu Wi-Fi pornit.

| Componentă | Pin ESP32-S3 |
|---|---|
| Fototranzistor picături | GPIO1 |
| Fototranzistor aer | GPIO2 |
| HX711 DT / SCK | GPIO4 / GPIO5 |
| NTC branulă / referință | GPIO6 / GPIO7 |
| Impedanță citire / excitație | GPIO8 / GPIO9 |
| Servo | GPIO15 (V+ la 5 V extern, GND comun) |
| Buzzer (prin 2N2222) | GPIO16 |
| Buton confirmare | GPIO0 (BOOT) |

Scheme ASCII: [`../hardware/wiring/scheme_ascii.txt`](../hardware/wiring/scheme_ascii.txt).

Cu `LOG_CSV 1`, placa scrie pe Serial `dpm,greutate,debitCantar,aer,tSite,tRef,z,unghi` la 10 Hz, formatul pentru Edge Impulse.

## Modelul AI (`esp32/ml/ml_inference_snippet.cpp`)
După antrenare, Edge Impulse → Deployment → Arduino library → instalați zip-ul în Arduino IDE. Copiați funcțiile din snippet în sketch, schimbați `#include`-ul cu numele bibliotecii voastre, apelați `pushSample()` la 10 Hz și `runInference()` la 2 s.

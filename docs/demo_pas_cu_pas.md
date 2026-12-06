# DripGuard v3: demo-ul pe hardware, pas cu pas

> **6 dec dimineața:** senzorul de aer a fost scos (nu e realist). Codul are `USE_AIR 0`, alarma AER nu mai apare, A1 rămâne liber. Pașii despre aer de mai jos se sar.

Fără senzor de nivel / cântar. Volumul din pungă se calculează din picăturile numărate (punga de **250 ml**, trusa **20 pic/ml**).
Regula: **o piesă odată**. Legi, urci testul, vezi că merge, abia apoi mergi mai departe. Dacă un pas nu trece, trimite poză + ce scrie în Serial Monitor.

Schema finală (pentru pitch): [schema_demo_final.png](../hardware/wiring/schema_demo_final.png) · Scheme: [Placa 1 Uno v4 (motor, fără aer)](../hardware/wiring/breadboard_placa1_v4_motor.png) · [Placa 2 LCD](../hardware/wiring/breadboard_placa2_lcd.png) · [Placa 3 ESP32-S3](../hardware/wiring/breadboard_placa3_esp32s3_v3_flux.png) · [Cutia](../hardware/cutie/cutie_v3.png)

## Ce s-a reparat în cod în seara asta

- **ESP32 → Uno nu mergea**: ESP32 trimitea comenzile la 115200, dar Uno le citește pe D6 cu SoftwareSerial la **9600**. Acum ESP32 citește de la Uno pe GPIO18 la 115200 (UART1) și trimite comenzi pe GPIO17 la 9600 (UART2). Același lucru în `tests/test_esp32_link`. Firele rămân la fel.
- Alarma „PERFUZIE OPRITA” nu mai sare între OPRITA și DEBIT MIC: rămâne până când picăturile revin 5 s la cel puțin jumătate din țintă (în `dripguard_uno_kit`).
- Pe telefon, aceeași alarmă vine cel mult o dată la 2 minute (în `dripguard_bridge`).
- „CURGERE LIBERA” apare doar dacă ține 5 s și după primele 5 picături (înainte, la pornire, putea suna fals 1 s).
- Verificat: toate sketch-urile trec de verificarea de sintaxă, iar logica Uno a fost rulată pe o perfuzie simulată (reglaj la 100 ml/h, branulă care se înfundă încet, curgere liberă).

## Tabelul pinilor (verificați fir cu fir)

| Uno | Merge la |
|---|---|
| A0 | LDR picături (5V ─ LDR ─ **A0** ─ 10 kΩ ─ GND). LED alb: 5V ─ 220 Ω ─ LED ─ GND |
| A1 | liber (senzorul de aer a fost scos pe 6 dec) |
| A2 | joystick VRy (VRx liber) |
| D13 | joystick SW |
| D9, A3, A4, A5 | clema cu motor: ULN2003 IN1, IN2, IN3, IN4 (firul de semnal care mergea la servo pe D9 merge acum la IN1; ULN2003 „+” la 5V, „−” la GND) |
| D8 | buzzer activ + (− la GND) |
| D10 | releu IN (rămâne ca pe Placa 1) |
| D12, D11, D5, D4, D3, D2 | LCD RS, E, D4, D5, D6, D7 (VSS GND, VDD 5V, V0 cursor potențiometru, RW GND, A 5V prin 220 Ω, K GND) |
| D1 (TX) | 1 kΩ → **GPIO18** ESP32, și din GPIO18 2 kΩ → GND (divizor) |
| D6 | **GPIO17** ESP32 (direct) |
| GND | GND ESP32 (obligatoriu) |
| D0, D7 | **libere**, nu legați nimic |

Singura diferență față de Placa 1: în loc de servo pe D9 e placa ULN2003 a motorului (D9 + A3, A4, A5, care erau libere). Tot restul rămâne exact ca pe Placa 1, 2 și 3.

ESP32-S3: doar GPIO18, GPIO17, GND și (opțional) GPIO2 → 220 Ω → LED → GND. **Nu legați 5V de la Uno la ESP32.** ESP32 se alimentează din USB-ul lui.

## Pasul 0: instalare (10 min, o singură dată pe laptopul de demo)

1. Arduino IDE 2 → Boards Manager: „Arduino AVR Boards” și „esp32 by Espressif Systems” **3.x**.
2. Library Manager: `Servo`, `LiquidCrystal`, `WebSockets` (Markus Sattler).
3. ESP32: copiați `firmware/esp32/dripguard_bridge/secrets.example.h` ca `secrets.h` (același folder) și scrieți hotspot-ul telefonului (2,4 GHz) și adresa ntfy. **Nu urcați `secrets.h` pe GitHub.**

## Pasul 1: piesele Uno, una câte una

Pentru fiecare: Tools → Board „Arduino Uno”, portul Uno-ului, Upload, apoi Serial Monitor / Plotter la **115200**.

| # | Leagă | Sketch | Merge când |
|---|---|---|---|
| 1.1 | joystick | `tests/test_joystick` | sus < 300, jos > 700, apăsat = 1 |
| 1.2 | clema cu motor (ULN2003) | `tests/test_stepper` | vezi Pasul 2 (calibrare clemă) |
| 1.3 | senzor picături | `tests/test_drop_sensor` | vezi Pasul 3 (calibrare picături) |
| 1.5 | buzzer (+ releu) | `tests/test_buzzer_relay` | bip o dată pe secundă |
| 1.6 | LCD + potențiometru | `tests/test_lcd` | apare „DripGuard OK” (dacă vedeți pătrate, rotiți potențiometrul) |

## Pasul 2: calibrarea clemei (motor pas cu pas 28BYJ-48)

1. Clema printată cu tubul în ea, montată exact cum stă în cutie, cu apă curgând. Rola manuală a trusei **complet deschisă**.
2. `tests/test_stepper`: joystick sus/jos mișcă motorul, Serial Monitor arată pașii.
3. Mergeți până când cama **nu atinge** tubul → apăsați joystick-ul (pașii devin 0 = DESCHIS).
4. Mergeți spre închis până nu mai cade nicio picătură 30 s. Numărul de pași + 50 = `STEPS_CLOSED` în sketch-ul mare (pus deja 1800; la voi ~1800 din 2048 pe tură).
5. Dacă „sus” închide în loc să deschidă: `STEP_REVERSE = true`. Dacă motorul vibrează fără să se miște: `STEP_US = 4000`.
6. Ultimul lucru înainte de upload-ul sketch-ului mare: lăsați clema pe **0 (deschis)**. Sketch-ul mare pornește de acolo și apoi își ține minte singur poziția în EEPROM (și după o pană de curent).

### Varianta cu servo SG90 (doar dacă renunțați la motor)

1. Montați servo-ul cu cama/brațul lângă tub, exact cum stă în cutie (în cutie, nu pe masă: altfel unghiurile se schimbă).
2. `test_servo`: mișcați joystick-ul și citiți unghiul. Cu apă curgând, notați:
   - `ANGLE_OPEN` = unghiul la care cama **nu atinge** tubul (curge liber),
   - `ANGLE_CLOSED` = primul unghi la care **nu mai cade nicio picătură** (30 s fără picătură). Adăugați 3–5° rezervă.
3. Dacă servo-ul tremură sau Uno se resetează: condensatorul nu e pus, sau servo-ul trebuie alimentat din 5V extern (GND comun).
4. Scrieți valorile în `firmware/uno/dripguard_uno_kit/dripguard_uno_kit.ino`, linia `const int ANGLE_OPEN = 0, ANGLE_CLOSED = 90;`. Dacă la voi „închis” e la unghi mic și „deschis” la unghi mare, puneți-le invers: merge.

## Pasul 3: calibrarea senzorului de picături

1. LED și LDR față în față, de o parte și de alta a **camerei de picurare**, la înălțimea la care cad picăturile (nu jos, în lichid). Totul acoperit (cutia neagră / bandă izolatoare neagră).
2. `test_drop_sensor`, Serial **Plotter**: fiecare picătură trebuie să dea un vârf clar față de „baza”.
3. Puneți clema pe ~60 picături/min. Numărați cu ochii 60 s; comparați cu `# picaturi in 60 s`.
   - numără **mai puțin**: scădeți `DROP_THR` (20 → 12 → 8),
   - numără **mai mult** (dublează): creșteți `DROP_THR` (20 → 30 → 40).
   - Gata la ±1 picătură în 60 s, de 2 ori la rând.
4. Vârfurile sunt mici (sub 10)? Apropiați LED-ul / LDR-ul de cameră, folosiți LED alb puternic, acoperiți de lumina din cameră.
5. Testul de lumină: cu cutia închisă, lanterna telefonului lângă cutie nu trebuie să numere picături.
6. Scrieți valoarea în `int DROP_THR = ...;` în sketch-ul mare. La fel `AIR_THR` din pasul 1.4 (pragul: la jumătatea dintre „tub plin” și „bulă”).
7. Verificați `DROPS_PER_ML` pe ambalajul trusei (20 la adulți, 60 la pediatrie) și `BAG_ML` = volumul pungii.

## Pasul 4: sketch-ul mare pe Uno (Checkpoint 1)

1. Deschideți `firmware/uno/dripguard_uno_kit/dripguard_uno_kit.ino`. Sus: `WITH_ESP32 1`, `LCD_I2C 0`, `USE_STEPPER 1`. Scrieți `STEPS_CLOSED` (și `STEP_REVERSE`) de la Pasul 2.
2. Upload. Pe LCD: „Agata punga...”. Aveți **8 s** să umpleți tubul cu apă (fără aer în dreptul senzorului de aer), pentru că atunci se citește referința aerului.
3. Linia 1 a LCD-ului: `debit/tinta ml/h  pozitie%`. Joystick sus/jos schimbă ținta cu 5 ml/h.
4. Verificări (cronometru):
   - [ ] la țintă 100 ml/h (≈ 33 pic/min) debitul de pe LCD se stabilizează în 1–2 minute în ±10 %;
   - [ ] strângeți tubul **sub** clemă 30 s → „PERFUZIE OPRITA” + buzzer, și **nu** sare în „DEBIT MIC”; dați drumul → după câteva secunde revine; apăsați joystick-ul = confirmare;
   - [ ] bulă de aer cu seringa → „AER IN TUB!”, clema se închide (motorul are nevoie de ~3–5 s pentru 1800 de pași), buzzer; apăsați joystick-ul ca să reluați.
5. PID: dacă debitul oscilează, `Kp` 0.8 → 0.5. Dacă ajunge prea încet, `Ki` 0.05 → 0.08. Un singur parametru odată.

## Pasul 5: legătura cu ESP32

1. **Înainte de fir**: Uno pornit, multimetrul în punctul dintre 1 kΩ și 2 kΩ: trebuie **sub 3,4 V** (≈ 3,3 V). Dacă e 5 V, rezistoarele sunt inversate.
2. ESP32-S3: Board „ESP32S3 Dev Module”, PSRAM „OPI PSRAM”, „USB CDC On Boot: Disabled”, portul de la **mufa de SUS (COM)**. Upload `tests/test_esp32_link`. Dacă nu urcă: țineți BOOT, apăsați RST, dați drumul la BOOT, Upload.
3. Pe Uno, urcați temporar `tests/test_uno_to_esp32`.
4. Merge când: Serial Monitor-ul ESP32 arată 10 linii/s cu 10 numere, iar Serial Monitor-ul Uno arată `# comanda de la ESP32: T120` la 5 s.
5. Nu vin linii pe ESP32: GND comun? D1 la nodul divizorului? GPIO18 (nu „RX” de sus)? Nu vine T120 pe Uno: GPIO17 la D6?
6. Urcați din nou `dripguard_uno_kit` pe Uno.

## Pasul 6: ESP32 complet + dashboard (Checkpoint 2)

1. Porniți hotspot-ul telefonului (2,4 GHz). Laptopul pe același hotspot.
2. Upload `firmware/esp32/dripguard_bridge` pe ESP32. Serial Monitor 115200: `# Wi-Fi OK. Dashboard: dashboard/index.html?ip=192.168.x.x`.
3. Deschideți `dashboard/index.html?ip=<IP-ul>` în Chrome. Trebuie să vedeți datele live. Dați un click pe pagină (pentru sunet).
4. Testați din dashboard: țintă 120 → pe LCD-ul Uno ținta devine 120. Doză 50 ml / 30 min → LCD arată `Doza ...`.
5. Bulă de aer → banner roșu în dashboard + notificare în ntfy pe telefon.
6. AI-ul din `dg_model.h` e modelul de probă: arată clase, dar nu e cifră de pitch. Dacă aveți timp mâine dimineață, pasul 13 din [`montaj.md`](montaj.md) îl antrenează pe date reale.

## Depanare: „Uno a mers un moment și apoi nu mai merge”

1. **Ce clemă e legată?** Sketch-ul are `USE_STEPPER 1` (motor 28BYJ-48 + ULN2003 pe D9, A3, A4, A5). Dacă pe D9 e încă servo-ul SG90, el primește impulsurile motorului: se zbate o dată și apoi stă. Cu servo: `USE_STEPPER 0`.
2. **În sketch-ul mare joystick-ul NU mișcă direct clema.** Sus/jos schimbă ținta (ml/h), apăsat = confirmare alarmă. Clema o mișcă reglajul, după picăturile numărate. Fără picături (fără apă, senzorul nu vede), reglajul deschide clema până la capăt și apoi stă. Asta e normal. Ca să mișcați clema direct cu joystick-ul, folosiți `tests/test_stepper` (sau `tests/test_servo`).
3. **Se resetează?** Dacă pe LCD reapare „Agata punga...” / „Reluare perfuzie”, Uno repornește: motorul/servo-ul trage prea mult curent din USB. Puneți condensatorul 470–1000 µF între 5V și GND, alimentați ULN2003 (sau servo-ul) din 5V separat (powerbank / 4×AA) cu GND comun cu Uno.
4. **Ce vede Uno?** Serial Monitor pe portul Uno, 115200: 10 numere pe linie, de 10 ori pe secundă. Coloana 3 = ml/h măsurat (0 = nu numără picături → Pasul 3), coloana 5 = poziția clemei (0 deschis, 100 închis), coloana 6 = alarma.
5. **LCD gol sau pătrate** = contrastul (potențiometrul), nu codul.

## Fail-safe: ce se întâmplă fără curent

- Motorul 28BYJ-48 are reductor 1:64: **fără curent rămâne exact unde era** (nu se deschide singur, nu se închide singur). Între mișcări bobinele sunt oprite, deci consumă aproape nimic pe baterie.
- **Rola manuală a trusei rămâne pe tub, sub cutie, la vedere.** În funcționare normală e complet deschisă; DripGuard reglează. Dacă bateria moare sau cade curentul, asistenta reglează sau închide perfuzia din rolă, ca azi. Asta e „modul analogic”.
- Tubul trebuie să poată fi scos din clema printată fără scule (fantă laterală), ca să poată fi deschis de mână dacă motorul a rămas pe „închis”.
- **Bateria pentru demo:** un powerbank USB cu 2 ieșiri: una la Uno (USB-B), una la ESP32 (mufa de sus). Motorul trage ~250 mA doar cât se mișcă, din 5V-ul Uno-ului: e ok. Nu alimentați motorul din 3,3 V.
- La repornire, Uno citește din EEPROM unde a rămas clema și continuă de acolo.
- Fraza pentru juriu: „Dacă pică bateria, nu se întâmplă nimic periculos: clema rămâne pe loc, alarma de pe telefon tace, iar rola manuală e mereu acolo. E un regulator de perfuzie gravitațională, nu o pompă: nu poate împinge lichid.”

## Pasul 7: montajul în cutie

Ordinea contează: **calibrați în cutie**, pentru că pozițiile se schimbă.

1. Partea umedă (neagră, opacă), de sus în jos: camera de picurare în suport cu LED + LDR picături față în față; tubul coboară prin senzorul de aer (LED + LDR); apoi clema voastră printată cu motorul. Motorul cu axul spre interior, mufa lui albă spre peretele cu partea uscată. **Rola manuală iese sub cutie**, accesibilă.
2. Firele trec în partea uscată prin gaura din perete; etanșați cu silicon cald / bandă.
3. Partea uscată: Uno, placa ULN2003 (lângă peretele despărțitor, cablul motorului e scurt), ESP32 (USB-urile spre exterior), mini breadboard-ul cu divizorul, LCD + joystick pe capac, buzzer. **Bateria / powerbank-ul jos** în partea uscată (greutatea jos = cutia stă dreaptă pe stativ).
4. Dacă folosiți CAD-ul vostru (suport servo + cutia opacă pentru cameră): important e doar ca (a) LED-ul și LDR-ul să fie fix față în față, (b) să nu intre lumină, (c) servo-ul să nu se miște când apasă tubul.
5. După montaj refaceți rapid: Pasul 2 (unghiurile) și Pasul 3 (`DROP_THR`), apoi urcați sketch-ul mare cu valorile noi.
6. Lipiți o etichetă pe cutie cu `ANGLE_OPEN`, `ANGLE_CLOSED`, `DROP_THR`, `AIR_THR` (în caz că se pierde laptopul).

## Pasul 7b: dashboard-ul live cu Arduino prin USB (fără ESP32, fără Wi-Fi)

1. Uno legat la laptop prin USB, sketch-ul mare urcat. **Închideți Serial Monitor** din Arduino IDE (altfel portul e ocupat).
2. Deschideți `D:\Hackaton\dashboard\demo_live.html` (dashboard-ul pentru juriu, cu toate cazurile și jurnalul) în **Chrome** sau **Edge**. Varianta veche `index.html` merge la fel.
3. Click pe **„Conectează placa (USB)”** → alegeți portul Uno (COMx) → Connect.
4. Uno se resetează la conectare (e normal): 8 s „Agata punga...” / „Reluare perfuzie”, apoi pe ecran apar debitul, clema, volumul dat față de plan și graficele, de 2 ori pe secundă.
5. Butoanele merg direct la Uno: „Setează” debitul, „Pornește doza” (ex. 50 ml în 30 min), „Confirm alarma”.
6. Un click oriunde pe pagină la început, ca să meargă sunetul alarmei.
7. Cu ESP32 legat: alegeți portul ESP32 în loc de Uno (vin aceleași linii) sau `index.html?ip=<IP ESP32>` pe Wi-Fi, ca să apară și AI-ul.

**Demo fără perfuzie (fără apă):** în `demo_live.html`, după conectare, butonul „Picături simulate: PORNIT” face Uno-ul să calculeze picăturile din poziția reală a clemei, deci motorul se mișcă de-adevăratelea. Butoanele de sub el (perfuzie oprită, branula se înfundă, tub îndoit, punga coborâtă, pacient mișcat, aer, punga ~goală, punga goală, tub scos din clemă) declanșează fiecare caz. Pentru cardurile AI, legați dashboard-ul la **portul ESP32** (Uno rămâne în USB doar pentru curent): ESP32 trimite mai departe datele și comenzile și adaugă predicțiile AI.

Simulatorul (`simulation/simulator_browser_demo_v4.html`) rămâne pentru explicații și Plan B: arată aceleași funcții fără hardware.

## Pasul 8: scenariul de demo (3 minute)

**Cutia de pizza, pentru mâine:** decupați o fereastră pe capac pentru LCD și una pentru joystick; în interior, Uno + ULN2003 + breadboard-urile lipite cu bandă dublu adezivă. Pe peretele lateral: o **mică cutie neagră** (carton vopsit / bandă izolatoare) în jurul **camerei de picurare**, cu LED-ul și LDR-ul de picături pe fire lungi, față în față. Clema cu motor fixată de cutie, sub cameră; senzorul de aer pe tub între cameră și clemă. Rola manuală sub cutie, la vedere. **Important:** LDR-ul de picături nu poate rămâne pe breadboard: trebuie mutat pe camera de picurare. Dacă folosiți sticla de NaCl de 500 ml, puneți `BAG_ML = 500`.

Vezi [`demo.md`](demo.md). Pe scurt, pe bancul real:

1. Punga sus pe stativ, cutia pe stâlp, dashboard pe ecran, telefonul cu ntfy.
2. „50 ml în 30 min” din dashboard → debitul converge, „ml dați” urmează „ml planificați”.
3. Coborâți punga 30 cm → debitul scade, clema se deschide singură, debitul revine.
4. Strângeți tubul sub cutie → „PERFUZIE OPRITA”, buzzer, telefon.
5. Bulă de aer → clema se închide, telefon.
6. Repetați demo-ul de 5 ori, cu cronometru. **Filmați o rulare bună** (Plan B).

Plan B dacă ESP32 / Wi-Fi cad: Uno merge singur (reglaj + alarme locale). Spuneți: „asta e edge: nu depinde de internet”.

## Pasul 9: pe GitHub

1. GitHub Desktop → repo `Edge-Intelligence-hackaton-Drip-Guard-` → în stânga apar fișierele schimbate.
2. Verificați că **nu** apare niciun `secrets.h` și niciun `.docx`. Dacă apare, click dreapta → Discard / Ignore.
3. Summary: „Demo hardware v3: fix comenzi ESP32->Uno 9600, ghid pas cu pas, calibrare” → **Commit to main** → **Push origin**.
4. Nu atingeți branch-ul `old-local-cu-docx`.

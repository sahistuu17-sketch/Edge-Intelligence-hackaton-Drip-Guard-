# Montaj pas cu pas: Arduino Uno + ESP32 (v3, debit precis)

> **v3, 5 dec seara:** după feedbackul unui chirurg am scos senzorul de temperatură (infiltrația pe căldură are prea multe surse de eroare). Focus: debit precis, volum dat = volum planificat, perfuzie oprită, aer, predicții. Ce s-a schimbat: [`v3_flux.md`](v3_flux.md).

Schema: [Uno](../hardware/wiring/breadboard_placa1_uno_fara_scurgere.png), [LCD](../hardware/wiring/breadboard_placa2_lcd.png), [ESP32-S3](../hardware/wiring/breadboard_placa3_esp32s3_v3_flux.png), [cutia](../hardware/cutie/cutie_v3.png). Punga: **250 ml**, trusa: **20 picături/ml** (5000 de picături la o pungă).

**Regula:** o piesă odată. O legați, urcați testul ei, vedeți că trece, abia apoi treceți la următoarea. Toate testele sunt în `firmware/tests/`.

## Ce cod merge pe ce placă

| Placă | Sketch | Ce face |
|---|---|---|
| Arduino Uno | `firmware/uno/dripguard_uno_kit/` | DETECT + ACT: picături, aer, clemă (PID + praguri fixe), buzzer, releu, LCD. **Singurul care închide clema.** |
| ESP32 | `firmware/esp32/dripguard_bridge/` | PREDICT: când se termină punga/doza, „ridicați punga în ~X min”, AI pe cip (branula se înfundă, tub îndoit, punga coborâtă, pacient mișcat), Wi-Fi, dashboard, alertă ntfy. Nu atinge clema. |
| Laptop | `ml/laptop_ai.py` | Strânge date, antrenează, exportă modelul pentru ESP32. Plan B: rulează AI-ul pe laptop. |
| Browser | `dashboard/index.html` | Ecranul pentru juriu. |

Vechile `firmware/uno/dripguard_uno/` și `firmware/esp32/dripguard_esp32/` sunt pentru cântar (HX711), pe care nu îl avem. Nu le folosiți.

## Protocolul dintre plăci (v3)

- Uno → ESP32 și laptop (115200 baud, 10 linii pe secundă): `doza,rest,mlh,tinta,pozitie,alarma,aer,dat,plan,secFaraPicatura`
  - `doza` ml ai dozei în curs (0 = debit continuu), `rest` ml rămași în pungă (din picături), `mlh` debitul măsurat, `tinta` ml/h, `pozitie` clema 0–100 % închisă, `alarma` codul, `aer` diferența senzorului de aer, `dat` ml intrați de la start, `plan` ml care trebuiau să intre până acum, `secFaraPicatura` secunde de la ultima picătură.
  - Coduri alarmă: 0 OK, 1 PUNGA ~GOALA, 2 DEBIT MIC:RIDICA, 3 DOZA TERMINATA (închide), 4 AER IN TUB! (închide), 5 PUNGA GOALA! (închide), 6 PERFUZIE OPRITA, 7 CURGERE LIBERA. De la 2 în sus: alertă pe telefon.
- ESP32 / laptop → Uno (9600 baud pe D6, sau USB): `T120` = țintă 120 ml/h (20–250), `D100,60` = doză de 100 ml în 60 min (clema se închide la final), `D0,0` = anulează doza, `A` = confirmare alarmă. Fiecare cu `\n` la final.
- ESP32 pe USB: retrimite linia Uno-ului și scrie mesaje care încep cu `#` (`# AI: normal 0.93`, `# Wi-Fi OK ...`).
- Dashboard ↔ ESP32: WebSocket pe portul 81, JSON de 2 ori pe secundă (`dose,left,mlh,target,pos,alarm,air,given,plan,since,acc,etaBag,etaDose,raiseIn,ml,mlc,sim`); comenzi `target:120`, `dose:100,60`, `ack`.

## Instalare (o singură dată)

1. Arduino IDE 2. Boards Manager: „Arduino AVR Boards” și „esp32 by Espressif Systems” (3.x).
2. Library Manager: `Servo`, `LiquidCrystal` (sau `LiquidCrystal I2C`), `WebSockets` (Markus Sattler).
3. Python 3: `pip install pyserial websockets numpy scikit-learn`.
4. Dacă ESP32 nu apare pe port: driver CP210x sau CH340 (scrie pe cipul de lângă mufa USB).

## Pașii de montaj

| # | Ce legați | Piese | Test | Gata când |
|---|---|---|---|---|
| 0 | Șinele breadboard-ului: 5V Uno → șina roșie, GND → șina albastră | Uno, breadboard, 2 fire | — | Uno pornește din USB |
| 1 | Joystick: +5V, GND, VRy → A2, SW → D13 | joystick, 4 fire | `test_joystick` | sus < 300, jos > 700, apăsare = 1 |
| 2 | Clema: servo SG90 → D9 + condensator 470–1000 µF | SG90, condensator, clema construită | `test_servo` | tubul se deschide și se închide complet de 10 ori, Uno nu se resetează. Notați `ANGLE_OPEN` și `ANGLE_CLOSED`. |
| 3 | Senzor picături: LED + 220 Ω, LDR + 10 kΩ → A0, pe camera de picurare | LED alb, LDR, 220 Ω, 10 kΩ, bandă neagră | `test_drop_sensor` | picăturile numărate în 60 s = cele numărate cu ochii (±1). Notați `DROP_THR`. |
| 4 | Senzor aer: la fel, pe tub → A1 | LED, LDR, 220 Ω, 10 kΩ | `test_air` | bula de aer dă peste 100, tubul plin sub 30. Notați `AIR_THR`. |
| 5 | ~~Scurgere~~: scos din proiect (5 dec). A3 rămâne liber. | — | — | — |
| 6 | Buzzer → D8, releu → D10 (+ LED mare pe contacte) | buzzer activ, modul releu, LED | `test_buzzer_relay` | bip și clic o dată pe secundă |
| 7 | LCD 1602 + potențiometru | LCD, potențiometru 10 kΩ, 220 Ω | `test_lcd` | se vede „DripGuard OK” |
| 8 | **Sketch-ul complet pe Uno** | — | `dripguard_uno_kit` | LCD-ul arată ml/h corect (±10 % față de cronometru), alarma de aer închide clema sub 1 s. **Checkpoint 1.** |
| 9 | Legătura Uno → ESP32: divizor 1 kΩ + 2 kΩ pe D1 → GPIO18 (S3; la ESP32 clasic GPIO16), GPIO17 → D6, GND comun | ESP32, 1 kΩ, 2 kΩ, 3 fire | `test_uno_to_esp32` pe Uno + `test_esp32_link` pe ESP32 | **înainte:** multimetrul arată sub 3,4 V în punctul dintre rezistoare. Apoi ESP32 afișează liniile Uno-ului, iar Uno afișează `T120`. |
| 10 | ~~Temperaturi~~: scoase din proiect (v3). Pe ESP32 rămân doar legătura cu Uno și LED-ul pe GPIO2. | — | — | — |
| 11 | Wi-Fi + alertă pe telefon | hotspot 2,4 GHz, aplicația ntfy | `test_esp32_wifi` | pe telefon apare „Test DripGuard” |
| 12 | **Sketch-ul complet pe ESP32** + dashboard | — | `dripguard_bridge` | `dashboard/index.html?ip=<IP-ul ESP32>` arată date live; o bulă de aer → banner roșu + notificare. **Checkpoint 2.** |
| 13 | AI-ul cu date reale | stand complet | vezi mai jos | `evaluate` dă o cifră pe setul de test; ESP32 afișează aceeași clasă ca laptopul |

## Pasul 8 în detaliu: valorile de calibrat în `dripguard_uno_kit.ino`

`DROPS_PER_ML` (de pe trusă), `BAG_ML = 250`, `ANGLE_OPEN`, `ANGLE_CLOSED`, `DROP_THR`, `AIR_THR`. Fără ESP32 legat: `WITH_ESP32 0`. Noi în v3: `STOP_MIN_S` (15 s fără picătură = perfuzie oprită), `LOWFLOW_S`, `CATCHUP_MIN`.

PID: limita integralei e acum `100 / Ki` (clema poate parcurge toată cursa), cu anti-windup. Testați la 60, 120 și 200 ml/h. Oscilează: `Kp` 0.8 → 0.5. Prea lent: `Ki` 0.05 → 0.08. Un singur parametru odată.

## Pasul 13: AI-ul

1. Uno + ESP32 pornite, laptopul pe **portul ESP32**. Închideți Serial Monitor.
2. Câte 4–5 înregistrări de 1–2 minute pentru fiecare situație: `python ml/laptop_ai.py COM5 collect normal`, apoi `branula_se_infunda` (strângeți încet tubul de sub clemă cu o clemă de rufe sau cu degetele, pe 30 s), `tub_indoit` (îndoiți tubul de câteva ori), `punga_coborata` (coborâți punga 30 cm dintr-o dată), `pacient_miscat` (mișcați scurt tubul/brațul). Ctrl+C la final.
3. Câte o înregistrare din fiecare, făcută de alt coleg sau mai târziu, o mutați în `ml/data/test/`. Nu se folosește la antrenare.
4. `python ml/laptop_ai.py evaluate` → acuratețea pe setul de test (cifra pentru pitch).
5. `python ml/laptop_ai.py export` → scrie `firmware/esp32/dripguard_bridge/dg_model.h`. Urcați din nou `dripguard_bridge` pe ESP32.
6. Verificare: `python ml/laptop_ai.py COM5 run` pe portul ESP32 afișează predicția laptopului; în aceleași linii ESP32 scrie `# AI: ...`. Trebuie să fie aceeași clasă. (Verificat pe modelul de probă v3: C++ și Python dau aceeași clasă și aceeași probabilitate.)

`dg_model.h` din repo e un **model de probă** pe date sintetice (`python ml/laptop_ai.py demo-model`), doar ca totul să compileze. Înlocuiți-l la pasul 5.

**Plan B:** dacă AI-ul pe ESP32 nu merge până duminică la 09:00, rulați `python ml/laptop_ai.py COM5 run` și deschideți `dashboard/index.html?ip=localhost:8081`. Uno rămâne neschimbat.

## Cum ajung fișierele pe GitHub

1. Fișierele noi sunt în `D:\Hackaton` (copia locală a repo-ului).
2. GitHub Desktop → Current repository: `Edge-Intelligence-hackaton-Drip-Guard-` → apar fișierele schimbate în stânga.
3. Jos, la Summary: „Cod complet Uno + ESP32, teste, schemă, punga de 250 ml” → **Commit to main** → **Push origin**.
4. Ceilalți: **Fetch origin** → **Pull**.
5. Nu urcați `secrets.h` (e în `.gitignore`). Verificați înainte de push că nu apare în listă.

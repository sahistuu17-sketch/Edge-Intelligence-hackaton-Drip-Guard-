# DripGuard

> **Hackathon, track Embedded.** Tema: *Edge Intelligence – Hardware That Detects, Predicts & Acts Locally*

**DEBIT PRECIS pe o perfuzie gravitațională, la o fracțiune din prețul unei pompe.** Un clip care numără picăturile, reglează singur debitul strângând tubul cu un servo (PID pe debit și pe volum), dă o doză exactă („100 ml în 60 min”), se oprește la aer, la pungă goală și la doza terminată și sună când perfuzia s-a oprit (branulă blocată). **Totul se decide pe dispozitiv, fără cloud.** ESP32 prezice când se termină punga/doza și când clema nu mai poate ține debitul („ridicați punga în ~X min”), iar un model AI pe cip recunoaște din timp branula care se înfundă, tubul îndoit sau punga coborâtă.

v3 (5 dec seara), după feedbackul unui chirurg: fără senzor de temperatură. Detalii în [`docs/v3_flux.md`](docs/v3_flux.md).

Prima piață: clinici veterinare și simulatoare de training (fără certificare MDR). Îngrijirea la domiciliu a oamenilor vine mai târziu.

## Versiunea de hackathon (Uno + ESP32)

Uno face partea de siguranță (picături, aer, clemă), ESP32 face AI-ul pe cip, Wi-Fi și alerta pe telefon. Punga: 250 ml. Montaj pas cu pas, protocol și GitHub: [`docs/montaj.md`](docs/montaj.md). Schema: [Uno](hardware/wiring/breadboard_placa1_uno_fara_scurgere.png), [LCD](hardware/wiring/breadboard_placa2_lcd.png), [ESP32-S3](hardware/wiring/breadboard_placa3_esp32s3_v3_flux.png), [cutia](hardware/cutie/cutie_v3.png).

## Cum funcționează

| | Ce face | Unde e în cod |
|---|---|---|
| **Detect** | picături (LDR), aer în tub (LDR), perfuzie oprită, volum dat vs planificat | `firmware/uno/dripguard_uno_kit/` |
| **Predict** | timp până la pungă/doză goală, „ridicați punga în ~X min” (tendința clemei), RandomForest pe cip pe 20 s: `normal`, `branula_se_infunda`, `tub_indoit`, `punga_coborata`, `pacient_miscat` | `firmware/esp32/dripguard_bridge/`, `ml/laptop_ai.py` |
| **Act** | PID pe servo ține debitul și recuperează volumul rămas în urmă (max ±20 %); pragurile fixe închid tubul la aer, pungă goală, doză terminată; buzzer, releu, notificare ntfy | `firmware/uno/dripguard_uno_kit/` |

Regula de siguranță: **pragurile fixe pot închide tubul, AI-ul doar alertează.**

## Structura

| Folder | Ce conține |
|---|---|
| `firmware/uno/` | Etapa 1: prototipul din kit pe Arduino Uno (LDR, servo, HX711, LCD) |
| `firmware/esp32/` | Etapa 2: ESP32-S3 cu Wi-Fi, WebSocket, ntfy și locul pentru modelul AI |
| `firmware/tests/` | sketch-uri mici ca să testați câte o piesă |
| `simulation/` | simulator fără hardware: dashboard și demo înainte să aveți placa |
| `dashboard/` | pagina live pentru juriu (ESP32 prin Wi-Fi, Uno prin USB sau simulator) |
| `ml/` | datele de pe banc și modelul Edge Impulse |
| `hardware/` | scheme de conexiuni, poze cu montajul |
| `docs/` | demo, pitch, validare |

## Pornire rapidă

**Fără hardware (simulator):**
```
pip install websockets
python simulation/simulator.py
```
Apoi deschideți `dashboard/index.html?ip=localhost:8081&sim=1` în Chrome. Detalii în [simulation/README.md](simulation/README.md).

**Cu Arduino Uno (Etapa 1):** deschideți `firmware/uno/dripguard_uno/dripguard_uno.ino` în Arduino IDE 2. Pași în [firmware/README.md](firmware/README.md).

**Cu ESP32-S3 (Etapa 2):** copiați `firmware/esp32/dripguard_esp32/secrets.example.h` ca `secrets.h`, completați hotspot-ul și topicul ntfy, apoi urcați sketch-ul. Deschideți `dashboard/index.html?ip=<IP-ul plăcii>`.

## Echipa
- _Nume – business plan, hardware_
- _Nume – firmware_
- _Nume – dashboard, ML_
- _Nume – hardware, banc de test_
- _Nume – pitch_

## Licență
MIT – vezi `LICENSE`. Prototip de hackathon, **nu e dispozitiv medical** și nu se folosește pe pacienți.

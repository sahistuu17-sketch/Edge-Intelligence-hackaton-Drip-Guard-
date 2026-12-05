# DripGuard

> **Hackathon, track Embedded.** Tema: *Edge Intelligence – Hardware That Detects, Predicts & Acts Locally*

Un clip pe perfuzia gravitațională care numără picăturile, cântărește punga, vede aerul din tub, reglează singur debitul strângând tubul cu un servo și sună alarma când ceva merge prost. **Totul se decide pe dispozitiv, fără cloud.** Un model AI care rulează pe cip (Edge Impulse) recunoaște situații ca linia smulsă sau infiltrația și trimite alertă pe telefon.

Prima piață: clinici veterinare și simulatoare de training (fără certificare MDR). Îngrijirea la domiciliu a oamenilor vine mai târziu.

## Cum funcționează

| | Ce face | Unde e în cod |
|---|---|---|
| **Detect** | picături (IR), greutatea pungii (HX711), aer în tub (IR), temperatură și impedanță la branulă | `firmware/esp32/` |
| **Predict** | model Edge Impulse pe 8 semnale × 20 s: `normal`, `tub_indoit`, `ac_blocat`, `infiltratie`, `pacient_miscat`, `linie_smulsa` | `ml/`, `firmware/esp32/ml/` |
| **Act** | PID pe servo ține debitul la țintă; pragurile de siguranță închid tubul instant; buzzer + notificare ntfy pe telefon | `firmware/esp32/` |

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

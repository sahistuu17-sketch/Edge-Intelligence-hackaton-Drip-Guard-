# Simulator (v3, debit precis)

Două feluri de simulator, aceeași fizică și aceeași logică ca firmware-ul v3 (`firmware/uno/dripguard_uno_kit`, `firmware/esp32/dripguard_bridge`): PID cu recuperarea volumului, cele 8 alarme, predicțiile ESP32 și cele 5 clase AI.

## 1. În browser, fără nimic instalat

Deschideți cu dublu-clic:
- `simulator_browser_produs.html`: versiunea de produs (un ESP32-S3).
- `simulator_browser_demo.html`: montajul de la hackathon (Uno + ESP32), cu LCD-ul 16x2 și linia serială v3 exact ca pe placă.

Arată două stative unul lângă altul, aceeași perfuzie: **fără DripGuard** (rotița reglată o dată) și **cu DripGuard**. Bun pentru pitch: graficul „volum dat față de plan” arată de ce contează.

## 2. Python, pentru dashboard (Plan B la demo)

```
pip install websockets
python simulator.py              # ws://localhost:8081
python simulator.py --speed 10   # de 10 ori mai repede
```
Deschideți `dashboard/index.html?ip=localhost:8081&sim=1`. Apar butoanele „Simulare”. Același JSON ca `broadcast()` din `dripguard_bridge`.

| Buton / comandă | Ce se întâmplă | Alarma (Uno) | AI (ESP32) |
|---|---|---|---|
| Branula se înfundă (`occl`) | rezistența crește în ~5 min, clema se tot deschide | DEBIT MIC:RIDICA, apoi PERFUZIE OPRITA | `branula_se_infunda`, cu ~3 min înainte de oprire |
| Perfuzie oprită (`stop`) | picurarea se oprește brusc | PERFUZIE OPRITA după 15 s | `tub_indoit` |
| Tub îndoit (`kink`) | debitul scade la jumătate, neregulat | DEBIT MIC:RIDICA | `tub_indoit` |
| Punga coborâtă (`lower`) | presiunea scade cu 30 cm | – (PID-ul recuperează în ~1 min) | `punga_coborata`, apoi învață noua presiune |
| `raise` (doar terminal) | punga ridicată 30 cm | – (PID-ul închide clema) | – |
| Pacient mișcat (`move`) | 2 minute de oscilații | – | `pacient_miscat` |
| Aer în tub (`air`) | bulă la senzor | AER IN TUB! (clema închisă) | – |
| Pungă goală (`empty`) | derulează rapid până la 45 ml | PUNGA ~GOALA, apoi PUNGA GOALA! | ora la care se termină |
| Curgere liberă (`fast`) | tubul iese din clemă | CURGERE LIBERA | – |
| Reset (`reset`) / `ack` | pungă nouă / confirmare (cine confirmă a rezolvat cauza) | | |
| `target:120`, `dose:100,60` | țintă sau doză, ca de pe dashboard | DOZA TERMINATA la final | ora la care e gata doza |

`python simulator.py --serial` scrie în plus linia serială v3 a Uno-ului (`doseMl,leftMl,mlh,target,pos,alarm,air,givenMl,planMl,sinceDrop`), 10 pe secundă.

## Date sintetice

```
python simulator.py --csv occl.csv --event occl --seconds 600
```
Coloane: `timestamp` (ms) + cele 10 ale protocolului v3 + `label` (clasa corectă) + `ai_sim` (ce a zis simulatorul). Doar ca să testați fluxul de antrenare.

## Ce să spuneți juriului

- „AI-ul” din simulator e un set de reguli pe aceleași caracteristici pe care le vede modelul (rezistența liniei, panta ei, salturile, oscilația). Pe placă rulează modelul antrenat pe datele voastre.
- Fizica e simplificată (debit = presiune / rezistență). Rotița pierde încet din debit în timp, iar mărimea efectului aici e aproximativă.
- Cifrele din pitch (precizie, timp de detecție) vin **doar** din măsurătorile pe banc, nu din simulator.

## v4: clema cu came pe motor pas cu pas (28BYJ-48 + ULN2003)

Aceleași funcții ca v3 (protocol serial și JSON neschimbate). Diferențele:
- clema e o camă pe motorul pas cu pas: 0–1800 pași (`STEPS_CLOSED`), 1 pas la 3 ms. Închiderea completă durează 2–3 secunde. Primii ~20 % din cursă nu ating tubul, apoi debitul scade neliniar;
- PID-ul pentru camă folosește Kp 0,4 și Ki 0,03, iar poziția are zecimale (la fel ca în firmware);
- totul merge pe powerbank. La 15 % baterie ESP32 trimite pe telefon cât mai ține. Fără curent, cama rămâne pe loc (o ține reductorul) și perfuzia curge la ultimul debit;
- modul analogic: asistenta scoate tubul din clemă și reglează rola clasică;
- la repornire, poziția clemei, volumul și o alarmă care închisese clema revin din EEPROM. Picăturile căzute cât a fost oprit nu sunt numărate.

Fișiere:
- browser: `simulator_browser_produs_v4.html` și `simulator_browser_demo_v4.html`;
- Python: `python simulator_v4.py` (aceleași opțiuni ca v3, plus evenimentele `batt`, `roller`, `power`).

# Simulator

Imită ESP32-ul fără nicio piesă: aceeași logică de siguranță, același PID, același JSON pe WebSocket. Folosiți-l ca să lucrați la dashboard și la pitch înainte să fie gata montajul, și ca plan B la demo.

## Pornire
```
pip install websockets
python simulator.py
```
Deschideți în Chrome: `dashboard/index.html?ip=localhost:8081&sim=1`. Apare un rând de butoane „Simulare”.

| Buton / comandă în terminal | Ce se întâmplă |
|---|---|
| Aer în tub (`air`) | tubul se închide instant, banner roșu |
| Pungă goală (`empty`) | greutatea scade sub prag, tubul se închide |
| Ac blocat (`occl`) | picăturile se opresc, servo se deschide la maxim, apoi OCLUZIE |
| Tub îndoit (`kink`) | debitul scade neregulat, PID-ul încearcă să compenseze |
| Linie smulsă (`pull`) | impedanța sare, tubul se închide, AI: `linie_smulsa` |
| Infiltrație (`infil`) | în ~1 minut ΔT crește și impedanța scade, apoi alertă |
| Pacient mișcat (`move`) | salturi scurte de debit și impedanță |
| Curgere liberă (`fast`) | debit mult peste țintă cu servo închis |
| Reset (`reset`) | pungă plină, totul normal |
| Confirm alarma (`ack`) | ca butonul de pe placă |

Eticheta „AI pe dispozitiv” din simulator e **simulată** (vine direct din eveniment). Spuneți asta clar dacă arătați simulatorul juriului.

## Date sintetice pentru Edge Impulse
Ca să testați tot fluxul (upload → antrenare → deploy) înainte de bancul de test:
```
python simulator.py --csv normal.csv --event none --seconds 60
python simulator.py --csv smulsa.csv --event pull --seconds 30
```
CSV-ul are aceleași coloane ca `logCsv()` din firmware, plus `timestamp` în ms. **Nu folosiți acuratețea pe date sintetice în pitch:** cifrele din pitch vin doar din datele măsurate pe banc.

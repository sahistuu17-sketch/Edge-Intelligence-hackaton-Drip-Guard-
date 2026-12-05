# ML (Edge Impulse)

- `data/` – înregistrările de pe bancul de test (CSV). Datele brute mari merg în `data/raw/` (ignorat de git).
- `notebooks/` – explorare, dacă e nevoie.
- `models/` – zip-ul exportat din Edge Impulse (biblioteca Arduino), pentru arhivă.

**Clase:** `normal`, `tub_indoit`, `ac_blocat`, `infiltratie`, `pacient_miscat`, `linie_smulsa`. Dacă modelul confundă `tub_indoit` cu `ac_blocat`, comasați-le în `ocluzie`.

**Semnale (8 axe, 10 Hz):** dpm, greutate, debitCantar, aer, tSite, tRef, z, unghi (vezi `logCsv()` din firmware).

**Flux:** ESP32 cu `LOG_CSV 1` → Edge Impulse (data forwarder sau upload CSV) → fereastră 20 s, pas 2 s → antrenare → Deployment → Arduino library → `firmware/esp32/ml/`.

Păstrați un set de test cinstit: înregistrări făcute în altă zi sau de alt coleg, pe care modelul nu le vede la antrenare. Cifra din pitch vine de acolo.

Ca să testați fluxul înainte de banc: `simulation/simulator.py --csv` (vezi `simulation/README.md`).

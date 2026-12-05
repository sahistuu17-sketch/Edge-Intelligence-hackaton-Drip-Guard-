# ML (v3, debit)

Totul e în `laptop_ai.py` (strângere date, antrenare, evaluare cinstită, export pentru ESP32, Plan B live). Pași: `docs/montaj.md`, pasul 13.

**Clase:** `normal`, `branula_se_infunda`, `tub_indoit`, `punga_coborata`, `pacient_miscat`.

**Semnale (protocol v3, 10 Hz):** din linia Uno-ului se folosesc debit / țintă, poziția clemei și secundele de la ultima picătură, pe ferestre de 20 s (16 caracteristici, aceleași în `features()` și în `dg_features.h`).

- `data/` – înregistrările de pe stand (`eticheta_HHMMSS.csv`). `data/test/` – înregistrări păstrate deoparte pentru cifra din pitch.
- `python laptop_ai.py demo-model` – modelul de probă din date sintetice (doar ca să compileze; nu e cifră de pitch).

AI-ul doar avertizează. Clema o mișcă doar Uno-ul, după praguri fixe.

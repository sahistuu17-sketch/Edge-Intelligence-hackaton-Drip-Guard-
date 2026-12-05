# DripGuard v3: debit precis (5 dec seara)

## De ce am schimbat
Feedback de la un chirurg (conversație reală, 5 dec):
- „Debitmetria e bombă. Dacă e mai ieftin ca un injectomat, clar se merită.”
- Infiltrația detectată cu senzor de căldură pe piele: „are super multe surse de erori”, iar dacă nu e chimioterapie sau anumite medicamente, se resoarbe în câteva zile.
- Complicația principală e că perfuzia nu merge, de obicei din cauza branulei.
- Perfuziile gravitaționale nu sunt precise ca debit. Unele medicamente trebuie date în 1–2 ore, la o rată anume. Injectomatele sunt scumpe și de obicei sunt doar pe ATI.

Deci: **scoatem temperatura** și facem din DripGuard o **pompă ieftină pentru perfuzia gravitațională**: debit exact, doză exactă, oprire sigură, alertă când perfuzia s-a oprit.

## Ce face acum
| | Ce | Unde |
|---|---|---|
| Detect | picături (LDR), aer (LDR), perfuzie oprită (fără picătură 15 s sau 4 picături ratate), volum dat vs planificat | Uno |
| Act | PID pe servo ține debitul; recuperează volumul rămas în urmă (max ±20 %, în 10 min); mod doză `D100,60` = 100 ml în 60 min, clema se închide la final; închide la aer și pungă goală; nu deschide clema la nesfârșit când nu curge (anti-bolus) | Uno |
| Predict | punga/doza se termină în X min; „ridicați punga în ~X min” (tendința clemei din ultimele 5 min); AI pe cip: `branula_se_infunda`, `tub_indoit`, `punga_coborata`, `pacient_miscat` | ESP32 |

Regula rămâne: **pragurile fixe pe Uno pot închide clema, AI-ul doar avertizează.**

## Ce s-a scos din hardware
MCP9700A / termistor / DHT11 de pe ESP32 și brațul fals cu apă caldă. Pe ESP32 rămân doar: RX (GPIO18) prin divizor, TX (GPIO17) → Uno D6, GND comun, LED pe GPIO2. Schema: `hardware/wiring/breadboard_placa3_esp32s3_v3_flux.png`. Uno: neschimbat (`breadboard_placa1_uno_fara_scurgere.png`).

## Cutia unică
`hardware/cutie/cutie_v3.png`: 165 × 210 × 80 mm, compartiment umed negru (camera de picurare + senzor aer + clema servo) separat de electronică printr-un perete anti-stropi. Puneți CAD-ul vostru în `hardware/cad/`. Model 3D gata de printat (STL + sursă OpenSCAD + montaj): [`hardware/cutie/README.md`](../hardware/cutie/README.md).

## Testul de precizie (cifra pentru pitch)
1. Cântar de bucătărie sub un pahar la capătul tubului (1 g apă = 1 ml), tara cu paharul gol.
2. Din dashboard: doză 50 ml în 30 min (`dose:50,30`).
3. La final (clema se închide singură): eroare = (grame − 50) / 50 × 100.
4. Repetați la 60, 120 și 200 ml/h, câte 2 ori. Comparați cu aceeași perfuzie reglată de mână cu rotița (la fel de lung). Asta e cifra „X % față de Y % la reglaj manual”.

## AI: date noi pe stand
`python ml/laptop_ai.py COM5 collect <eticheta>`, câte 4–5 înregistrări de 1–2 min:
- `normal`
- `branula_se_infunda`: strângeți încet tubul SUB clemă cu degetele / o clemă de rufe, pe 30 s
- `tub_indoit`: îndoiți tubul de câteva ori
- `punga_coborata`: coborâți punga 30 cm dintr-o dată
- `pacient_miscat`: mișcați scurt tubul

Apoi `evaluate` și `export` (pașii din `montaj.md`, pasul 13). Până atunci, `dg_model.h` e model de probă (`demo-model`).

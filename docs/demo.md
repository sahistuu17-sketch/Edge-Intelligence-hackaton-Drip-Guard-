# Demo v3 (3 minute): debit precis

Un om vorbește, unul acționează pe banc. Repetați de minimum 5 ori, cu cronometru.

| Timp | Ce spui | Ce face colegul | Ce vede juriul |
|---|---|---|---|
| 0:00–0:25 | „Unele medicamente trebuie date exact în 1–2 ore. Pompele cu seringă sunt scumpe și stau mai ales pe ATI. Restul spitalului numără picături cu ceasul.” | Arată perfuzia cu cutia DripGuard pe stativ | Dashboard verde |
| 0:25–1:00 | „Îi spun: 50 ml în 30 de minute. DripGuard găsește singur poziția clemei.” | Din dashboard: doză 50 ml / 30 min | Debitul converge la țintă, graficul „ml dați” lipit de „ml planificați”, „Doza se termină în ~30 min” |
| 1:00–1:30 | „Punga a fost coborâtă, cum se întâmplă când pacientul e mutat. O perfuzie normală ar încetini. DripGuard compensează.” | Coboară punga 30 cm | Debitul scade, clema se deschide, debitul revine; AI: `punga_coborata` |
| 1:30–2:05 | „Complicația nr. 1, spusă de un chirurg: perfuzia nu mai merge din cauza branulei.” | Strânge tubul sub clemă | AI avertizează `branula_se_infunda` înainte de oprire; apoi „PERFUZIE OPRITA”, buzzer, telefon |
| 2:05–2:25 | „Aer în tub: clema se închide sub o secundă.” | Bulă de aer cu seringa | Banner roșu, clema închisă, telefon |
| 2:25–3:00 | „Pe banc: X % eroare față de Y % la reglaj manual. Totul pe cip, fără internet, sub 300 de lei în componente.” | Ridică cutia | Slide-ul cu rezultatele |

## Pregătire
- Dashboard pe ecran mare, telefonul cu ntfy vizibil. Un click pe pagină la început (pentru sunet).
- Pentru „punga coborâtă”: punga pe un cârlig pe care îl puteți coborî repede.
- Dacă Wi-Fi-ul cade, Uno continuă să regleze și să sune local. Spuneți asta: e chiar mesajul „Edge Intelligence”.

## Plan B
1. Filmați demo-ul complet cu o seară înainte.
2. `python ml/laptop_ai.py COM5 run` + `dashboard/index.html?ip=localhost:8081` (AI pe laptop).
3. Simulatorul (`simulation/`), spunând că e simulare.

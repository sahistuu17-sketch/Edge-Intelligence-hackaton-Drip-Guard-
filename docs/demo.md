# Demo (3 minute)

Un om vorbește, unul acționează pe banc. Repetați de minimum 5 ori, cu cronometru.

| Timp | Ce spui | Ce face colegul | Ce vede juriul |
|---|---|---|---|
| 0:00–0:20 | „Asta e o perfuzie gravitațională, ca acasă la un pacient sau într-o clinică veterinară. Asistentul numără picăturile cu ceasul și apoi pleacă.” | Arată bancul și brațul | Bancul, dashboard verde |
| 0:20–0:50 | „Setez 150 ml/h. DripGuard găsește singur poziția.” | Setează ținta din dashboard | Servo se mișcă, debitele converg spre țintă |
| 0:50–1:20 | „A intrat aer în tub.” | Ridică punga sau introduce o bulă cu o seringă | Tubul se închide sub o secundă, buzzer, banner roșu, telefon |
| 1:20–1:30 | „Asistentul confirmă.” | Apasă „Confirm alarma” | Verde din nou |
| 1:30–2:20 | „Pisicile își smulg linia. Un model AI care rulează pe cip, fără internet, îl recunoaște.” | Smulge branula din braț | Tub închis, „linie_smulsa 9x%”, telefon |
| 2:20–3:00 | „Totul costă sub 300 de lei în componente, față de mii de lei o pompă de perfuzie. Pe datele de test: X% acuratețe.” | Ridică dispozitivul | Slide-ul cu rezultatele |

## Pregătire
- Dashboard pe ecran mare, telefonul cu ntfy vizibil lângă banc.
- Un click pe pagină la început, altfel browserul nu pornește sunetul.
- Dacă Wi-Fi-ul cade, ESP32 continuă să regleze și să sune local. Spuneți asta: e chiar mesajul „Edge Intelligence”.

## Plan B
1. Filmați demo-ul complet cu o zi înainte. Dacă ceva cade live: „vă arăt înregistrarea de aseară”.
2. A doua placă ESP32 programată și un alimentator de rezervă.
3. Simulatorul (`simulation/`) rulează pe orice laptop. Folosiți-l doar ca rezervă și spuneți că e simulare.

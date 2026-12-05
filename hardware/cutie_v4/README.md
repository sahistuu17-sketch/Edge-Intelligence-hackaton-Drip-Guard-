# Cutia v4: doză de electrician + clema voastră cu came

Pentru demo, nu printați o cutie nouă. Luați o **doză aplicată IP65 de ~190×140×70 mm** de la orice magazin de bricolaj. Exemplu: [Pawbol 190×140 mm IP65, Hornbach, 51,76 lei](https://www.hornbach.ro/p/doza-aplicata-pentru-legaturi-pawbol-190x140-mm-ip65-gri/10567245/). Varianta mai mică, [150×110×70 cu capac transparent (35,49 lei)](https://www.hornbach.ro/p/doza-aplicata-pentru-legaturi-pawbol-150x110-mm-ip65-gri-cu-capac-transparent/10567243/), e prea mică dacă puneți și powerbank-ul înăuntru. Orice doză de aceeași mărime de la Dedeman sau Leroy Merlin e la fel de bună. Verificați stocul din magazinul din Cluj înainte să mergeți.

![așezare](cutie_v4_doza_pawbol.png)

## Ce intră în cutie (partea uscată)
- Uno, ESP32-S3, ULN2003, releu și buzzer, plus un breadboard de jumătate pentru LDR-uri și rezistențe. Breadboard-urile mari nu încap.
- Powerbank-ul de 10000 mAh stă pe fund, lângă plăci, prins cu velcro.
- Pe capac: LCD-ul 16×2 (decupaj 72×25 mm), joystick-ul (gaură Ø22) și 3 LED-uri.
- Găuri în pereți:
  - USB-ul Uno, pentru programare;
  - USB-C-ul powerbank-ului, pentru încărcare;
  - o gaură Ø12–14 pentru cablul motorului (mufa JST are ~10 mm) și firele senzorilor. Puneți o presetupă sau bandă izolatoare.

## Ce stă afară (partea udă)
- **Clema voastră gri cu came și 28BYJ-48** se prinde pe peretele drept al cutiei, cu 2 șuruburi M3 și un distanțier. Tubul trece prin canalul clemei, iar cutia rămâne uscată.
- **Senzorul de picături** (LED + LDR) stă pe camera de picurare, deasupra clemei. Faceți-i o cutiuță neagră din carton sau printată: lumina din sală îl încurcă.
- **Senzorul de aer** stă pe tub, sub clemă.
- **Rola clasică** a trusei de perfuzie rămâne pe tub, sub DripGuard, complet deschisă. Ea este modul analogic: dacă se descarcă powerbank-ul, asistenta scoate tubul din clema cu came și reglează debitul din rolă. Simulatorul v4 arată exact asta.
- Cutia se prinde de stativ cu 2 coliere sau cu o bridă de țeavă.

## De verificat pe banc
- **Pașii:** la câți pași nu mai picură (`STEPS_CLOSED`, ~1800). Folosiți `firmware/tests/test_stepper`.
- **Powerbank-ul să nu se oprească singur.** Multe powerbank-uri se opresc la sub ~50–100 mA. Uno + ESP32 cu Wi-Fi trag ~190 mA, deci de obicei e OK. Dacă se oprește singur, LED-ul de la releu sau un rezistor de sarcină îl ține pornit.
- **Ce se întâmplă fără curent:** motorul nu se învârte, pentru că reductorul 1:64 ține cama pe loc. Opriți powerbank-ul în timpul demo-ului și arătați că debitul rămâne.

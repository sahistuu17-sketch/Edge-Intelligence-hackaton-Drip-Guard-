# Cutia DripGuard v3 (model 3D)

Model 3D printabil după desenul [`cutie_v3.png`](cutie_v3.png): o singură cutie pe stativ, 165 × 210 × 80 mm.
Stânga = compartimentul **UMED** (camera de picurare, senzorul de picături, senzorul de aer, clema cu servo), separat de **USCAT** (Uno, ESP32-S3, LCD, joystick) printr-un perete anti-stropi. Fără senzor de temperatură și fără senzor de scurgere (scoase după feedbackul chirurgului).

| Vedere | |
|---|---|
| ![asamblat](vedere_asamblat.png) | ![interior](vedere_interior.png) |

## Piesele (STL gata de pus în slicer)

| Fișier | Buc. | Cum se printează | Material | Timp aprox.* |
|---|---|---|---|---|
| `carcasa.stl` | 1 | spatele pe pat (deja orientat), 165 × 210 × 77 | **PLA negru** (partea umedă trebuie să fie opacă) | 10–14 h |
| `usa_umed.stl` | 1 | fața pe pat | **PLA negru** | 1,5 h |
| `capac_uscat.stl` | 1 | fața pe pat | orice culoare | 2,5 h |
| `prindere.stl` | 2 | culcată, jgheabul în sus | orice | 30 min |
| `cama.stl` | 1 | plată | PLA/PETG, 100 % umplere | 10 min |

\*Estimare la 0,2 mm, 3 perimetre, 15–20 % umplere. Încape pe un pat de 220 × 220. Carcasa are nevoie de suporturi doar sub raftul ESP32 și sub suporturile camerei („touching buildplate” nu ajunge: puneți „everywhere”).

**Nu aveți 14 h până duminică?** Printați doar `usa_umed` + `capac_uscat` + `cama` și faceți carcasa din carton gros / placaj, cu aceleași cote; sau printați doar partea umedă (tăiați modelul în slicer la X = 58).

## Înainte de print: MĂSURAȚI și schimbați în `dripguard_cutie.scad`

| Parametru | Ce e | Valoare acum |
|---|---|---|
| `ch_d` | Ø camerei de picurare a trusei voastre | 22 |
| `tube_w` | Ø exterior al tubului | 4,2 |
| `sg`, `sg_tab_span` | servo-ul SG90 (corp, urechi) | 22,8 × 22,7 × 12,4; 32,4 |
| `cam_r` | ax servo → axa tubului (10–15) | 12 |
| `pole_d` | Ø stâlpul stativului | 26 |
| `uno`, `shelf_z` | unde stau Uno și raftul ESP32 | vezi fișierul |

Apoi: OpenSCAD (gratuit) → deschideți fișierul → schimbați `PART = "carcasa"` → F6 → Export STL. Sau din linia de comandă:
```
openscad -D 'PART="carcasa"' -o carcasa.stl dripguard_cutie.scad
```
`PART = "asamblat"` / `"interior"` arată tot montajul (pentru poze în pitch).

## Montaj

1. **Prinderile** pe spate: 2 × 2 șuruburi M3 din interior. Apoi cutia pe stâlp cu 2 coliere de 5 mm (prin fante) sau bandă velcro.
2. **Servo**: corpul intră prin placa din compartimentul umed, cu axul spre față; urechile cu cele 2 șuruburi mici din kit. Firul trece spre spate.
3. **Cama** pe brațul simplu al servo-ului (brațul intră în locașul de dedesubt), cu șurubul brațului + o picătură de lipici. Rulați `test_servo`: în poziția „deschis” cama nu atinge tubul, în „închis” tubul e strâns pe nicovală. Notați `ANGLE_OPEN` / `ANGLE_CLOSED`.
4. **LED + LDR picături**: în tunelurile Ø5,2 de la inelul senzorului, față în față. **LED + LDR aer**: la fel, la blocul de aer.
5. **Firele** din partea umedă trec în partea uscată prin gaura Ø5 din peretele anti-stropi (sus), apoi silicon cald.
6. **Uno** pe cei 4 distanțieri de pe spate (USB-B iese prin peretele drept). **ESP32-S3** culcat pe raft, cu USB-C spre peretele drept. Mini breadboard-ul cu bandă dublu adezivă pe spate, deasupra raftului.
7. **LCD** pe capac cu 4 șuruburi M3, **joystick** prin gaura Ø22, **LED-uri** Ø5 (roșu = alarmă Uno, verde = AI ESP32), **buzzer** în spatele grilei.
8. **Trusa**: deschideți ușa umedă, apăsați camera de picurare în suporturi (clic), tubul în canalele U, prin blocul de aer și pe lângă nicovală. Închideți ușa (4 șuruburi M3).

**Test de lumină:** cu ușa închisă, lanterna telefonului lipită de cutie nu trebuie să schimbe valoarea LDR-ului (`test_drop_sensor`). Dacă se schimbă: bandă neagră peste fanta de sus.

Șuruburi: 8 × M3 × 8 (ușă + capac), 4 × M3 × 8 (prinderi), 4 × M3 × 6 (Uno), 4 × M3 × 10 (LCD). Șuruburile intră direct în plastic (găuri de 2,6 mm).

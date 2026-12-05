import sys; sys.path.insert(0,'/tmp/bb')
from lib import SVG, RED, BLACK, GREEN, ORANGE, YELLOW, BLUE, PURPLE, CYAN, PINK, BROWN
import cairosvg
def save(g,name,w):
    svg=g.svg(); open(name+'.svg','w').write(svg); cairosvg.svg2png(bytestring=svg.encode(),write_to=name+'.png',output_width=w)
def T(g,x,y,t,s=16,**k): g.text(x,y,t,s,**k)

# ---------- 1. conectarea la laptop ----------
g=SVG(1600,900)
T(g,40,50,"1. Cum legați ambele plăci la laptop",30,weight="bold")
T(g,40,82,"Două cabluri USB, două porturi COM. Uno și ESP32 sunt legate și între ele prin 3 fire (Placa 3).",16,fill="#475569")
# laptop
g.rect(560,150,480,300,"#334155","#0f172a",rx=14,sw=2); g.rect(580,170,440,250,"#e2e8f0",rx=6)
T(g,800,230,"LAPTOP",26,weight="bold",anchor="middle")
T(g,800,268,"Arduino IDE 2 • Python • Chrome",15,anchor="middle",fill="#334155")
T(g,800,300,"dashboard/index.html?ip=<IP ESP32>",15,anchor="middle",fill="#1d4ed8",weight="bold")
T(g,800,330,"Plan B: ?ip=localhost:8081",15,anchor="middle",fill="#b45309",weight="bold")
g.add('<path d="M520,450 L1080,450 L1120,490 L480,490 Z" fill="#475569" stroke="#0f172a" stroke-width="2"/>')
g.rect(520,300,40,26,"#9ca3af","#374151",rx=3,top=True); T(g,540,345,"USB 1",13,anchor="middle",weight="bold")
g.rect(1040,300,40,26,"#9ca3af","#374151",rx=3,top=True); T(g,1060,345,"USB 2",13,anchor="middle",weight="bold")
# uno
g.rect(60,560,420,240,"#0e7490","#075985",rx=14,sw=2); T(g,270,670,"ARDUINO UNO",28,fill="#ecfeff",weight="bold",anchor="middle")
T(g,270,705,"cablu USB A–B („de imprimantă”)",15,fill="#cffafe",anchor="middle"); T(g,270,735,"ex. COM3 • Arduino Uno",16,fill="#fef08a",weight="bold",anchor="middle")
g.rect(40,590,50,60,"#a1a1aa","#52525b",rx=5,top=True)
g.wire((65,590),(520,313),BLUE,via=[(65,520),(450,520),(450,313)])
# esp32
g.rect(1120,580,400,200,"#1f2937","#000",rx=12,sw=2); g.rect(1180,620,180,80,"#cbd5e1",rx=4)
T(g,1270,668,"ESP32",24,weight="bold",anchor="middle"); T(g,1320,740,"cablu micro-USB / USB-C DE DATE",14,fill="#e5e7eb",anchor="middle")
T(g,1320,766,"ex. COM5 • ESP32 Dev Module",16,fill="#fef08a",weight="bold",anchor="middle")
g.rect(1500,650,40,40,"#a1a1aa","#52525b",rx=4,top=True)
g.wire((1540,670),(1080,313),PURPLE,via=[(1570,670),(1570,520),(1150,520),(1150,313)])
# fire între ele
g.wire((480,640),(1120,640),GREEN,via=[(800,640)]); T(g,800,628,"D1 → divizor 1k/2k → GPIO16",14,anchor="middle",weight="bold",bg="#dcfce7")
g.wire((480,690),(1120,690),BLUE,via=[(800,690)]); T(g,800,678,"D6 ← GPIO17",14,anchor="middle",weight="bold",bg="#dbeafe")
g.wire((480,740),(1120,740),BLACK,via=[(800,740)]); T(g,800,728,"GND comun",14,anchor="middle",weight="bold",bg="#f1f5f9")
# telefon
g.rect(1260,150,110,200,"#111827","#000",rx=16); g.rect(1270,170,90,150,"#38bdf8",rx=4)
T(g,1315,250,"hotspot",14,anchor="middle",weight="bold",fill="#0c4a6e"); T(g,1315,380,"Wi-Fi 2,4 GHz",14,anchor="middle",weight="bold")
g.add('<path d="M1250,560 q-40,-90 0,-180" fill="none" stroke="#38bdf8" stroke-width="4" stroke-dasharray="10 8"/>')
g.add('<path d="M1060,180 q90,-40 190,0" fill="none" stroke="#38bdf8" stroke-width="4" stroke-dasharray="10 8"/>')
T(g,40,850,"Un program poate ține deschis un port COM o singură dată: închideți Serial Monitor înainte să porniți laptop_ai.py pe același port.",16,weight="bold",fill="#b91c1c")
save(g,'montaj1_laptop',2400)

# ---------- 2. standul ----------
g=SVG(1600,1100)
T(g,40,50,"2. Standul: unde stă fiecare piesă pe trusa de perfuzie (250 ml)",30,weight="bold")
T(g,40,82,"Apă colorată, NU medicament și NU pe om. Plăcile stau lateral și mai sus decât tava, niciodată sub pungă.",16,fill="#475569")
# stâlp
g.rect(300,110,16,880,"#9ca3af","#6b7280",rx=4); g.rect(200,980,220,22,"#6b7280",rx=6)
g.line(308,130,420,130,"#6b7280",8)
# punga
g.add('<path d="M380,140 L460,140 L470,330 Q420,360 370,330 Z" fill="#e0f2fe" stroke="#0284c7" stroke-width="3"/>')
g.add('<path d="M376,250 L464,250 L470,330 Q420,360 370,330 Z" fill="#bfdbfe" opacity="0.9"/>')
T(g,480,200,"Pungă 250 ml",16,weight="bold"); T(g,480,222,"la 60–80 cm deasupra brațului",14,fill="#475569")
# tub + camera
g.line(420,345,420,380,"#94a3b8",6)
g.rect(400,380,40,110,"#f0f9ff","#64748b",rx=8,sw=2); g.circle(420,420,5,"#0ea5e9"); g.rect(402,455,36,33,"#bae6fd",rx=6)
# senzor picaturi
g.rect(372,398,24,40,"#111827",rx=4); g.rect(444,398,24,40,"#111827",rx=4)
g.circle(384,418,6,"#fef9c3"); g.circle(456,418,6,"#f59e0b")
T(g,480,410,"① Senzor picături: LED + LDR față în față",16,weight="bold",bg="#dcfce7"); T(g,480,434,"pe camera de picurare, la înălțimea căderii picăturii",14,fill="#475569")
# tub mai jos
path="M420,490 L420,560 Q420,600 460,610 L700,640 Q760,650 760,700 L760,760"
g.add(f'<path d="{path}" fill="none" stroke="#94a3b8" stroke-width="7"/>')
g.add(f'<path d="{path}" fill="none" stroke="#e0f2fe" stroke-width="3"/>')
# roller clamp
g.rect(405,520,30,26,"#e5e7eb","#475569",rx=4); T(g,330,538,"clema cu rotiță",13,anchor="end",weight="bold"); T(g,330,556,"(deschisă complet)",13,anchor="end",fill="#475569")
# servo clamp
g.rect(500,585,90,60,"#2563eb","#1e3a8a",rx=6); T(g,545,620,"SG90",14,fill="#fff",anchor="middle",weight="bold")
T(g,500,690,"② Clema DripGuard (servo)",16,weight="bold",bg="#dbeafe"); T(g,500,712,"strânge tubul pe o „nicovală”",14,fill="#475569")
# air sensor
g.rect(640,612,40,40,"#111827",rx=6); T(g,640,590,"③ Senzor aer",16,weight="bold",bg="#cffafe")
# arm
g.add('<path d="M560,780 Q760,740 1000,770 L1000,850 Q760,830 560,860 Z" fill="#fcd9b6" stroke="#b45309" stroke-width="2"/>')
T(g,780,815,"braț fals (burete / mănușă cu apă)",15,anchor="middle",weight="bold",fill="#7c2d12")
g.rect(745,758,30,18,"#f1f5f9","#64748b",rx=3); T(g,760,745,"branulă",13,anchor="middle")
g.rect(830,770,26,14,"#111827",rx=3); T(g,870,735,"④ Senzor temp. (bandă)",15,weight="bold",bg="#fef3c7")
# tray + leak
g.rect(520,880,520,30,"#cbd5e1","#64748b",rx=6); g.rect(700,868,120,14,"#b91c1c",rx=3)
T(g,780,945,"⑤ Senzor de apă pe tavă, sub braț (aici se strânge o scurgere)",15,anchor="middle",weight="bold",bg="#fee2e2")
# electronics box
g.rect(1120,520,380,300,"#f8fafc","#334155",rx=12,sw=2); T(g,1310,550,"Cutia cu plăcile",18,weight="bold",anchor="middle")
for i,(t,c) in enumerate([("Placa 1 • Uno","#0e7490"),("Placa 2 • LCD","#166534"),("Placa 3 • ESP32","#1f2937")]):
    g.rect(1145,570+i*75,330,60,c,rx=8); T(g,1310,607+i*75,t,16,fill="#fff",weight="bold",anchor="middle")
T(g,1310,850,"la 30+ cm de tavă, mai sus de ea",14,anchor="middle",fill="#475569")
# cables
for (x,y),col in [((468,418),GREEN),((590,615),ORANGE),((680,632),CYAN),((856,777),YELLOW),((820,875),RED)]:
    g.add(f'<path d="M{x},{y} C{x+200},{y-120} 1000,480 1130,{560+ (y%90)}" fill="none" stroke="{col}" stroke-width="3" stroke-dasharray="2 0" opacity="0.8"/>')
T(g,1120,470,"Firele: prelungite, strânse cu bandă/coliere pe stâlp,",14,fill="#334155"); T(g,1120,490,"cu o buclă în jos înainte de cutie (picurătura nu urcă).",14,fill="#334155")
T(g,40,1060,"Ordinea pe tub, de sus în jos: pungă → camera de picurare (①) → clema cu rotiță (deschisă) → clema DripGuard (②) → senzor aer (③) → braț (④) → tava (⑤).",15,weight="bold")
save(g,'montaj2_stand',2400)

# ---------- 3. detalii ----------
g=SVG(1800,820)
T(g,40,50,"3. Detalii de montaj: senzor de picături, senzor de aer, clema cu servo",30,weight="bold")
# panel A drip chamber (top view + side)
g.rect(30,90,560,700,"#f8fafc","#cbd5e1",rx=12); T(g,50,125,"A. Camera de picurare (văzută de sus)",19,weight="bold")
g.circle(310,330,110,"#111827"); g.circle(310,330,70,"#f0f9ff","#64748b",3); g.circle(310,330,10,"#0ea5e9")
g.rect(160,310,60,40,"#fef9c3","#a16207",rx=6); T(g,190,200,"LED alb",15,anchor="middle",weight="bold")
g.rect(400,310,60,40,"#f59e0b","#92400e",rx=6); T(g,430,200,"LDR",15,anchor="middle",weight="bold")
g.add('<path d="M220,330 L400,330" stroke="#fde047" stroke-width="5" stroke-dasharray="10 6"/>')
T(g,310,470,"manșon negru: tub de carton / bandă izolier",14,anchor="middle",weight="bold")
lines=["• LED și LDR pe aceeași axă, prin centrul camerei.","• La 1–2 cm sub vârful de picurare, DEASUPRA lichidului.","• Totul învelit în negru: lumina din sală nu are voie să intre.","• Prindere: elastic, bandă dublu-adezivă sau clips printat.","• test_drop_sensor: fiecare picătură = un salt clar."]
for i,l in enumerate(lines): T(g,50,520+i*30,l,15)
# panel B air
g.rect(620,90,560,700,"#f8fafc","#cbd5e1",rx=12); T(g,640,125,"B. Senzorul de aer pe tub",19,weight="bold")
g.rect(660,300,480,26,"#e0f2fe","#64748b",rx=12,sw=2); g.circle(820,313,9,"#ffffff","#94a3b8",2); T(g,820,370,"bulă de aer",14,anchor="middle",weight="bold")
g.rect(880,250,90,126,"#111827",rx=10,op=0.92); g.rect(905,262,40,30,"#fef9c3",rx=4); g.rect(905,334,40,30,"#f59e0b",rx=4)
T(g,990,280,"LED (sus)",14,weight="bold"); T(g,990,356,"LDR (jos)",14,weight="bold")
lines=["• LED deasupra tubului, LDR dedesubt, în același „sandviș” negru.","• Lichidul și aerul refractă diferit lumina → semnalul sare.","• Sub clema DripGuard, înainte de braț.","• Tubul nu are voie să se miște în senzor: lipiți-l cu bandă.","• test_air: notați valoarea cu lichid și cu aer (seringă goală)."]
for i,l in enumerate(lines): T(g,640,520+i*30,l,15)
# panel C clamp
g.rect(1210,90,560,700,"#f8fafc","#cbd5e1",rx=12); T(g,1230,125,"C. Clema cu servo (văzută din față)",19,weight="bold")
g.rect(1290,180,90,170,"#78350f",rx=6); T(g,1335,370,"„nicovală” fixă",14,anchor="middle",weight="bold"); T(g,1335,390,"(lemn / carton tare / print)",13,anchor="middle",fill="#475569")
g.circle(1395,265,14,"#e0f2fe","#64748b",3); T(g,1395,230,"tub",14,anchor="middle",weight="bold")
g.rect(1500,210,120,110,"#2563eb","#1e3a8a",rx=8); T(g,1560,300,"SG90",16,fill="#fff",anchor="middle",weight="bold")
g.circle(1530,265,12,"#f8fafc","#334155",2)
g.add('<path d="M1530,265 L1418,265" stroke="#f8fafc" stroke-width="16" stroke-linecap="round"/><path d="M1530,265 L1418,265" stroke="#334155" stroke-width="2" fill="none"/>')
T(g,1470,420,"brațul servo-ului apasă tubul pe nicovală",14,anchor="middle",weight="bold")
lines=["• Tubul la 1–1,5 cm de axul servo-ului (forța e mai mare aproape).","• ANGLE_CLOSED: tubul complet strivit, servo-ul nu „bâzâie”.","• ANGLE_OPEN: tubul revine rotund. Le notați din test_servo.","• Servo și nicovală pe aceeași placă (placaj/carton dublu),","   lipite cu pistol de lipit; tubul ținut în 2 cleme U.","• Condensator 470–1000 µF lângă servo (Placa 1)."]
for i,l in enumerate(lines): T(g,1230,500+i*30,l,15)
save(g,'montaj3_detalii',2700)
print('ok')

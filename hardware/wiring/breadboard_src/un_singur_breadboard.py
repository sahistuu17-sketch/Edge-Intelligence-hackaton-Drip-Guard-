import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
W,Hh=2360,1560
g=SVG(W,Hh)
g.text(40,48,"Tot pe UN singur breadboard — DripGuard demo (doar ce aveți deja pe Placa 1 și Placa 3)",30,weight="bold")
g.text(40,80,"Pe breadboard: senzorul de picături (LED + LDR), buzzer-ul, divizorul pentru ESP32 și LED-ul AI. Lângă el, cu fire: Uno, ESP32-S3, joystick, ULN2003 + motor, releu. Fără LCD: debitul se vede pe dashboard.",16,fill="#475569")
B=Breadboard(g,100,330,cols=63,p=26,label_rails=("5 V (ambele șine +)","GND (comun Uno + ESP32)")); H=B.hole
# punți între șinele de sus și de jos
g.wire(H(1,'T+'),H(1,'B+'),RED,via=[(70,H(1,'T+')[1]),(70,H(1,'B+')[1])])
g.wire(H(2,'T-'),H(2,'B-'),BLACK,via=[(82,H(2,'T-')[1]),(82,H(2,'B-')[1])])
# ---------- senzor picături: LED + 220 Ω sus, LDR + 10 kΩ jos (semnal col. 36)
g.wire(H(33,'T+'),H(33,'a'),RED)
resistor(g,H(33,'c'),H(36,'c'),R220,"220 Ω",(H(33,'c')[0]-4,H(33,'c')[1]-14))
led(g,H(36,'d'),H(37,'d'),"#f8fafc","LED alb")
g.wire(H(37,'a'),H(37,'T-'),BLACK)
g.wire(H(34,'j'),H(34,'B+'),RED)
ldr(g,H(34,'h'),H(36,'h'),"LDR")
resistor(g,H(36,'g'),H(39,'g'),R10K,"10 kΩ",(H(39,'g')[0]+6,H(39,'g')[1]+5))
g.wire(H(39,'j'),H(39,'B-'),BLACK)
g.text(H(36,'j')[0],H(36,'B-')[1]+44,"picături → A0",15,weight="bold",anchor="middle",bg="#dcfce7")
# ---------- buzzer (+ col. 43, − col. 46)
buzzer(g,H(43,'g'),H(46,'g'),None)
g.wire(H(46,'j'),H(46,'B-'),BLACK)
g.text(H(44,'j')[0]+12,H(44,'B-')[1]+44,"buzzer → D8",15,weight="bold",anchor="middle",bg="#fee2e2")
# ---------- divizor Uno D1 → ESP32 GPIO18: 1 kΩ col. 49→53, 2 kΩ col. 53→57 → GND
resistor(g,H(49,'h'),H(53,'h'),R1K,"1 kΩ",(H(50,'h')[0],H(50,'h')[1]+34))
resistor(g,H(53,'g'),H(57,'g'),R2K,"2 kΩ",(H(55,'g')[0],H(55,'g')[1]-14))
g.wire(H(57,'j'),H(57,'B-'),BLACK)
g.text(H(53,'j')[0],H(53,'B-')[1]+44,"divizor 5 V → 3,3 V",15,weight="bold",anchor="middle",bg="#dcfce7")
# ---------- LED AI (GPIO2): 220 Ω col. 59→61, LED 61–62
resistor(g,H(59,'h'),H(61,'h'),R220,None)
led(g,H(61,'g'),H(62,'g'),"#fecaca","LED AI")
g.wire(H(62,'j'),H(62,'B-'),BLACK)
# ---------- Uno (sub breadboard)
U=uno(g,250,900,w=720)
# ---------- ESP32-S3 (lângă, rândul J1 spre breadboard)
J1=["3V3","3V3","RST","4","5","6","7","15","16","17","18","8","3","46","9","10","11","12","13","14","5Vin","GND"]
J3=["GND","TX","RX","1","2","42","41","40","39","38","37","36","35","0","45","48","47","21","20","19","GND ","GND  "]
sp=34; bx=1090; by=990; bw=sp*22+130; bh=220
g.rect(bx,by,bw,bh,"#1f2937","#000",rx=10,sw=2)
g.rect(bx-36,by+50,60,bh-100,"#374151","#111827",rx=3); g.text(bx-6,by+bh/2+5,"antenă",12,fill="#e5e7eb",weight="bold",anchor="middle",rot=-90)
g.rect(bx+20,by+56,300,bh-112,"#d1d5db","#9ca3af",rx=4); g.text(bx+170,by+bh/2+2,"ESP32-S3-N16R8",20,fill="#374151",weight="bold",anchor="middle")
g.rect(bx+bw-56,by+30,76,56,"#d4d4d8","#52525b",rx=8); g.text(bx+bw+28,by+62,"COM = upload",13,weight="bold",fill="#b91c1c")
g.rect(bx+bw-56,by+bh-86,76,56,"#d4d4d8","#52525b",rx=8)
x0=bx+110; P={}
for i,p in enumerate(J1):
    x=x0+i*sp; y=by+14; g.rect(x-7,y-7,14,14,"#d4af37",rx=2,top=True); g.text(x,y+26,p,11,fill="#fff",weight="bold",anchor="middle"); P.setdefault("J1_"+p,(x,y-8))
for i,p in enumerate(J3):
    x=x0+i*sp; y=by+bh-14; g.rect(x-7,y-7,14,14,"#d4af37",rx=2,top=True); g.text(x,y-16,p,11,fill="#fff",weight="bold",anchor="middle"); P.setdefault("J3_"+p,(x,y+8))
for k in ("J1_17","J1_18","J1_GND"):
    x,y=P[k]; g.circle(x,y+8,13,"none","#f43f5e",3,top=True)
x,y=P["J3_2"]; g.circle(x,y-8,13,"none","#f43f5e",3,top=True)
g.text(bx+bw/2+60,by+bh+28,"ESP32-S3 e prea lat pentru breadboard: stă lângă, legat cu fire mamă–tată. 3V3 și 5Vin NU se leagă (merge din USB-ul lui).",13,weight="bold",anchor="middle",bg="#fff7ed")
# ---------- module în dreapta
J=module(g,1890,350,200,110,"Joystick",["GND","+5V","VRx","VRy","SW"],color="#1f2937",pin_side="right")
g.text(2085,J["VRx"][1]+4,"",11)
ULN=module(g,1890,505,200,150,"ULN2003 + motor 28BYJ-48",["IN1","IN2","IN3","IN4"],color="#065f46",pin_side="right",sub=None)
g.text(1990,600,"2048 pași = 360°",13,fill="#d1fae5",anchor="middle"); g.text(1990,620,"clema: ~1800 pași",13,fill="#d1fae5",anchor="middle")
RL=module(g,1890,690,200,80,"Releu (lampa de apel)",["IN","VCC","GND"],color="#0f766e",pin_side="right")
def pad_left(y,lab):
    g.rect(1882,y-5,12,10,"#d4af37",rx=2,top=True); g.text(1900,y+5,lab,13,fill="#ffffff",weight="bold"); return (1882,y)
# alimentări module → șinele de sus (dreapta)
g.wire(J["GND"],H(61,'T-'),BLACK,via=[(2110,J["GND"][1]),(2110,300),(H(61,'T-')[0],300)])
g.wire(J["+5V"],H(62,'T+'),RED,via=[(2120,J["+5V"][1]),(2120,290),(H(62,'T+')[0],290)])
up=pad_left(530,"+"); um=pad_left(630,"−")
g.wire(up,H(63,'T+'),RED,via=[(1850,530),(1850,H(63,'T+')[1])])
g.wire(um,H(63,'T-'),BLACK,via=[(1862,630),(1862,H(63,'T-')[1])])
g.wire(RL["VCC"],H(63,'B+'),RED,via=[(2110,RL["VCC"][1]),(2110,775),(1830,775),(1830,H(63,'B+')[1])])
g.wire(RL["GND"],H(63,'B-'),BLACK,via=[(2100,RL["GND"][1]),(2100,782),(1820,782),(1820,H(63,'B-')[1])])
# ---------- fire Uno: pinii D (sus) prin benzile de sub breadboard
lanes=iter(range(800,900,8))
ly=next(lanes); g.wire(U["D8"],H(43,'j'),ORANGE,via=[(U["D8"][0],ly),(H(43,'j')[0],ly)])
ly=next(lanes); g.wire(U["D1"],H(49,'j'),GREEN,via=[(U["D1"][0],ly),(H(49,'j')[0],ly)])
ly=next(lanes); g.wire(U["D13"],J["SW"],PINK,via=[(U["D13"][0],ly),(2140,ly),(2140,J["SW"][1])])
ly=next(lanes); g.wire(U["D10"],RL["IN"],BLUE,via=[(U["D10"][0],ly),(2150,ly),(2150,RL["IN"][1])])
ly=next(lanes); g.wire(U["D9"],ULN["IN1"],ORANGE,via=[(U["D9"][0],ly),(2160,ly),(2160,ULN["IN1"][1])])
# ESP32 → Uno / breadboard
g.wire(P["J1_18"],H(53,'j'),GREEN,via=[(P["J1_18"][0],905),(H(53,'j')[0],905)])
g.wire(P["J1_17"],U["D6"],BLUE,via=[(P["J1_17"][0],915),(1040,915),(1040,890),(U["D6"][0]+0,890)]) if False else g.wire(P["J1_17"],U["D6"],BLUE,via=[(P["J1_17"][0],960),(1000,960),(1000,893),(U["D6"][0],893)])
g.wire(P["J1_GND"],H(58,'B-'),BLACK,via=[(P["J1_GND"][0],930),(1790,930),(1790,H(58,'B-')[1]+30),(H(58,'B-')[0],H(58,'B-')[1]+30)])
g.wire(P["J3_2"],H(59,'j'),PINK,via=[(P["J3_2"][0],1330),(2128,1330),(2128,792),(H(59,'j')[0],792)])
# ---------- pinii de jos ai Uno: A0, A2–A5, 5V, GND
g.wire(U["A2"],J["VRy"],PURPLE,via=[(U["A2"][0],1250),(2200,1250),(2200,J["VRy"][1])])
g.wire(U["A3"],ULN["IN2"],YELLOW,via=[(U["A3"][0],1262),(2215,1262),(2215,ULN["IN2"][1])])
g.wire(U["A4"],ULN["IN3"],PINK,via=[(U["A4"][0],1274),(2230,1274),(2230,ULN["IN3"][1])])
g.wire(U["A5"],ULN["IN4"],BLUE,via=[(U["A5"][0],1286),(2245,1286),(2245,ULN["IN4"][1])])
g.wire(U["A0"],H(36,'j'),GREEN,via=[(U["A0"][0],1300),(1046,1300),(1046,H(36,'j')[1]+0)]) if False else g.wire(U["A0"],H(36,'j'),GREEN,via=[(U["A0"][0],1300),(1040,1300),(1040,H(36,'j')[1])])
g.wire(U["5V"],H(3,'B+'),RED,via=[(U["5V"][0],1316),(40,1316),(40,H(3,'B+')[1]),])
g.wire(U["GND"],H(4,'B-'),BLACK,via=[(U["GND"][0],1308),(52,1308),(52,H(4,'B-')[1])])
# ---------- tabel
tx=60; ty=1395
rows=[("Uno","Merge la","ESP32-S3","Merge la"),
("A0","LDR picături (col. 36)","GPIO18","divizor, col. 53 (de la D1)"),
("A2 / D13","joystick VRy / SW","GPIO17","Uno D6 (comenzi, 9600)"),
("D9, A3, A4, A5","ULN2003 IN1, IN2, IN3, IN4","GND","șina − (GND comun)"),
("D8 / D10","buzzer + / releu IN","GPIO2","220 Ω → LED AI"),
("D2–D5, D7, D11, D12, A1","libere (nu se leagă nimic)","3V3, 5Vin","NU se leagă")]
g.rect(tx-20,ty-30,1500,len(rows)*26+20,"#f8fafc","#cbd5e1",rx=10,sw=1.5,top=True)
for i,r in enumerate(rows):
    w="bold" if i==0 else "normal"
    g.text(tx,ty+i*26,r[0],15,weight="bold"); g.text(tx+230,ty+i*26,r[1],15,weight=w)
    g.text(tx+760,ty+i*26,r[2],15,weight="bold"); g.text(tx+920,ty+i*26,r[3],15,weight=w)
g.text(1600,ty,"Fără LCD, fără potențiometru. Toate GND-urile sunt comune.",15,weight="bold",fill="#b91c1c")
g.text(1600,ty+26,"Cod: firmware/uno/dripguard_uno_kit (USE_STEPPER 1, USE_AIR 0)",15,fill="#334155")
g.text(1600,ty+52,"      firmware/esp32/dripguard_bridge",15,fill="#334155")
g.text(1600,ty+78,"Culori: roșu = 5 V, negru = GND, restul = semnal.",15,fill="#334155")
svg=g.svg(); open('o.svg','w').write(svg)
open('o.html','w').write('<html><body style="margin:0">'+svg+'</body></html>')
print("ok")

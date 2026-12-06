import html
W,H=1920,1080
o=[]
def T(x,y,t,s=18,f="#0f172a",w="normal",a="start",fam="DejaVu Sans"):
    o.append(f'<text x="{x}" y="{y}" font-family="{fam}" font-size="{s}" fill="{f}" font-weight="{w}" text-anchor="{a}">{html.escape(t)}</text>')
def R(x,y,w,h,fill,stroke="#334155",rx=10,sw=2):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
def L(x1,y1,x2,y2,c,w=4):
    o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/>')
def dot(x,y,c="#0f172a",r=5): o.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
def pad(x,y,lab,side,c="#e2e8f0"):
    R(x-7,y-7,14,14,"#fbbf24","#92400e",3,1.5)
    if side=="L": T(x+14,y+6,lab,17,"#f8fafc","bold")
    else: T(x-14,y+6,lab,17,"#f8fafc","bold","end")
def resH(x,y,lab,c):   # rezistor orizontal centrat pe x
    o.append(f'<rect x="{x-22}" y="{y-9}" width="44" height="18" rx="4" fill="#fde68a" stroke="#92400e" stroke-width="2"/>'); T(x,y-14,lab,15,"#92400e","bold","middle")
def gnd(x,y):
    L(x-12,y,x+12,y,"#0f172a",3);L(x-8,y+5,x+8,y+5,"#0f172a",3);L(x-4,y+10,x+4,y+10,"#0f172a",3)

o.append(f'<rect width="{W}" height="{H}" fill="#f8fafc"/>')
T(60,62,"DripGuard: schema demo-ului (exact ce e pe banc)",38,"#0f172a","bold")
T(60,96,"Arduino Uno = DETECT + ACT (picături, clemă cu motor, alarme)  ·  ESP32-S3 = PREDICT + Wi-Fi (AI, dashboard, telefon)",19,"#475569")

UX,UW,UY,UH=820,280,118,832
R(UX,UY,UW,UH,"#0e7490","#164e63",16,3)
T(UX+UW/2,UY+38,"ARDUINO UNO R3",26,"#ecfeff","bold","middle")
T(UX+UW/2,UY+64,"dripguard_uno_kit · USE_STEPPER 1",14,"#a5f3fc","normal","middle")

def mod(x,y,w,h,title,sub,fill):
    R(x,y,w,h,fill); T(x+16,y+30,title,21,"#0f172a","bold")
    for i,s in enumerate(sub): T(x+16,y+56+i*22,s,15,"#334155")

# ---------- stânga ----------
LX,LW=90,440; LE=LX+LW
left=[("A0",220,"#16a34a"),("A2",470,"#7c3aed"),("D13",522,"#db2777"),("D8",630,"#ea580c"),("D10",740,"#2563eb"),("5V",860,"#dc2626"),("GND",912,"#0f172a")]
mod(LX,170,LW,100,"Senzor picături",["pe camera de picurare, în întuneric","5V─LDR─A0─10 kΩ─GND · LED alb 5V─220 Ω─GND"],"#dcfce7")
mod(LX,290,LW,100,"A1 liber",["senzorul de aer a fost scos din proiect"],"#f1f5f9")
mod(LX,410,LW,140,"Joystick",["sus/jos = țintă ±5 ml/h","apăsat = confirm alarma","+5V → 5V, GND → GND, VRx liber"],"#ede9fe")
mod(LX,580,LW,90,"Buzzer activ",["+ → D8, − → GND"],"#ffedd5")
mod(LX,690,LW,90,"Releu (lampa de apel)",["IN → D10, VCC → 5V, GND → GND"],"#dbeafe")
mod(LX,810,LW,130,"Alimentare",["USB laptop sau powerbank (5 V)","șina 5V: senzori, joystick, LCD, ULN2003 +, releu","GND comun pentru TOT (și ESP32)"],"#fee2e2")
labs={"A0":"semnal","A2":"VRy","D13":"SW","D8":"+","D10":"IN","5V":"5V","GND":"GND"}
for p,y,c in left:
    L(LE,y,UX,y,c,5); dot(LE,y,c); pad(UX,y,p,"L"); T(LE-10,y+6,labs[p],15,c,"bold","end")

# ---------- dreapta ----------
RX,RW=1370,470
mod(RX,170,RW,340,"LCD 1602 (fără I2C)",[],"#fef9c3")
lcd=[("D12","RS"),("D11","E"),("D5","D4"),("D4","D5"),("D3","D6"),("D2","D7")]
for i,(p,q) in enumerate(lcd):
    y=220+i*52; c="#ca8a04"
    L(UX+UW,y,RX,y,c,5); dot(RX,y,c); pad(UX+UW,y,p,"R"); T(RX+12,y+6,q,16,"#713f12","bold")
o.append(f'<rect x="{RX+90}" y="215" width="250" height="90" rx="6" fill="#1e3a8a" stroke="#0f172a" stroke-width="3"/>')
T(RX+105,252,"100/100 ml/h 50",17,"#bfdbfe","normal","start","DejaVu Sans Mono"); T(RX+105,284,"Dat  12/ 12 ml",17,"#bfdbfe","normal","start","DejaVu Sans Mono")
for i,s in enumerate(["VSS, RW, K → GND · VDD → 5V","A → 5V prin 220 Ω","V0 → cursor potențiometru 10 kΩ (contrast)"]): T(RX+90,350+i*24,s,15,"#334155")

mod(RX,530,RW,210,"Clema: ULN2003 + motor 28BYJ-48",[],"#fee2e2")
uln=[("D9","IN1","#dc2626"),("A3","IN2","#f97316"),("A4","IN3","#db2777"),("A5","IN4","#2563eb")]
for i,(p,q,c) in enumerate(uln):
    y=580+i*46
    L(UX+UW,y,RX,y,c,5); dot(RX,y,c); pad(UX+UW,y,p,"R"); T(RX+12,y+6,q,16,"#7f1d1d","bold")
for i,s in enumerate(["+ → 5V, − → GND","2048 pași/tură, cama închide","tubul la ~1800 pași","fără curent: rămâne pe loc"]): T(RX+80,604+i*22,s,15,"#334155")
o.append(f'<circle cx="{RX+400}" cy="650" r="44" fill="#cbd5e1" stroke="#334155" stroke-width="3"/><circle cx="{RX+400}" cy="650" r="12" fill="#facc15" stroke="#334155" stroke-width="2"/>')
T(RX+400,716,"28BYJ-48",14,"#334155","bold","middle")

mod(RX,756,RW,184,"ESP32-S3-N16R8 (3,3 V!)",[],"#e0e7ff")
yD1,yD6,yG=812,864,912
pad(UX+UW,yD1,"D1 TX","R"); pad(UX+UW,yD6,"D6","R"); pad(UX+UW,yG,"GND","R")
c1="#16a34a"; L(UX+UW,yD1,1185,yD1,c1,5); resH(1207,yD1,"1 kΩ",c1); L(1229,yD1,RX,yD1,c1,5); dot(1290,yD1,c1,7)
L(1290,yD1,1290,yD1+12,c1,4)
o.append(f'<rect x="1300" y="{yD1+6}" width="40" height="16" rx="4" fill="#fde68a" stroke="#92400e" stroke-width="2"/>')
T(1320,yD1+38,"2 kΩ → GND",14,"#92400e","bold","middle")
L(1290,yD1+12,1300,yD1+14,c1,3)
dot(RX,yD1,c1); T(RX+12,yD1+6,"GPIO18 (RX)",16,"#1e3a8a","bold")
c2="#2563eb"; L(UX+UW,yD6,RX,yD6,c2,5); dot(RX,yD6,c2); T(RX+12,yD6+6,"GPIO17 (TX)",16,"#1e3a8a","bold")
L(UX+UW,yG,RX,yG,"#0f172a",5); dot(RX,yG,"#0f172a"); T(RX+12,yG+6,"GND (obligatoriu comun)",16,"#1e3a8a","bold")
T(RX+250,812-0,"",1)
for i,s in enumerate(["GPIO2 → 220 Ω → LED (AI)","USB de SUS = upload","5V Uno NU se leagă aici"]): T(RX+225,842+i*24,s,14,"#334155")

# subsol
R(60,968,1800,92,"#ffffff","#cbd5e1",10,2)
T(80,1000,"Date Uno → ESP32 / laptop: 115200 baud, 10 valori de 10 ori/s: doză, rest, ml/h, țintă, clemă %, alarmă, (0), dat, plan, s fără picătură",16,"#334155")
T(80,1026,"Comenzi ESP32 / laptop → Uno: 9600 baud pe D6 (sau USB): T120 = țintă, D50,30 = 50 ml în 30 min, A = confirmare",16,"#334155")
T(80,1052,"Fără senzor de nivel: volumul = picături numărate ÷ 20 pic/ml. Rola manuală a trusei rămâne pe tub = rezervă fără curent.",16,"#334155")
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'+"".join(o)+'</svg>'
open('../schema_demo_final.svg','w').write(svg)
open('schema_demo_final.html','w').write('<html><body style="margin:0">'+svg+'</body></html>')

import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import cairosvg
g=SVG(2100,1360)
g.text(40,48,"Placa 1 — Uno pe breadboard: senzori, clemă, buzzer, releu, joystick (fără senzor de scurgere)",30,weight="bold")
g.text(80,1240,"Culori: roșu = 5 V, negru = GND, restul = semnal.",16,fill="#475569")
g.text(80,1264,"Pinii sunt exact cei din firmware/uno/dripguard_uno_kit.",16,fill="#475569")
U=uno_flipped(g,560,120)
B=Breadboard(g,90,560,cols=60,p=24)
H=B.hole
# alimentare: Uno 5V/GND -> șinele de sus; punți către șinele de jos
g.wire(U["5V"],H(58,'T+'),RED,via=[(U["5V"][0],100),(1620,100),(1620,H(58,'T+')[1]-40)])
g.wire(U["GND"],H(59,'T-'),BLACK,via=[(U["GND"][0],92),(1640,92),(1640,H(59,'T-')[1]-30)])
g.wire(H(1,'T+'),H(1,'B+'),RED,via=[(60,H(1,'T+')[1]),(60,H(1,'B+')[1])])
g.wire(H(2,'T-'),H(2,'B-'),BLACK,via=[(70,H(2,'T-')[1]),(70,H(2,'B-')[1])])
g.text(52,H(1,'e')[1]+40,"punți",13,fill="#475569",weight="bold",rot=-90)
# senzor picături: cols 4..10
def ldr_block(c,pin,name,ucolor):
    g.wire(H(c,'T+'),H(c,'a'),RED)
    ldr(g,H(c,'c'),H(c+2,'c'),"LDR")
    lane={"A0":470,"A1":480}[pin]; side={"A0":500,"A1":515}[pin]; up={"A0":84,"A1":76}[pin]
    g.wire(U[pin],H(c+2,'a'),ucolor,via=[(U[pin][0],up),(side,up),(side,lane),(H(c+2,'a')[0],lane)])
    resistor(g,H(c+2,'e'),H(c+5,'e'),R10K,"10 kΩ",(H(c+6,'d')[0]-4,H(c,'d')[1]+5))
    g.wire(H(c+5,'a'),H(c+5,'T-'),BLACK)
    # LED pe jumătatea de jos
    g.wire(H(c,'B+'),H(c,'j'),RED)
    resistor(g,H(c,'g'),H(c+3,'g'),R220,"220 Ω",(H(c,'g')[0]-6,H(c,'g')[1]+44))
    led(g,H(c+3,'h'),H(c+4,'h'),"#f8fafc","LED alb")
    g.wire(H(c+4,'j'),H(c+4,'B-'),BLACK)
    x=H(c+2,'a')[0]
    g.text(x,H(c,'B-')[1]+52,name,17,weight="bold",anchor="middle",bg="#dcfce7")
ldr_block(5,"A0","Senzor picături → A0",GREEN)
ldr_block(14,"A1","Senzor aer → A1",CYAN)
# buzzer: cols 24..27, jumătatea de jos
buzzer(g,H(24,'g'),H(27,'g'),None)
g.wire(U["D8"],H(24,'f'),ORANGE,via=[(U["D8"][0],490),(H(24,'f')[0]+0,490)])
g.wire(H(27,'j'),H(27,'B-'),BLACK)
g.text(H(25,'j')[0]+10,H(25,'B-')[1]+52,"Buzzer → D8 (+ în col. 24)",17,weight="bold",anchor="middle",bg="#fee2e2")
# condensator servo pe șinele de sus: col 40
ecap(g,H(43,'T+'),H(44,'T-'),None)
g.text(H(43,'c')[0]+12,H(43,'c')[1],"condensator servo 470–1000 µF (− la GND)",13,weight="bold",anchor="middle",bg="#ffffff")
# module în afara plăcii
J=module(g,1800,560,200,120,"Joystick",["GND","+5V","VRx","VRy","SW"],color="#1f2937",pin_side="left")
g.wire(J["GND"],H(60,'T-'),BLACK,via=[(1770,J["GND"][1]),(1770,H(60,'T-')[1])])
g.wire(J["+5V"],H(60,'T+'),RED,via=[(1760,J["+5V"][1]),(1760,H(60,'T+')[1])])
g.wire(U["A2"],J["VRy"],PURPLE,via=[(U["A2"][0],104),(2070,104),(2070,470),(1690,470),(1690,J["VRy"][1])])
g.wire(U["D13"],J["SW"],PINK,via=[(U["D13"][0],500),(1680,500),(1680,J["SW"][1])])
g.text(1990,J["VRx"][1]+4,"(VRx nefolosit)",11,fill="#cbd5e1",anchor="end")
S=module(g,1800,760,200,110,"Servo SG90 (clema)",["maro","roșu","portoc."],color="#2563eb",pin_side="left")
g.wire(S["maro"],H(60,'B-'),BROWN,via=[(1750,S["maro"][1]),(1750,H(60,'B-')[1])])
g.wire(S["roșu"],H(60,'B+'),RED,via=[(1740,S["roșu"][1]),(1740,H(60,'B+')[1])])
g.wire(U["D9"],S["portoc."],ORANGE,via=[(U["D9"][0],510),(1670,510),(1670,S["portoc."][1])])
RL=module(g,1800,940,200,110,"Modul releu",["IN","VCC","GND"],color="#0f766e",pin_side="left",sub="COM / NO → lampa")
g.wire(RL["VCC"],H(59,'B+'),RED,via=[(1730,RL["VCC"][1]),(1730,H(59,'B+')[1])])
g.wire(RL["GND"],H(58,'B-'),BLACK,via=[(1720,RL["GND"][1]),(1720,H(58,'B-')[1])])
g.wire(U["D10"],RL["IN"],BLUE,via=[(U["D10"][0],520),(1660,520),(1660,RL["IN"][1])])
# note
nx=1150; ny=1170
notes=["Cum citiți desenul:",
"• Pe breadboard, cele 5 găuri dintr-o coloană (a–e sau f–j) sunt legate între ele.",
"• Șinele + și − de sus și de jos merg pe toată lungimea; punțile din stânga le leagă.",
"• LDR și LED: aici sunt pe breadboard ca să le testați. Pe stand le prelungiți",
"  cu fire până la camera de picurare (picături) și la tub (aer), față în față.",
"• Servo-ul și releul se leagă cu fire tată-mamă. A3 rămâne liber (fără senzor de scurgere).",
"• Firele de la D1 și D6 (spre ESP32) sunt pe Placa 3. LCD-ul e pe Placa 2."]
g.rect(nx-20,ny-30,900,len(notes)*28+30,"#f8fafc","#cbd5e1",rx=10,sw=1.5,top=True)
for i,t in enumerate(notes): g.text(nx,ny+i*28,t,15,weight="bold" if i==0 else "normal")
svg=g.svg(); open('placa1v2.svg','w').write(svg)
cairosvg.svg2png(bytestring=svg.encode(),write_to='placa1v2.png',output_width=3150)

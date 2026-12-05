import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import cairosvg
g=SVG(1900,1320)
g.text(40,48,"Placa 2 — Ecranul LCD 1602 (fără I2C) pe al doilea breadboard",30,weight="bold")
g.text(40,80,"Același Uno ca pe Placa 1. Pinii sunt cei din sketch: RS=D12, E=D11, D4=D5, D5=D4, D6=D3, D7=D2.",16,fill="#475569")
B=Breadboard(g,100,330,cols=40,p=26); H=B.hole
pins=["VSS","VDD","V0","RS","RW","E","D0","D1","D2","D3","D4","D5","D6","D7","A","K"]
C={p:5+i for i,p in enumerate(pins)}
# LCD
lx=H(3,'a')[0]+6; rx_=H(22,'a')[0]-6
g.rect(lx,110,rx_-lx,170,"#166534","#052e16",rx=10,sw=2,top=True)
g.rect(lx+40,128,rx_-lx-80,92,"#84cc16","#365314",rx=4,sw=2,top=True)
g.text((lx+rx_)/2,170,"DripGuard  42 pic/min",20,fill="#1a2e05",weight="bold",anchor="middle")
g.text((lx+rx_)/2,200,"Țintă 40   OK",20,fill="#1a2e05",weight="bold",anchor="middle")
g.text(rx_-14,132,"LCD 1602",13,fill="#dcfce7",weight="bold",anchor="end")
for p in pins:
    x=H(C[p],'a')[0]
    g.rect(x-6,272,12,14,"#d4af37",rx=2,top=True)
    g.text(x+5,265,p,11,fill="#ffffff",weight="bold",rot=-90)
    g.line(x,286,x,H(C[p],'a')[1],"#a1a1aa",3,top=True)
    g.circle(x,H(C[p],'a')[1],4,"#9ca3af",top=True)
g.text(H(23,'a')[0]+8,300,"← pinii LCD-ului intră în rândul a, coloanele 5–20",14,fill="#166534",weight="bold",bg="#f0fdf4")
# Uno
U=uno(g,250,900,w=720)
bm=H(1,'B-')[1]
# alimentare Uno -> șinele de jos
g.wire(U["5V"],H(38,'B+'),RED,via=[(U["5V"][0],1240),(1290,1240),(1290,H(38,'B+')[1]+0),])
g.wire(U["GND"],H(39,'B-'),BLACK,via=[(U["GND"][0],1255),(1305,1255),(1305,H(39,'B-')[1])])
# GND: VSS, RW, K   | 5V: VDD
for p in ("VSS","RW","K"):
    g.wire(H(C[p],'e'),H(C[p],'B-'),BLACK,via=[(H(C[p],'e')[0],H(C[p],'B-')[1])])
g.wire(H(C["VDD"],'e'),H(C["VDD"],'B+'),RED,via=[(H(C["VDD"],'e')[0],H(C["VDD"],'B+')[1])])
# A: 220 ohm e19 -> e23, apoi d23 -> B+
resistor(g,H(C["A"],'c'),H(24,'c'),R220,"220 Ω (lumină fundal)",(H(25,'b')[0],H(25,'b')[1]+5))
g.wire(H(24,'e'),H(24,'B+'),RED,via=[(H(24,'e')[0],H(24,'B+')[1])])
# potențiometru 10k în rândul h, col 29-31
px=[H(c,'h')[0] for c in (29,30,31)]; py=H(29,'h')[1]
g.rect(px[0]-14,py-62,px[2]-px[0]+28,50,"#1e40af","#1e3a8a",rx=6,sw=1.5,top=True)
g.circle(px[1],py-37,17,"#e5e7eb","#6b7280",2,top=True); g.line(px[1],py-50,px[1],py-28,"#374151",4,top=True)
for x in px: g.line(x,py-12,x,py,"#9ca3af",3,top=True)
g.text(px[2]+34,py-40,"Potențiometru 10 kΩ",14,weight="bold",bg="#eff6ff")
g.text(px[2]+34,py-18,"(contrast)",14,weight="bold",bg="#eff6ff")
g.wire(H(29,'j'),H(29,'B+'),RED,via=[(H(29,'j')[0]-0,H(29,'B+')[1])])
g.wire(H(31,'j'),H(31,'B-'),BLACK,via=[(H(31,'j')[0],H(31,'B-')[1])])
cy=(H(1,'e')[1]+H(1,'f')[1])/2
g.wire(H(30,'f'),H(C["V0"],'e'),YELLOW,via=[(H(30,'f')[0],cy),(H(C["V0"],'e')[0],cy)])
# semnale -> Uno
sig=[("RS","D12",ORANGE),("E","D11",GREEN),("D4","D5",BLUE),("D5","D4",PURPLE),("D6","D3",CYAN),("D7","D2",PINK)]
for i,(p,u,col) in enumerate(sig):
    x=H(C[p],'e')[0]; lane=860-i*0  # benzi
    g.wire(H(C[p],'e'),U[u],col,via=[(x,884-i*14),(U[u][0],884-i*14)])
# tabel
tx=1330; ty=330
rows=[("Pin LCD","Unde merge"),("1 VSS","GND (− jos)"),("2 VDD","5 V (+ jos)"),("3 V0","mijlocul potențiometrului"),("4 RS","D12"),("5 RW","GND"),("6 E","D11"),("7–10 D0–D3","nimic (rămân libere)"),("11 D4","D5"),("12 D5","D4"),("13 D6","D3"),("14 D7","D2"),("15 A","220 Ω → 5 V"),("16 K","GND")]
g.rect(tx-20,ty-34,540,len(rows)*34+30,"#f8fafc","#cbd5e1",rx=10,sw=1.5,top=True)
for i,(a,b) in enumerate(rows):
    w="bold" if i==0 else "normal"
    g.text(tx,ty+i*34,a,16,weight="bold"); g.text(tx+170,ty+i*34,b,16,weight=w)
g.text(tx,ty+len(rows)*34+30,"Atenție: D4/D5 de pe LCD merg încrucișat",15,fill="#b91c1c",weight="bold")
g.text(tx,ty+len(rows)*34+52,"la D5/D4 pe Uno. Așa e în cod, nu e greșeală.",15,fill="#b91c1c",weight="bold")
g.text(tx,ty+len(rows)*34+90,"Test: firmware/tests/test_lcd",15,fill="#475569",weight="bold")
g.text(1330,ty+len(rows)*34+128,"Ecran aprins dar gol? Rotiți potențiometrul.",14,weight="bold",bg="#fef9c3")
svg=g.svg(); open('placa2.svg','w').write(svg)
cairosvg.svg2png(bytestring=svg.encode(),write_to='placa2.png',output_width=2850)
print("ok")

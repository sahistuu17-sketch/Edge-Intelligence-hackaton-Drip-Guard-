import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lib import *
import cairosvg
g=SVG(2100,1500)
g.text(40,48,"Placa 3 (v3) — ESP32-S3 legat de Uno. Fără senzori de temperatură: doar 2 fire de date + GND + LED",30,weight="bold")
g.text(40,80,"Placa e prea lată pentru un breadboard: o lăsați lângă el și o legați cu fire mamă–tată. Pe șinele acestui breadboard e 3,3 V, NU 5 V.",16,fill="#475569")
# placa S3, rotita: antena stanga, USB dreapta; J3 sus, J1 jos
J1=["3V3","3V3","RST","4","5","6","7","15","16","17","18","8","3","46","9","10","11","12","13","14","5Vin","GND"]
J3=["GND","TX","RX","1","2","42","41","40","39","38","37","36","35","0","45","48","47","21","20","19","GND ","GND  "]
sp=40; bx=420; by=170; bw=sp*22+150; bh=230
g.rect(bx,by,bw,bh,"#1f2937","#000",rx=10,sw=2)
g.rect(bx-40,by+50,70,bh-100,"#374151","#111827",rx=3); g.text(bx-5,by+bh/2+5,"antenă",12,fill="#e5e7eb",weight="bold",anchor="middle",rot=-90)
g.rect(bx+20,by+52,330,bh-104,"#d1d5db","#9ca3af",rx=4); g.text(bx+185,by+bh/2-6,"ESP32-S3-N16R8",22,fill="#374151",weight="bold",anchor="middle"); g.text(bx+185,by+bh/2+22,"(cutia argintie)",13,fill="#4b5563",anchor="middle")
g.rect(bx+bw-60,by+36,84,64,"#d4d4d8","#52525b",rx=8); g.text(bx+bw+40,by+64,"mufa de SUS = COM",14,weight="bold",fill="#b91c1c"); g.text(bx+bw+40,by+84,"← aici urcați codul",14,weight="bold",fill="#b91c1c")
g.rect(bx+bw-60,by+bh-100,84,64,"#d4d4d8","#52525b",rx=8); g.text(bx+bw+40,by+bh-68,"mufa de JOS = USB",14,weight="bold"); g.text(bx+bw+40,by+bh-48,"(nativă, nu o folosiți)",13,fill="#475569")
g.rect(bx+420,by+110,30,28,"#e5e7eb","#6b7280",rx=4); g.text(bx+435,by+104,"RST",12,fill="#fff",weight="bold",anchor="middle")
g.rect(bx+480,by+110,30,28,"#e5e7eb","#6b7280",rx=4); g.text(bx+495,by+104,"BOOT",12,fill="#fff",weight="bold",anchor="middle")
x0=bx+130
P={}
for i,p in enumerate(J3):
    x=x0+i*sp; y=by+14; g.rect(x-7,y-7,14,14,"#d4af37",rx=2,top=True); g.text(x,y+26,p,11,fill="#fff",weight="bold",anchor="middle")
    P.setdefault("J3_"+p,(x,y-8))
for i,p in enumerate(J1):
    x=x0+i*sp; y=by+bh-14; g.rect(x-7,y-7,14,14,"#d4af37",rx=2,top=True); g.text(x,y-16,p,11,fill="#fff",weight="bold",anchor="middle")
    P.setdefault("J1_"+p,(x,y+8))
g.text(x0-20,by-14,"rândul de SUS (începe cu GND, TX, RX)",13,weight="bold")

B=Breadboard(g,80,700,cols=56,p=24,label_rails=("3,3 V  (NU 5 V!)","GND")); H=B.hole
# alimentare
g.wire(P["J1_3V3"],H(30,'T+'),RED,via=[(P["J1_3V3"][0],560),(H(30,'T+')[0],560)])
g.wire(P["J1_GND"],H(54,'T-'),BLACK,via=[(P["J1_GND"][0],560),(H(54,'T-')[0],560)])
g.wire(H(1,'T+'),H(1,'B+'),RED,via=[(50,H(1,'T+')[1]),(50,H(1,'B+')[1])])
g.wire(H(2,'T-'),H(2,'B-'),BLACK,via=[(62,H(2,'T-')[1]),(62,H(2,'B-')[1])])
# Uno
U=module(g,60,170,250,150,"Arduino Uno (Placa 1)",["D1 (TX)","D6","GND"],color="#0e7490",pin_side="right")
g.wire(U["D1 (TX)"],H(8,'a'),GREEN,via=[(340,U["D1 (TX)"][1]),(340,640),(H(8,'a')[0],640)])
resistor(g,H(8,'c'),H(12,'c'),R1K,"1 kΩ",(H(8,'c')[0]+2,H(8,'c')[1]-16))
resistor(g,H(12,'d'),H(16,'d'),R2K,"2 kΩ",(H(16,'e')[0]+10,H(16,'e')[1]+2))
g.wire(H(16,'a'),H(16,'T-'),BLACK)
g.wire(H(12,'a'),P["J1_18"],GREEN,via=[(H(12,'a')[0],610),(P["J1_18"][0]-0,610)])
g.text(H(10,'h')[0],H(10,'h')[1]+4,"divizor 5 V → 3,3 V",14,weight="bold",anchor="middle",bg="#dcfce7")
g.wire(P["J1_17"],U["D6"],BLUE,via=[(P["J1_17"][0],590),(370,590),(370,U["D6"][1])])
g.wire(U["GND"],H(20,'T-'),BLACK,via=[(355,U["GND"][1]),(355,660),(H(20,'T-')[0],660)])
# LED extern pe GPIO2 (optional)
g.wire(P["J3_2"],H(44,'f'),PINK,via=[(P["J3_2"][0],130),(1960,130),(1960,(H(1,'e')[1]+H(1,'f')[1])/2),(H(44,'f')[0],(H(1,'e')[1]+H(1,'f')[1])/2)])
resistor(g,H(44,'g'),H(47,'g'),R220,"220 Ω",(H(44,'g')[0]-6,H(44,'g')[1]+44))
led(g,H(47,'h'),H(48,'h'),"#fecaca","LED alertă")
g.wire(H(48,'j'),H(48,'B-'),BLACK,via=[(H(48,'j')[0],H(48,'B-')[1])])
# tabel
tx=1180; ty=1150
rows=[("Pin S3","Merge la"),("3V3 (jos, #1)","șina + (3,3 V)"),("GND (jos, #22, ultimul)","șina − (GND)"),("18 (jos, #11)","nodul divizorului (de la Uno D1)"),("17 (jos, #10)","Uno D6 direct"),("2 (sus, #5)","220 Ω → LED alertă (opțional)")]
g.rect(tx-20,ty-34,880,len(rows)*32+28,"#f8fafc","#cbd5e1",rx=10,sw=1.5,top=True)
for i,(a,b) in enumerate(rows):
    g.text(tx,ty+i*32,a,15,weight="bold"); g.text(tx+220,ty+i*32,b,15,weight="bold" if i==0 else "normal")
notes=["Nu folosiți: GPIO35, 36, 37 (memorie internă), 0, 3, 45, 46 (pini de pornire), 19/20 (USB).","5V de pe placă NU se leagă la nimic de aici. GND Uno ↔ GND S3 e obligatoriu.","Pinii îi alege codul singur (CONFIG_IDF_TARGET_ESP32S3): nu schimbați nimic în sketch.","Pe placă numele pinilor sunt scrise lângă fiecare pin: verificați numele înainte să înfigeți firul."]
for i,t in enumerate(notes): g.text(60,1240+i*28,t,15,weight="bold" if i==1 else "normal",fill="#b91c1c" if i==1 else "#0f172a")

used={"J1_3V3":"1","J1_17":"10","J1_18":"11","J1_GND":"22","J3_2":"5"}
for k,n in used.items():
    x,y=P[k]
    if k.startswith("J1"): g.circle(x,y-8,13,"none","#f43f5e",3,top=True); g.text(x,y+30,"#"+n,12,fill="#be123c",weight="bold",anchor="middle",bg="#fff1f2")
    else: g.circle(x,y+8,13,"none","#f43f5e",3,top=True)
g.text(x0-20,by+bh+72,"rândul de JOS (începe cu 3V3, 3V3, RST). #n = al câtelea pin, numărând de la stânga (de la antenă). Cercurile roșii = pinii pe care îi folosiți.",13,weight="bold",bg="#ffffff")

svg=g.svg(); open('placa3_s3_v3_flux.svg','w').write(svg)
cairosvg.svg2png(bytestring=svg.encode(),write_to='placa3_s3_v3_flux.png',output_width=3150)
print("ok")

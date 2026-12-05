# Cutia unică DripGuard v3: vedere din față (ușa scoasă) + secțiune laterală. Toate cotele în mm.
import cairosvg, os
S=3.2   # px pe mm
OX,OY=420,170
W,H,D=165,210,80
out=[]
def r(x,y,w,h,fill="none",st="#0f172a",sw=2,rx=0,dash=None,ox=OX,oy=OY,op=1):
    d=f' stroke-dasharray="{dash}"' if dash else ''
    out.append(f'<rect x="{ox+x*S}" y="{oy+y*S}" width="{w*S}" height="{h*S}" rx="{rx*S}" fill="{fill}" fill-opacity="{op}" stroke="{st}" stroke-width="{sw}"{d}/>')
def c(x,y,dmm,fill="none",st="#0f172a",sw=2,ox=OX,oy=OY):
    out.append(f'<circle cx="{ox+x*S}" cy="{oy+y*S}" r="{dmm/2*S}" fill="{fill}" stroke="{st}" stroke-width="{sw}"/>')
def t(x,y,s,size=15,fill="#0f172a",w="normal",anchor="start",ox=OX,oy=OY,raw=False,rot=0):
    X,Y=(x,y) if raw else (ox+x*S,oy+y*S)
    tr=f' transform="rotate({rot} {X} {Y})"' if rot else ''
    s=s.replace("&","&amp;").replace("<","&lt;")
    out.append(f'<text x="{X}" y="{Y}" font-family="DejaVu Sans" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}"{tr}>{s}</text>')
def line(x1,y1,x2,y2,st="#0f172a",sw=2,ox=OX,oy=OY,dash=None):
    d=f' stroke-dasharray="{dash}"' if dash else ''
    out.append(f'<line x1="{ox+x1*S}" y1="{oy+y1*S}" x2="{ox+x2*S}" y2="{oy+y2*S}" stroke="{st}" stroke-width="{sw}"{d}/>')
def dim(x1,y1,x2,y2,label,off=8,ox=OX,oy=OY,vert=False):
    if vert:
        X=x1-off; line(X,y1,X,y2,"#2563eb",1.5,ox,oy); line(X-2,y1,X+2,y1,"#2563eb",1.5,ox,oy); line(X-2,y2,X+2,y2,"#2563eb",1.5,ox,oy)
        t(X-2,(y1+y2)/2,label,14,"#2563eb","bold","middle",ox,oy,rot=-90)
    else:
        Y=y1-off; line(x1,Y,x2,Y,"#2563eb",1.5,ox,oy); line(x1,Y-2,x1,Y+2,"#2563eb",1.5,ox,oy); line(x2,Y-2,x2,Y+2,"#2563eb",1.5,ox,oy)
        t((x1+x2)/2,Y-2,label,14,"#2563eb","bold","middle",ox,oy)

def co(px,py,ly,lines,col="#0f172a"):
    LX=-8
    line(px,py,LX+2,ly,"#64748b",1.2); c(px,py,1.6,"#64748b","#64748b",1)
    for i,l in enumerate(lines): t(LX,ly+1+i*4.6,l,12,col,"bold" if i==0 else "normal","end")
out.append(f'<text x="40" y="50" font-family="DejaVu Sans" font-size="30" font-weight="bold">DripGuard v3: cutia unică pe stativ (propunere de cote, de potrivit cu CAD-ul vostru)</text>')
out.append(f'<text x="40" y="82" font-family="DejaVu Sans" font-size="16" fill="#475569">Vedere din FAȚĂ, cu ușa compartimentului umed și capacul scoase. Toate cotele în mm. Măsurați camera de picurare, tubul și plăcile voastre înainte să tipăriți.</text>')

# carcasa
r(0,0,W,H,"#f1f5f9","#0f172a",3,rx=4)
dim(0,0,W,0,f"exterior: {W} lățime × {H} înălțime × {D} adâncime",10); 
# compartiment umed
WET=55
r(2.5,2.5,WET-2.5,H-5,"#1f2937","#0f172a",2)
t(WET/2,-3.5,"UMED (negru, opac)",13,"#0f172a","bold","middle"); t(WET+1.5,-3.5,"|",13)
r(WET,2.5,3,H-5,"#64748b","#0f172a",1.5)  # perete stropi

# fanta sus
r(WET/2-5,0,10,14,"#ffffff","#ef4444",2); co(WET/2,4,4,["fantă U 10, deschisă în față","tubul de la pungă intră de sus"])
# camera de picurare
cx=WET/2
r(cx-11.5,14,23,80,"#cbd5e1","#94a3b8",2,rx=6,op=0.9)
co(cx-6,70,70,["camera de picurare","locaș semicircular Ø măsurat + 1","(de obicei Ø 20–24, lungime 60–80)"])
c(cx,20,6,"#60a5fa","#1d4ed8",1.5); co(cx-3,20,20,["vârful de unde cade picătura"])
# senzor picaturi
yd=48
line(cx,24,cx,yd,"#38bdf8",1,dash="3,3")
r(3,yd-3,8.5,6,"#fde68a","#b45309",1.5); co(5,yd,38,["LED alb Ø5,2 + tunel 8","(senzor picături, A0)"])
r(WET-11.5,yd-3,9,6,"#fca5a5","#b91c1c",1.5); co(WET-8,yd+2,54,["LDR Ø5,2 + tunel 8, pe aceeași axă","axa la 10–20 sub vârf (aici ≈ 28)"])
line(11.5,yd,WET-11.5,yd,"#fde047",2,dash="5,4")


# tub
line(cx,94,cx,H,"#e2e8f0",4)
# senzor aer
ya=112; r(5,ya-8,WET-10,16,"#334155","#94a3b8",1.5)
r(6,ya-3,8,6,"#fde68a","#b45309",1.5); r(WET-14,ya-3,8,6,"#fca5a5","#b91c1c",1.5)
co(8,ya,108,["bloc AER (LED + LDR peste tub, A1)","canal tub = Ø exterior + 0,4"])
# servo
ys=150
r(8,ys-6,22.6,12.4,"#2563eb","#1e3a8a",2); t(19.3,ys+2,"SG90",11,"#ffffff","bold","middle")
co(9,ys,140,["servo SG90 (D9)","buzunar 22,6 × 12,4, urechi 32"])
c(14,ys,5,"#ffffff","#1e3a8a",1.5)
line(14,ys,cx-2,ys+12,"#f8fafc",4)
r(cx+2.5,ys-10,4,30,"#94a3b8","#0f172a",1.5); co(cx+4,ys+16,160,["nicovală rigidă: brațul servo","strânge tubul pe ea; tub la 10–15 de ax"])
# ghidaje U
for yy in (100,132,185): r(cx-4,yy,8,4,"#475569","#cbd5e1",1)
co(cx-4,187,180,["ghidaje U pentru tub (Ø tub + 0,5)"])
# fanta jos + scurgere
r(cx-4,H-14,8,14,"#ffffff","#ef4444",2); co(cx-4,H-6,205,["fantă U 8 jos: tubul spre pacient"])
c(12,H-6,4,"#0f172a","#fde047",1.5); co(10,H-6,195,["gaură de scurgere Ø4 în colț"])

# compartiment uscat
X0=WET+3
t(X0+52,-3.5,"USCAT (electronică)",13,"#0f172a","bold","middle")
# LCD
r(X0+12,10,80,36,"#a3e635","#365314",2,rx=2); r(X0+16,17,72,22,"#d9f99d","#365314",1.5)
t(X0+52,30,"LCD 1602: fereastră 72 × 22",12,"#1a2e05","bold","middle"); t(X0+52,51,"modul 80 × 36, găuri Ø3 la 75 × 31",11,"#334155","normal","middle")
for (a,b) in ((X0+14.5,12.5),(X0+89.5,12.5),(X0+14.5,43.5),(X0+89.5,43.5)): c(a,b,3,"#ffffff","#365314",1)
# joystick, LED, buzzer
c(X0+30,75,22,"#e2e8f0","#0f172a",2); t(X0+30,77,"joystick",11,"#0f172a","bold","middle"); t(X0+30,92,"gaură Ø22",11,"#0f172a","normal","middle")
c(X0+62,68,5.2,"#ef4444","#7f1d1d",1.5); t(X0+68,69,"LED alarmă Ø5,2",11,"#0f172a","bold")
c(X0+62,80,5.2,"#22c55e","#14532d",1.5); t(X0+68,81,"LED AI (ESP32) Ø5,2",11,"#0f172a","bold")
for i in range(3):
    for j in range(3): c(X0+80+i*4,92+j*4,2,"#0f172a","#0f172a",1)
t(X0+75,107,"buzzer: 9 găuri Ø2",11,"#0f172a","bold")
# interior (linie punctata = pe peretele din spate)
r(X0+6,112,55,44,"none","#7c3aed",2,dash="6,4"); t(X0+33,130,"mini breadboard",12,"#7c3aed","bold","middle"); t(X0+33,136,"(divizor, LED-uri) pe spate",11,"#7c3aed","normal","middle")
r(X0+68,118,34,69,"none","#0e7490",2,dash="6,4"); t(X0+85,150,"Uno",13,"#0e7490","bold","middle"); t(X0+85,156,"54 × 69",11,"#0e7490","normal","middle"); t(X0+85,162,"pe distanțiere",11,"#0e7490","normal","middle")
r(X0+6,163,58,30,"none","#b45309",2,dash="6,4"); t(X0+35,176,"ESP32-S3 pe raft",12,"#b45309","bold","middle"); t(X0+35,182,"(69 × 28, verificați)",11,"#b45309","normal","middle")
t(X0+2,H+6,"liniile punctate = piese în interior, pe peretele din spate / pe raft",11,"#7c3aed","normal")
# orificii pe peretele drept
r(W-1,160,4,13,"#ef4444","#7f1d1d",1.5); t(W+5,168,"USB-B Uno 13 × 12",12,"#b91c1c","bold")
r(W-1,180,4,6,"#ef4444","#7f1d1d",1.5); t(W+5,185,"USB-C ESP32 (mufa de SUS, COM) 11 × 6",12,"#b91c1c","bold")
t(W+5,175,"(peretele DREPT)",11,"#b91c1c","normal")
# fir prin perete
c(WET+1.5,96,5,"#fde047","#0f172a",1.5); t(WET+5,98,"perete anti-stropi 3 mm (gri), complet;",11,"#0f172a","bold"); t(WET+5,102,"fire senzori + servo printr-o gaură Ø5,",11,"#0f172a","normal"); t(WET+5,106,"sus, sigilată cu silicon cald",11,"#0f172a","normal")

# vedere laterala
OX2=OX+(W+120)*S; OY2=OY
t(0,-22,"Secțiune din LATERAL",18,"#0f172a","bold","start",OX2,OY2)
r(0,0,D,H,"#f1f5f9","#0f172a",3,rx=4,ox=OX2,oy=OY2)
dim(0,0,D,0,f"{D} adâncime",10,ox=OX2,oy=OY2)
r(D-3,0,3,H,"#334155","#0f172a",1.5,ox=OX2,oy=OY2); t(D+4,20,"ușă / capac față 3 mm",12,"#0f172a","bold","start",OX2,OY2)
t(D+4,25,"buză de 3 mm peste pereți",11,"#0f172a","normal","start",OX2,OY2)
t(D+4,30,"(lumina nu intră pe la margini)",11,"#0f172a","normal","start",OX2,OY2)
r(-14,30,14,24,"#94a3b8","#0f172a",2,ox=OX2,oy=OY2); r(-14,150,14,24,"#94a3b8","#0f172a",2,ox=OX2,oy=OY2)
t(-16,26,"prindere stativ",12,"#0f172a","bold","end",OX2,OY2); t(-16,31,"jgheab Ø 25–30",11,"#0f172a","normal","end",OX2,OY2)
t(-16,36,"+ 2 fante colier 5 × 2,5",11,"#0f172a","normal","end",OX2,OY2)
t(-16,41,"(sau bandă velcro)",11,"#0f172a","normal","end",OX2,OY2)
c(-24,100,25,"none","#64748b",2,ox=OX2,oy=OY2); t(-24,128,"stativ",11,"#64748b","normal","middle",OX2,OY2)
r(6,120,4,70,"#7c3aed","#4c1d95",1,ox=OX2,oy=OY2); t(12,125,"mini breadboard + Uno",11,"#4c1d95","bold","start",OX2,OY2); t(12,130,"pe spate, distanțiere 6",11,"#4c1d95","normal","start",OX2,OY2)
r(20,186,50,3,"#b45309","#78350f",1,ox=OX2,oy=OY2); t(22,183,"raft ESP32",11,"#78350f","bold","start",OX2,OY2)
r(D-15,10,12,36,"#a3e635","#365314",1,ox=OX2,oy=OY2); t(D-17,30,"LCD",11,"#365314","bold","end",OX2,OY2)
r(D-35,65,32,20,"#e2e8f0","#0f172a",1,ox=OX2,oy=OY2); t(D-37,78,"joystick ~32",11,"#0f172a","bold","end",OX2,OY2)

# tabel de reguli
rules=["REGULI pentru CAD-ul vostru",
"1. Partea UMEDĂ separată complet de electronică (perete anti-stropi). Firele trec printr-o singură gaură SUS, sigilată.",
"2. Compartimentul umed din PLA NEGRU, pereți ≥ 2 mm, ușa cu buză de 3 mm. Testați: lanterna telefonului lipită de cutie nu trebuie să schimbe valoarea LDR.",
"3. Camera de picurare intră din FAȚĂ (ușa se deschide), tubul se pune prin fantele U fără să deconectați trusa.",
"4. LED și LDR față în față, pe aceeași axă, prin centrul camerei, 10–20 mm sub vârful picăturii; tuneluri de 8 mm în jurul lor.",
"5. Clema: tubul la 10–15 mm de axul servo-ului, nicovala rigidă (3+ perimetre, 40 % umplere). Unghiurile le găsiți cu test_servo.",
"6. Cutia stă VERTICAL pe stativ, cu camera de picurare dreaptă (picătura cade pe axă). Punga deasupra, la 60–80 cm de braț.",
"7. Se tipărește din 3 bucăți: carcasa (spate + pereți), ușa umedă, capacul uscat. Încape pe un pat de 220 × 220.",
]
for i,s in enumerate(rules):
    out.append(f'<text x="40" y="{OY2+(H+22)*S+i*26}" font-family="DejaVu Sans" font-size="{17 if i==0 else 14}" font-weight="{"bold" if i==0 else "normal"}" fill="#0f172a">{s.replace("&","&amp;")}</text>')

Wt=int(OX2+(D+120)*S+40); Ht=int(OY+(H+22)*S+8*26+30)
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wt}" height="{Ht}" viewBox="0 0 {Wt} {Ht}"><rect width="100%" height="100%" fill="#ffffff"/>'+"".join(out)+'</svg>'

HERE=os.path.dirname(os.path.abspath(__file__))
open(os.path.join(HERE,'cutie_v3.svg'),'w').write(svg)
cairosvg.svg2png(bytestring=svg.encode(),write_to=os.path.join(HERE,'cutie_v3.png'))

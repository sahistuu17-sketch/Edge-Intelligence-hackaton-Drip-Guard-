import html, math
class SVG:
    def __init__(s,W,H): s.W,s.H,s.o,s.top=W,H,[],[]
    def add(s,x,top=False): (s.top if top else s.o).append(x)
    def text(s,x,y,t,size=16,fill="#0f172a",weight="normal",anchor="start",rot=None,top=True,bg=None):
        tr=f' transform="rotate({rot} {x} {y})"' if rot is not None else ''
        if bg:
            w=len(t)*size*0.58+12
            x0=x-6 if anchor=="start" else (x-w/2 if anchor=="middle" else x-w+6)
            s.add(f'<rect x="{x0}" y="{y-size}" width="{w}" height="{size+8}" rx="5" fill="{bg}" opacity="0.92"/>',top)
        s.add(f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}"{tr}>{html.escape(t)}</text>',top)
    def rect(s,x,y,w,h,fill,stroke="none",rx=6,sw=2,top=False,op=1):
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>',top)
    def circle(s,x,y,r,fill,stroke="none",sw=1,top=False):
        s.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>',top)
    def line(s,x1,y1,x2,y2,c,w=3,top=False,cap="round"):
        s.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="{w}" stroke-linecap="{cap}"/>',top)
    def wire(s,p1,p2,color,bend=0.35,via=None):
        (x1,y1),(x2,y2)=p1,p2
        if via:
            d=f"M{x1},{y1} "+" ".join(f"L{x},{y}" for x,y in via)+f" L{x2},{y2}"
        else:
            dy=y2-y1; dx=x2-x1
            c1=(x1+dx*0.1, y1+dy*bend if abs(dy)>20 else y1-40)
            c2=(x2-dx*0.1, y2-dy*bend if abs(dy)>20 else y2-40)
            d=f"M{x1},{y1} C{c1[0]},{c1[1]} {c2[0]},{c2[1]} {x2},{y2}"
        s.add(f'<path d="{d}" fill="none" stroke="#1f2937" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" opacity="0.55"/>',True)
        s.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>',True)
        for x,y in (p1,p2):
            s.circle(x,y,4.5,"#9ca3af","#374151",1.5,top=True)
    def svg(s):
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.W}" height="{s.H}" viewBox="0 0 {s.W} {s.H}"><rect width="{s.W}" height="{s.H}" fill="#ffffff"/>'+"".join(s.o)+"".join(s.top)+'</svg>'

RED="#dc2626"; BLACK="#111827"; GREEN="#16a34a"; ORANGE="#f97316"; YELLOW="#eab308"; BLUE="#2563eb"; PURPLE="#7c3aed"; WHITE="#e5e7eb"; BROWN="#92400e"; GREY="#6b7280"; CYAN="#06b6d4"; PINK="#ec4899"

class Breadboard:
    ROWS=['T+','T-','a','b','c','d','e','f','g','h','i','j','B+','B-']
    def __init__(s,g,x,y,cols=60,p=18,label_rails=("5 V","GND")):
        s.g,s.x,s.y,s.cols,s.p=g,x,y,cols,p
        s.w=cols*p+60; s.h=p*17+20
        g.rect(x,y,s.w,s.h,"#f1f1ec","#c9c9bf",rx=10,sw=2)
        g.rect(x+10,s.ry('e')+p*0.5+2,s.w-20,p-4,"#e2e2da",rx=3)   # canal central
        for rr,col in (('T+',RED),('T-',BLUE),('B+',RED),('B-',BLUE)):
            yy=s.ry(rr)+(-p*0.6 if rr in('T+','B+') else p*0.6)
            g.line(x+30,yy,x+s.w-30,yy,col,2)
        for r in s.ROWS:
            for c in range(1,cols+1):
                if r in('T+','T-','B+','B-') and (c-1)%6==5: continue
                hx,hy=s.hole(c,r); g.rect(hx-4,hy-4,8,8,"#3f3f46",rx=1.5)
        for r in 'abcdefghij':
            g.text(x+14,s.ry(r)+5,r,12,fill="#71717a",anchor="middle",top=False)
            g.text(x+s.w-14,s.ry(r)+5,r,12,fill="#71717a",anchor="middle",top=False)
        for c in range(1,cols+1):
            if c==1 or c%5==0:
                hx,_=s.hole(c,'a'); g.text(hx,s.ry('a')-p*0.55,str(c),11,fill="#71717a",anchor="middle",top=False)
                g.text(hx,s.ry('j')+p*0.95,str(c),11,fill="#71717a",anchor="middle",top=False)
        g.text(x+30,s.ry('T+')-p*0.9,"+ "+label_rails[0],13,fill=RED,weight="bold",top=False)
        g.text(x+30,s.ry('B-')+p*1.5,"− "+label_rails[1],13,fill=BLUE,weight="bold",top=False)
    def ry(s,r):
        i=s.ROWS.index(r); y=s.y+18+i*s.p
        if i>=2: y+=s.p*0.6
        if i>=7: y+=s.p*0.8
        if i>=12: y+=s.p*0.6
        return y
    def hole(s,c,r):
        x=s.x+30+(c-1)*s.p+ (s.p*0.0)
        return (x, s.ry(r))

def resistor(g,p1,p2,bands,label=None,lpos=None):
    (x1,y1),(x2,y2)=p1,p2
    g.line(x1,y1,x2,y2,"#9ca3af",3,top=True)
    mx,my=(x1+x2)/2,(y1+y2)/2; ang=math.degrees(math.atan2(y2-y1,x2-x1))
    L=min(46,math.hypot(x2-x1,y2-y1)-10)
    parts=[f'<rect x="{-L/2}" y="-8" width="{L}" height="16" rx="7" fill="#e7c9a0" stroke="#a16207" stroke-width="1.2"/>']
    for i,b in enumerate(bands):
        bx=-L/2+6+i*(L-14)/max(1,len(bands)-1) if len(bands)>1 else 0
        parts.append(f'<rect x="{bx-2}" y="-8" width="4" height="16" fill="{b}"/>')
    g.add(f'<g transform="translate({mx},{my}) rotate({ang})">'+"".join(parts)+'</g>',True)
    for x,y in (p1,p2): g.circle(x,y,3.5,"#9ca3af",top=True)
    if label: g.text(*(lpos or (mx+12,my-14)),label,14,weight="bold",bg="#fffbeb")
R220=["#dc2626","#dc2626","#5b3a1a","#d4af37"]; R10K=["#5b3a1a","#111","#f97316","#d4af37"]
R1K=["#5b3a1a","#111","#dc2626","#d4af37"]; R2K=["#dc2626","#111","#dc2626","#d4af37"]; R4K7=["#eab308","#7c3aed","#dc2626","#d4af37"]

def led(g,pa,pk,color="#f8fafc",label=None):
    (xa,ya),(xk,yk)=pa,pk
    cx,cy=(xa+xk)/2,min(ya,yk)-26
    g.line(xa,ya,cx-5,cy+8,"#9ca3af",2.5,top=True); g.line(xk,yk,cx+5,cy+8,"#9ca3af",2.5,top=True)
    g.add(f'<path d="M{cx-11},{cy+10} L{cx-11},{cy-6} A11,11 0 0 1 {cx+11},{cy-6} L{cx+11},{cy+10} Z" fill="{color}" stroke="#94a3b8" stroke-width="1.5"/>',True)
    g.rect(cx-13,cy+8,26,5,color,"#94a3b8",rx=2,sw=1,top=True)
    g.text(xa,ya+22,"+",14,fill=RED,weight="bold",anchor="middle"); g.text(xk,yk+22,"−",14,fill=BLUE,weight="bold",anchor="middle")
    if label: g.text(cx,cy-22,label,13,anchor="middle",weight="bold",bg="#ffffff")

def ldr(g,p1,p2,label=None):
    (x1,y1),(x2,y2)=p1,p2; cx,cy=(x1+x2)/2,min(y1,y2)-24
    g.line(x1,y1,cx-6,cy+6,"#9ca3af",2.5,top=True); g.line(x2,y2,cx+6,cy+6,"#9ca3af",2.5,top=True)
    g.circle(cx,cy,13,"#f59e0b","#92400e",1.5,top=True)
    g.add(f'<path d="M{cx-8},{cy-5} q4,-6 8,0 t8,0 M{cx-8},{cy+3} q4,-6 8,0 t8,0" stroke="#7c2d12" stroke-width="1.6" fill="none"/>',True)
    if label: g.text(cx,cy-20,label,13,anchor="middle",weight="bold",bg="#ffffff")

def buzzer(g,pp,pm,label=None):
    (x1,y1),(x2,y2)=pp,pm; cx,cy=(x1+x2)/2,(y1+y2)/2
    g.circle(cx,cy,24,"#111827","#000",1,top=True); g.circle(cx,cy,5,"#374151",top=True)
    g.text(x1,y1-28,"+",15,fill=RED,weight="bold",anchor="middle")
    if label: g.text(cx,cy+44,label,13,anchor="middle",weight="bold",bg="#ffffff")

def ecap(g,pp,pm,label=None):
    (x1,y1),(x2,y2)=pp,pm; cx=(x1+x2)/2; cy=min(y1,y2)-30
    g.line(x1,y1,cx-5,cy+14,"#9ca3af",2.5,top=True); g.line(x2,y2,cx+5,cy+14,"#9ca3af",2.5,top=True)
    g.rect(cx-13,cy-18,26,34,"#1d4ed8","#1e3a8a",rx=5,sw=1.2,top=True); g.rect(cx+5,cy-18,6,34,"#cbd5e1",rx=2,top=True)
    g.text(cx+8,cy+3,"−",12,fill="#0f172a",weight="bold",anchor="middle")
    if label: g.text(cx,cy-26,label,13,anchor="middle",weight="bold",bg="#ffffff")

def module(g,x,y,w,h,title,pins,color="#1d4ed8",pin_side="bottom",sub=None):
    g.rect(x,y,w,h,color,"#0b1220",rx=8,sw=1.5,top=True)
    if pin_side in ("left","right"):
        g.text(x+w/2,y-10,title,15,fill="#0f172a",weight="bold",anchor="middle")
        if sub: g.text(x+w/2,y+h+20,sub,12,fill="#475569",anchor="middle")
    else:
        ty=y+h-34 if pin_side=="top" else y+24
        g.text(x+w/2,ty,title,15,fill="#ffffff",weight="bold",anchor="middle")
        if sub: g.text(x+w/2,ty+20,sub,12,fill="#e2e8f0",anchor="middle")
    pos={}
    n=len(pins)
    for i,p in enumerate(pins):
        if pin_side=="bottom":
            px=x+w*(i+0.5)/n; py=y+h
            g.rect(px-5,py-4,10,12,"#d4af37",rx=2,top=True); g.text(px,py-12,p,12,fill="#ffffff",anchor="middle",weight="bold")
            pos[p]=(px,py+6)
        elif pin_side=="top":
            px=x+w*(i+0.5)/n; py=y
            g.rect(px-5,py-8,10,12,"#d4af37",rx=2,top=True); g.text(px,py+18,p,12,fill="#ffffff",anchor="middle",weight="bold")
            pos[p]=(px,py-6)
        elif pin_side=="left":
            px=x; py=y+h*(i+0.5)/n
            g.rect(px-8,py-5,12,10,"#d4af37",rx=2,top=True); g.text(px+10,py+4,p,12,fill="#ffffff",weight="bold")
            pos[p]=(px-6,py)
        elif pin_side=="right":
            px=x+w; py=y+h*(i+0.5)/n
            g.rect(px-4,py-5,12,10,"#d4af37",rx=2,top=True); g.text(px-10,py+4,p,12,fill="#ffffff",weight="bold",anchor="end")
            pos[p]=(px+6,py)
    return pos

def uno(g,x,y,w=620,h=300):
    """Uno culcat, USB în stânga. Întoarce pozițiile pinilor."""
    g.rect(x,y,w,h,"#0e7490","#075985",rx=16,sw=2)
    g.rect(x-34,y+36,60,80,"#a1a1aa","#52525b",rx=6); g.text(x-4,y+82,"USB",13,anchor="middle",weight="bold",top=False)
    g.rect(x-24,y+200,46,64,"#1f2937",rx=6)
    g.text(x+w*0.55,y+h/2+12,"ARDUINO UNO",34,fill="#ecfeff",weight="bold",anchor="middle",top=False)
    pos={}
    top=["GND","D13","D12","D11","D10","D9","D8","D7","D6","D5","D4","D3","D2","D1","D0"]
    sp=34; x0=x+w-30-sp*(len(top)-1)
    g.rect(x0-16,y+8,sp*(len(top)-1)+32,26,"#111827",rx=3)
    for i,p in enumerate(top):
        px=x0+i*sp; g.rect(px-6,y+14,12,12,"#52525b",rx=2); g.text(px,y+50,p,12,fill="#ecfeff",anchor="middle",weight="bold",top=False)
        pos[p if p!="GND" else "GNDt"]=(px,y+20)
    bot=["IORF","RST","3V3","5V","GND","GND2","VIN",None,"A0","A1","A2","A3","A4","A5"]
    xx=x+230
    for p in bot:
        if p is None: xx+=24; continue
        g.rect(xx-14,y+h-34,28,26,"#111827",rx=2); g.rect(xx-6,y+h-28,12,12,"#52525b",rx=2)
        g.text(xx,y+h-42,p.replace("GND2","GND"),11,fill="#ecfeff",anchor="middle",weight="bold",top=False)
        pos[p]=(xx,y+h-22); xx+=sp
    return pos

def uno_flipped(g,x,y,w=640,h=300):
    """Uno întors 180° (USB în dreapta): pinii digitali jos, spre breadboard; 5V/GND/A0–A5 sus."""
    g.rect(x,y,w,h,"#0e7490","#075985",rx=16,sw=2)
    g.rect(x+w-26,y+h-116,60,80,"#a1a1aa","#52525b",rx=6); g.text(x+w+4,y+h-70,"USB",13,anchor="middle",weight="bold",top=False)
    g.rect(x+w-22,y+36,46,64,"#1f2937",rx=6)
    g.text(x+w*0.45,y+h/2+4,"ARDUINO UNO",34,fill="#ecfeff",weight="bold",anchor="middle",top=False)
    g.text(x+w*0.45,y+h/2+32,"(desenat întors: USB în dreapta)",14,fill="#cffafe",anchor="middle",top=False)
    pos={}
    bot=["D0","D1","D2","D3","D4","D5","D6","D7","D8","D9","D10","D11","D12","D13","GND"]
    sp=34; x0=x+30
    g.rect(x0-16,y+h-34,sp*(len(bot)-1)+32,26,"#111827",rx=3)
    for i,p in enumerate(bot):
        px=x0+i*sp; g.rect(px-6,y+h-28,12,12,"#52525b",rx=2); g.text(px,y+h-44,p,12,fill="#ecfeff",anchor="middle",weight="bold",top=False)
        pos[p if p!="GND" else "GNDd"]=(px,y+h-22)
    top=["A5","A4","A3","A2","A1","A0",None,"VIN","GND2","GND","5V","3V3","RST","IORF"]
    xx=x+60
    for p in top:
        if p is None: xx+=24; continue
        g.rect(xx-14,y+8,28,26,"#111827",rx=2); g.rect(xx-6,y+14,12,12,"#52525b",rx=2)
        g.text(xx,y+52,p.replace("GND2","GND"),11,fill="#ecfeff",anchor="middle",weight="bold",top=False)
        pos[p]=(xx,y+20); xx+=sp
    return pos

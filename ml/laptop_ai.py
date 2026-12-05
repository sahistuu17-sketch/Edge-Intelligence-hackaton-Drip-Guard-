# laptop_ai.py — AI-ul DripGuard pe laptop, când nu aveți ESP32
# Uno trimite datele prin USB; laptopul învață tiparele, prezice și dă alerta pe telefon.
# Folosire:
#   python laptop_ai.py COM3 collect normal    (strânge date cu eticheta „normal”; Ctrl+C la final)
#   python laptop_ai.py COM3 run               (învață din folderul data/ și pornește)
# Pe Mac portul arată ca /dev/cu.usbmodem1101, pe Linux /dev/ttyACM0.
import asyncio, collections, csv, glob, json, os, sys, threading, time, urllib.request
import numpy as np
import serial, websockets
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold, cross_val_score

COLS = ["dpm", "ml", "flowW", "air", "pos", "target", "alarm", "leak", "tSite", "tExp"]
ALARMS = ["OK", "PUNGA ~GOALA", "INFILTRATIE?", "AER IN TUB", "PUNGA GOALA",
          "OCLUZIE", "CURGERE LIBERA", "SCURGERE BRAT"]   # aceeași ordine ca în sketch
DROPS_PER_ML = 20
WIN, STEP = 200, 20          # fereastră de 20 s (10 rânduri pe secundă), o predicție la 2 s
NTFY = os.environ.get("NTFY_TOPIC", "")   # setați-l în terminal, nu în cod, ca să nu ajungă pe GitHub


def parse(line):
    p = line.strip().split(",")
    if len(p) != len(COLS):
        return None
    try:
        return [float(x) for x in p]          # „nan” (temperatură încă necunoscută) devine NaN
    except ValueError:
        return None


def features(win):
    a = np.array(win, dtype=float)
    cool = np.nan_to_num(a[:, 9] - a[:, 8])  # cât s-a răcit pielea față de cât ar trebui
    f = []
    for c in (a[:, 0], a[:, 1], a[:, 3], a[:, 4], a[:, 7], cool):
        f += [c.mean(), c.std(), c.min(), c.max(), c[-20:].mean() - c[:20].mean()]
    f.append(a[:, 0].mean() - a[:, 5].mean() * DROPS_PER_ML / 60)   # depărtarea de țintă, pic/min
    return f


def notify(title, text):
    print("  >>", title)
    if not NTFY:
        return
    def send():
        try:
            req = urllib.request.Request("https://ntfy.sh/" + NTFY, data=text.encode(),
                                         headers={"Title": title.encode("ascii", "ignore").decode()})
            urllib.request.urlopen(req, timeout=5)
        except Exception as e:
            print("  (alerta pe telefon n-a plecat:", e, ")")
    threading.Thread(target=send, daemon=True).start()


def collect(port, label):
    os.makedirs("data", exist_ok=True)
    path = f"data/{label}_{time.strftime('%H%M%S')}.csv"
    n = 0
    with serial.Serial(port, 115200, timeout=1) as s, open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        print(f"Înregistrez „{label}” în {path}. Ctrl+C ca să te oprești.")
        try:
            while True:
                r = parse(s.readline().decode(errors="ignore"))
                if r:
                    w.writerow(r)
                    n += 1
                    if n % 100 == 0:
                        print(n // 10, "secunde")
        except KeyboardInterrupt:
            print(f"Gata: {n // 10} secunde salvate.")


def train():
    X, y, groups = [], [], []
    files = sorted(glob.glob("data/*.csv"))
    for g, path in enumerate(files):
        label = os.path.basename(path).rsplit("_", 1)[0]
        with open(path) as f:
            rows = [parse(",".join(r)) for r in csv.reader(f)]
        rows = [r for r in rows if r]
        for i in range(0, len(rows) - WIN + 1, STEP):
            X.append(features(rows[i:i + WIN]))
            y.append(label)
            groups.append(g)
    if len(set(y)) < 2:
        sys.exit("Trebuie date pentru cel puțin 2 etichete în data/ (de ex. normal și tub_indoit).")
    model = RandomForestClassifier(n_estimators=150, random_state=0)
    if len(files) >= 3:        # testăm pe înregistrări pe care modelul nu le-a văzut
        sc = cross_val_score(model, X, y, groups=groups, cv=GroupKFold(min(5, len(files))))
        print(f"Precizie estimată: {sc.mean():.0%} (pe înregistrări nevăzute)")
    model.fit(X, y)
    counts = collections.Counter(y)
    print("Învățat din:", ", ".join(f"{k} ({v} ferestre)" for k, v in counts.items()))
    return model


state = {"row": None, "ml": "se încălzește", "mlc": 0.0}


def reader(s, model):
    win = collections.deque(maxlen=WIN)
    k, last_alarm, last_ml = 0, 0, "normal"
    while True:
        r = parse(s.readline().decode(errors="ignore"))
        if not r:
            continue
        state["row"] = r
        win.append(r)
        k += 1
        a = int(r[6])
        if a != last_alarm and a >= 2:        # alarmele vin de la Uno: pragurile fixe
            notify("ALARMA: " + ALARMS[a], "Dispozitivul a reactionat. Verificati perfuzia.")
        last_alarm = a
        if len(win) == WIN and k % STEP == 0:
            p = model.predict_proba([features(win)])[0]
            i = int(p.argmax())
            state["ml"], state["mlc"] = str(model.classes_[i]), float(p[i])
            if state["ml"] != "normal" and p[i] > 0.7 and state["ml"] != last_ml:
                notify("Atentie: posibil " + state["ml"], "AI-ul doar avertizeaza; nu a oprit nimic.")
            last_ml = state["ml"] if p[i] > 0.7 else last_ml
            print(f"{time.strftime('%H:%M:%S')}  AI: {state['ml']} ({p[i]:.0%})   Uno: {ALARMS[a]}")


def message():
    r = state["row"]
    if r is None:
        return None
    dpm, ml, fw, air, pos, tgt, a, leak, tS, tE = r
    num = lambda v: None if v != v else round(v, 2)   # NaN → null
    return json.dumps({"dpm": dpm, "mlh": dpm * 60 / DROPS_PER_ML, "flowW": fw, "w": ml, "air": air,
                       "tS": num(tS), "tR": num(tE), "z": 0, "zB": 0, "ang": pos * 0.9,
                       "alarm": ALARMS[int(a)], "target": tgt, "ml": state["ml"],
                       "mlc": state["mlc"], "sim": False})


async def serve(s):
    clients = set()

    async def handler(ws, path=None):
        clients.add(ws)
        try:
            async for m in ws:                # aceleași comenzi ca la ESP32
                if m.startswith("target:"):
                    s.write(f"T{float(m[7:]):.0f}\n".encode())
                elif m == "ack":
                    s.write(b"A\n")
        finally:
            clients.discard(ws)

    async with websockets.serve(handler, "0.0.0.0", 8081):
        print('Dashboard: ESP_IP = "localhost", port 8081 (ca la simulator, secțiunea 10.1)')
        while True:
            msg = message()
            for c in list(clients):
                try:
                    await c.send(msg) if msg else None
                except Exception:
                    clients.discard(c)
            await asyncio.sleep(0.5)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__ or "Vezi primele rânduri din fișier.")
    port, mode = sys.argv[1], sys.argv[2]
    if mode == "collect":
        collect(port, sys.argv[3] if len(sys.argv) > 3 else "normal")
    else:
        model = train()
        ser = serial.Serial(port, 115200, timeout=1)
        print("Aștept Uno-ul (repornește la conectare, ~10 s)...")
        threading.Thread(target=reader, args=(ser, model), daemon=True).start()
        asyncio.run(serve(ser))

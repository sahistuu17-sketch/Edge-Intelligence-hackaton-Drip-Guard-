# laptop_ai.py — AI-ul DripGuard v3 pe laptop (Plan B) + antrenarea modelului pentru ESP32.
# v3 (5 dec seara, după feedbackul chirurgului): fără temperatură. AI-ul urmărește DEBITUL și CLEMA și recunoaște
# din timp: branula se înfundă, tub îndoit, punga coborâtă, pacient mișcat. Doar avertizează, nu mișcă clema.
# Cu ESP32: folosiți portul ESP32-ului (el retrimite linia Uno-ului). Fără ESP32: portul Uno-ului.
# Folosire:
#   python laptop_ai.py COM3 collect normal    (strânge date cu eticheta „normal”; Ctrl+C la final)
#   python laptop_ai.py COM3 run               (învață din data/ și pornește dashboard-ul pe localhost:8081)
#   python laptop_ai.py evaluate               (învață din data/, testează cinstit pe data/test/)
#   python laptop_ai.py export                 (modelul din data/ -> firmware/esp32/dripguard_bridge/dg_model.h)
#   python laptop_ai.py demo-model             (model DE PROBĂ din date sintetice -> dg_model.h; doar ca să compileze)
# Etichete: normal, branula_se_infunda, tub_indoit, punga_coborata, pacient_miscat
# Pe Mac portul arată ca /dev/cu.usbmodem1101, pe Linux /dev/ttyACM0.
import asyncio, collections, csv, glob, json, os, sys, threading, time, urllib.request
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold, cross_val_score
HERE = os.path.dirname(os.path.abspath(__file__))

# Protocol v3, aceeași ordine ca în firmware/uno/dripguard_uno_kit
COLS = ["dose", "left", "mlh", "target", "pos", "alarm", "air", "given", "plan", "since"]
ALARMS = ["OK", "PUNGA ~GOALA", "DEBIT MIC:RIDICA", "DOZA TERMINATA", "AER IN TUB!", "PUNGA GOALA!",
          "PERFUZIE OPRITA", "CURGERE LIBERA"]
LABELS = ["normal", "branula_se_infunda", "tub_indoit", "punga_coborata", "pacient_miscat"]
DROPS_PER_ML, EMPTY_ML, RAISE_WARN_MIN = 20, 15, 15
WIN, STEP = 200, 20          # fereastră de 20 s (10 rânduri pe secundă), o predicție la 2 s
NTFY = os.environ.get("NTFY_TOPIC", "")   # setați-l în terminal, nu în cod, ca să nu ajungă pe GitHub


def parse(line):
    p = line.strip().split(",")
    if len(p) != len(COLS):
        return None
    try:
        return [float(x) for x in p]
    except ValueError:
        return None


def features(win):
    """IDENTIC cu mlFeatures() din firmware/esp32/dripguard_bridge/dg_features.h."""
    a = np.array(win, dtype=float)
    rel = a[:, 2] / np.maximum(a[:, 3], 1)     # debit / țintă: 1.0 = exact
    f = []
    for c in (rel, a[:, 4], a[:, 9]):          # debit relativ, poziția clemei, secunde fără picătură
        f += [c.mean(), c.std(), c.min(), c.max(), c[-20:].mean() - c[:20].mean()]
    f.append(a[-1, 8] - a[-1, 7])              # ml rămași în urmă față de plan
    return f


N_FEAT = 16


# ---------- date sintetice, DOAR pentru modelul de probă (nu pentru cifrele din pitch) ----------
def synth(label, seconds=60, target=100.0, seed=0):
    rng = np.random.default_rng(seed)
    n = int(seconds * 10)
    rows, given, plan, pos, since = [], 0.0, 0.0, 50.0 + rng.normal(0, 8), 0.0
    t_ev = rng.uniform(5, 15)                  # când începe problema, în secunde
    for i in range(n):
        t = i / 10
        rel = 1 + rng.normal(0, 0.03)
        dpos = rng.normal(0, 0.3)
        if label == "branula_se_infunda" and t > t_ev:      # debitul scade încet, clema se tot deschide
            k = min(1.0, (t - t_ev) / 30)
            rel -= 0.45 * k + rng.normal(0, 0.03)
            dpos -= 0.12
        elif label == "tub_indoit" and t > t_ev:            # neregulat, sacadat
            rel *= 0.55 + 0.4 * np.sin(t * rng.uniform(0.6, 1.2)) ** 2 + rng.normal(0, 0.08)
            dpos += rng.normal(0, 1.5)
        elif label == "punga_coborata" and t > t_ev:        # treaptă în jos, apoi PID-ul recuperează
            rel -= 0.35 * np.exp(-(t - t_ev) / 8)
            dpos -= 0.6 * np.exp(-(t - t_ev) / 8)
        elif label == "pacient_miscat" and t > t_ev:        # salturi scurte în sus/jos
            if (int(t * 2) % 5) == 0:
                rel += rng.choice([-0.4, 0.4]) + rng.normal(0, 0.05)
        rel = max(0.0, rel)
        pos = float(np.clip(pos + dpos, 0, 100))
        mlh = target * rel
        interval = 60 / max(mlh * DROPS_PER_ML / 60, 0.3)
        since = since + 0.1 if since + 0.1 < interval else 0.0
        given += mlh / 36000
        plan += target / 36000
        rows.append([0, 250 - given, mlh, target, round(pos), 0, abs(rng.normal(0, 5)), given, plan, round(since, 1)])
    return rows


def windows(rows):
    return [features(rows[i:i + WIN]) for i in range(0, len(rows) - WIN + 1, STEP)]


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
    import serial
    if label not in LABELS:
        print(f"Atenție: „{label}” nu e în {LABELS}. Merge, dar verificați scrierea.")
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


def load(pattern):
    X, y, groups = [], [], []
    files = sorted(glob.glob(pattern))
    for g, path in enumerate(files):
        label = os.path.basename(path).rsplit("_", 1)[0]
        with open(path) as f:
            rows = [parse(",".join(r)) for r in csv.reader(f)]
        rows = [r for r in rows if r]
        for fv in windows(rows):
            X.append(fv); y.append(label); groups.append(g)
    return X, y, groups, files


def new_model():
    # Mic intenționat: exact același model rulează și pe ESP32 (export), deci laptopul și cipul dau același răspuns.
    return RandomForestClassifier(n_estimators=10, max_depth=6, random_state=0)


def train():
    X, y, groups, files = load("data/*.csv")
    if len(set(y)) < 2:
        sys.exit("Trebuie date pentru cel puțin 2 etichete în data/ (de ex. normal și branula_se_infunda).")
    model = new_model()
    if len(files) >= 3:        # testăm pe înregistrări pe care modelul nu le-a văzut
        sc = cross_val_score(model, X, y, groups=groups, cv=GroupKFold(min(5, len(files))))
        print(f"Precizie estimată: {sc.mean():.0%} (pe înregistrări nevăzute)")
    model.fit(X, y)
    print("Învățat din:", ", ".join(f"{k} ({v} ferestre)" for k, v in collections.Counter(y).items()))
    return model


def train_demo():
    X, y = [], []
    for k, lab in enumerate(LABELS):
        for rep in range(8):
            tgt = [60, 100, 150, 200][rep % 4]
            fv = windows(synth(lab, 45, tgt, seed=100 * k + rep))
            if lab != "normal":
                fv = fv[len(fv) // 3:]          # ferestrele de la început sunt încă „normale”
            X += fv; y += [lab] * len(fv)
    model = new_model().fit(X, y)
    print("Model DE PROBĂ din date sintetice:", dict(collections.Counter(y)))
    return model


def evaluate():
    model = train()
    X, y, _, files = load("data/test/*.csv")
    if not files:
        sys.exit("Puneți câte o înregistrare din fiecare clasă în data/test/ (nefolosite la antrenare).")
    pred = model.predict(X)
    ok = sum(p == t for p, t in zip(pred, y))
    print(f"\nACURATEȚE PE SETUL DE TEST: {ok}/{len(y)} ferestre = {ok / len(y):.0%}  (cifra pentru pitch)")
    for lab in sorted(set(y)):
        idx = [i for i, t in enumerate(y) if t == lab]
        print(f"  {lab:20s} {sum(pred[i] == lab for i in idx)}/{len(idx)}")


def export(model, path=None, demo=False):
    """Scrie pădurea de arbori ca tabele C. Fără biblioteci externe, ca să meargă pe orice laptop."""
    path = path or os.path.join(HERE, "..", "firmware", "esp32", "dripguard_bridge", "dg_model.h")
    classes = [str(c) for c in model.classes_]
    trees = [e.tree_ for e in model.estimators_]
    L = []
    if demo:
        L += ["// ATENȚIE: MODEL DE PROBĂ, antrenat pe date sintetice (laptop_ai.py demo-model), ca să compileze",
              "// și să puteți testa fluxul. Înlocuiți-l: strângeți date reale pe stand, apoi python ml/laptop_ai.py export."]
    L += ["// Generat de ml/laptop_ai.py. Nu-l editați de mână: antrenați din nou și exportați.",
          f"// {len(trees)} arbori, {len(classes)} clase, {N_FEAT} caracteristici (aceeași ordine ca features() din laptop_ai.py).",
          "#pragma once", f"#define ML_N_CLASSES {len(classes)}", f"#define ML_N_FEAT {N_FEAT}",
          "const char* const ML_CLASSES[ML_N_CLASSES] = {" + ", ".join(f'"{c}"' for c in classes) + "};",
          "struct MlNode { int16_t left, right, feat; float thr; };"]
    for k, t in enumerate(trees):
        nodes = ", ".join(f"{{{t.children_left[i]}, {t.children_right[i]}, {t.feature[i]}, {float(np.float32(t.threshold[i])):.9g}}}"
                          for i in range(t.node_count))
        L.append(f"const MlNode ML_T{k}[] = {{{nodes}}};")
        prob = []
        for i in range(t.node_count):
            v = t.value[i][0]
            v = v / v.sum() if v.sum() else v
            prob.append("{" + ", ".join(f"{x:.4f}f" for x in v) + "}")
        L.append(f"const float ML_P{k}[][ML_N_CLASSES] = {{{', '.join(prob)}}};")
    L.append(f"#define ML_N_TREES {len(trees)}")
    L.append("const MlNode* const ML_TREES[ML_N_TREES] = {" + ", ".join(f"ML_T{k}" for k in range(len(trees))) + "};")
    L.append("const float (* const ML_PROBS[ML_N_TREES])[ML_N_CLASSES] = {" + ", ".join(f"ML_P{k}" for k in range(len(trees))) + "};")
    L.append("""
// Ca predict_proba din scikit-learn: media probabilităților din frunzele tuturor arborilor.
inline int mlPredict(const float* x, float* conf) {
  float p[ML_N_CLASSES] = {0};
  for (int k = 0; k < ML_N_TREES; k++) {
    int n = 0;
    while (ML_TREES[k][n].left >= 0) n = (x[ML_TREES[k][n].feat] <= ML_TREES[k][n].thr) ? ML_TREES[k][n].left : ML_TREES[k][n].right;
    for (int c = 0; c < ML_N_CLASSES; c++) p[c] += ML_PROBS[k][n][c];
  }
  int best = 0;
  for (int c = 1; c < ML_N_CLASSES; c++) if (p[c] > p[best]) best = c;
  *conf = p[best] / ML_N_TREES;
  return best;
}""")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"Model scris în {os.path.normpath(path)} ({os.path.getsize(path) // 1024} KB). Urcați din nou dripguard_bridge pe ESP32.")


# ---------- rulare live (Plan B): aceleași predicții ca pe ESP32 ----------
state = {"row": None, "ml": "se încălzește", "mlc": 0.0, "raiseIn": None}


def raise_in(pos_hist):
    """Minute până la clemă complet deschisă, din dreapta prin pozițiile din ultimele 5 min (ca updateRaise())."""
    if len(pos_hist) < 6:
        return None
    y = np.array(pos_hist, dtype=float)
    x = np.arange(len(y)) * 10 / 60
    slope = np.polyfit(x, y, 1)[0]
    if slope < -0.3:
        m = y[-1] / -slope
        return round(m, 1) if m < 60 else None
    return None


def reader(s, model):
    win = collections.deque(maxlen=WIN)
    pos_hist = collections.deque(maxlen=30)
    k, last_alarm, last_ml, warned = 0, 0, "normal", False
    while True:
        r = parse(s.readline().decode(errors="ignore"))
        if not r:
            continue
        state["row"] = r
        win.append(r)
        k += 1
        a = int(r[5])
        if a != last_alarm and a >= 2:        # alarmele vin de la Uno: pragurile fixe
            notify("ALARMA: " + ALARMS[a], "Dispozitivul a reactionat local. Verificati perfuzia.")
        last_alarm = a
        if k % 100 == 0:                      # la 10 s
            pos_hist.append(r[4])
            ri = raise_in(pos_hist) if a < 3 else None
            state["raiseIn"] = ri
            if ri is not None and ri < RAISE_WARN_MIN and not warned:
                notify("DripGuard: ridicati punga", f"In ~{ri:.0f} min clema nu mai poate tine debitul.")
                warned = True
            if ri is None or ri > 2 * RAISE_WARN_MIN:
                warned = False
        if len(win) == WIN and k % STEP == 0:
            p = model.predict_proba([features(win)])[0]
            i = int(p.argmax())
            state["ml"], state["mlc"] = str(model.classes_[i]), float(p[i])
            if state["ml"] != "normal" and p[i] >= 0.7 and state["ml"] != last_ml:
                notify("Atentie: posibil " + state["ml"], "AI-ul doar avertizeaza; nu a oprit nimic.")
            last_ml = state["ml"] if p[i] >= 0.7 else last_ml
            print(f"{time.strftime('%H:%M:%S')}  {r[2]:5.0f}/{r[3]:.0f} ml/h  clemă {r[4]:.0f}%  "
                  f"AI: {state['ml']} ({p[i]:.0%})   Uno: {ALARMS[a]}")


def message():
    r = state["row"]
    if r is None:
        return None
    dose, left, mlh, tgt, pos, a, air, given, plan, since = r
    eta_bag = round((left - EMPTY_ML) / mlh * 60, 1) if mlh > 5 else None
    eta_dose = round(max(0, dose - given) / mlh * 60, 1) if dose > 0 and mlh > 5 else None
    acc = round((given - plan) / plan * 100, 1) if plan >= 5 else None
    return json.dumps({"dose": dose, "left": left, "mlh": mlh, "target": tgt, "pos": pos,
                       "alarm": ALARMS[int(a)] if 0 <= a < len(ALARMS) else "?", "air": air,
                       "given": given, "plan": plan, "since": since, "acc": acc, "etaBag": eta_bag,
                       "etaDose": eta_dose, "raiseIn": state["raiseIn"], "ml": state["ml"],
                       "mlc": state["mlc"], "sim": False})


async def serve(s):
    import websockets
    clients = set()

    async def handler(ws, path=None):
        clients.add(ws)
        try:
            async for m in ws:                # aceleași comenzi ca la ESP32
                if m.startswith("target:"):
                    s.write(f"T{float(m[7:]):.0f}\n".encode())
                elif m.startswith("dose:"):
                    s.write(f"D{m[5:]}\n".encode())
                elif m == "ack":
                    s.write(b"A\n")
        finally:
            clients.discard(ws)

    async with websockets.serve(handler, "0.0.0.0", 8081):
        print("Dashboard: deschideți dashboard/index.html?ip=localhost:8081")
        while True:
            msg = message()
            for c in list(clients):
                try:
                    await c.send(msg) if msg else None
                except Exception:
                    clients.discard(c)
            await asyncio.sleep(0.5)


if __name__ == "__main__":
    os.chdir(HERE)                          # data/ e mereu lângă script, de oriunde îl porniți
    if len(sys.argv) == 2 and sys.argv[1] == "evaluate":
        evaluate(); sys.exit()
    if len(sys.argv) == 2 and sys.argv[1] == "export":
        export(train()); sys.exit()
    if len(sys.argv) == 2 and sys.argv[1] == "demo-model":
        export(train_demo(), demo=True); sys.exit()
    if len(sys.argv) < 3:
        sys.exit("Folosire: python laptop_ai.py COM3 collect normal | COM3 run | evaluate | export | demo-model")
    port, mode = sys.argv[1], sys.argv[2]
    if mode == "collect":
        collect(port, sys.argv[3] if len(sys.argv) > 3 else "normal")
    else:
        import serial
        model = train() if glob.glob("data/*.csv") else train_demo()
        ser = serial.Serial(port, 115200, timeout=1)
        print("Aștept placa (Uno repornește la conectare, ~10 s)...")
        threading.Thread(target=reader, args=(ser, model), daemon=True).start()
        asyncio.run(serve(ser))

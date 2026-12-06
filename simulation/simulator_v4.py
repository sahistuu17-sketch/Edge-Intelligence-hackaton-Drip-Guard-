#!/usr/bin/env python3
"""DripGuard v4: simulator fără hardware, cu clema printată cu came pe motorul pas cu pas 28BYJ-48.

Față de simulator.py (v3, servo): clema e acum o camă pe un 28BYJ-48 + ULN2003. Poziția e în pași
(0 = deschis, STEPS_CLOSED ≈ 1800 = nu mai picură), motorul face 1 pas la 3 ms, iar reductorul ține
cama pe loc fără curent. Totul merge pe un powerbank; dacă se descarcă, clema rămâne unde era, iar
asistenta poate trece pe rola clasică (modul analogic). Protocolul serial și JSON-ul rămân v3.

Imită perechea Uno + ESP32: aceeași logică de siguranță și același PID ca
firmware/uno/dripguard_uno_kit (v3), aceleași predicții și același JSON pe
WebSocket ca firmware/esp32/dripguard_bridge. Dashboard-ul nu vede diferența.

Pornire:
    pip install websockets
    python simulator_v4.py                       # WebSocket pe ws://localhost:8081
    python simulator_v4.py --speed 10            # de 10 ori mai repede (o pungă de 2 h în 12 min)
Apoi deschideți dashboard/index.html?ip=localhost:8081&sim=1

Evenimente (scrise în terminal + Enter, sau din butoanele „Simulare” ale dashboard-ului):
    occl     branula se înfundă încet  -> clema se deschide, AI: branula_se_infunda, apoi PERFUZIE OPRITA
    stop     picurarea se oprește brusc -> PERFUZIE OPRITA după 15 s
    kink     tub îndoit / strivit        -> debit neregulat, DEBIT MIC:RIDICA
    lower    punga coborâtă 30 cm        -> PID-ul recuperează debitul, AI: punga_coborata
    raise    punga ridicată 30 cm        -> PID-ul închide clema
    move     pacientul se mișcă 2 minute -> AI: pacient_miscat
    air      aer în tub                  -> clema se închide instant
    empty    derulează rapid până la 45 ml rămași în pungă
    fast     tubul iese din clemă        -> CURGERE LIBERA
    batt     powerbank-ul se descarcă: avertizare, se oprește în ~5 min; clema rămâne pe loc
    roller   mod manual (doar când e oprit): tubul scos din clema cu motor, debitul pe rola clasică
    power    powerbank încărcat: repornire ca setup() (clema la 50 %, numărătoarea de la zero)
    reset    pungă nouă, totul normal
    ack      confirmă alarma (ca joystick-ul apăsat); cine confirmă a rezolvat cauza
    target:120        țintă 120 ml/h (20–250)
    dose:100,60       doză: 100 ml în 60 de minute; dose:0,0 = înapoi la debit continuu

Alte moduri:
    python simulator_v4.py --serial                     # scrie și linia serială v3 a Uno-ului, 10/s
    python simulator_v4.py --csv occl.csv --event occl --seconds 600
        # date sintetice: coloanele protocolului v3 + timestamp + eticheta corectă

Eticheta AI din simulator vine din reguli pe aceleași caracteristici (rezistența
liniei, panta, salturile, oscilația), nu din modelul antrenat. Spuneți asta clar
dacă arătați simulatorul juriului. Nu folosiți acuratețea pe date sintetice în
pitch: cifrele din pitch vin din datele măsurate pe banc.
"""

import argparse
import asyncio
import csv
import json
import math
import random
import sys

# ---- aceleași constante ca dripguard_uno_kit.ino (v3) ----
DROPS_PER_ML = 20.0
BAG_ML = 250.0
START_POS = 50
EMPTY_ML, LOW_ML = 15.0, 40.0
STOP_MIN_S, LOWFLOW_S, CATCHUP_MIN = 15.0, 60.0, 10.0
KP, KI = 0.4, 0.03          # pentru camă (cu 0.8 / 0.05 debitul oscilează ±6 ml/h)
STEPS_CLOSED = 1800         # pași de la „deschis” la „nu mai picură” (calibrați cu tests/test_stepper)
STEP_RATE = 333             # pași pe secundă (STEP_US 3000)
CAM_DEAD = 0.2              # primii 20 % din cursă camera nu atinge tubul
R_CAM = 0.12
PB_MAH, I_IDLE, I_MOVE, BATT_LOW = 6000.0, 190.0, 240.0, 15.0   # powerbank 10000 mAh ≈ 6000 mAh utili la 5 V
AIR_THR = 100

ALARMS = ["OK", "PUNGA ~GOALA", "DEBIT MIC:RIDICA", "DOZA TERMINATA", "AER IN TUB!",
          "PUNGA GOALA!", "PERFUZIE OPRITA", "CURGERE LIBERA"]
OK, BAG_LOW, LOW_FLOW, DOSE_DONE, AIR, EMPTY, STOPPED, FREE_FLOW = range(8)
CLASSES = ["normal", "branula_se_infunda", "tub_indoit", "punga_coborata", "pacient_miscat"]

# ---- modelul fizic (simplificat) ----
H0 = 80.0      # cm: punga deasupra brațului
R_FIX = 0.15   # rezistența tubului + branulei: tub complet deschis ~600 ml/h
R_A = 0.25     # cât strânge clema: la 50 % închisă ~100 ml/h
DT = 0.1       # pas de simulare: 10 Hz, ca bucla Uno-ului

EVENTS = ["occl", "stop", "kink", "lower", "raise", "move", "air", "empty", "fast", "batt", "roller", "power"]
# eticheta „adevărată” pentru CSV
TRUE_LABEL = {"none": "normal", "occl": "branula_se_infunda", "stop": "tub_indoit", "kink": "tub_indoit",
              "lower": "punga_coborata", "raise": "punga_coborata", "move": "pacient_miscat",
              "air": "normal", "empty": "normal", "fast": "normal",
              "batt": "normal", "roller": "normal", "power": "normal"}


def r_cam(step):
    """Cama: primii CAM_DEAD din cursă nu ating tubul, apoi strânge tot mai tare (neliniar)."""
    s = step / STEPS_CLOSED
    if s <= CAM_DEAD:
        return 0.0
    o = 1 - min(1.0, (s - CAM_DEAD) / (1 - CAM_DEAD))
    return 1e9 if o < 0.01 else R_CAM * (1 / o ** 3 - 1)


def pos_for(r):
    """Poziția rolei clasice (%) care dă rezistența r."""
    return 0.0 if r <= 0 else 100 * (1 - 1 / math.sqrt(r / R_A + 1))


def r_clamp(pos):
    o = max(0.0, 1 - pos / 100)
    return 1e9 if o < 0.004 else R_A * (1 / (o * o) - 1)


def mean(a):
    return sum(a) / len(a) if a else 0.0


def fit(pts):
    """Panta dreptei celor mai mici pătrate prin (x, y)."""
    if len(pts) < 5:
        return 0.0
    mx, my = mean([p[0] for p in pts]), mean([p[1] for p in pts])
    a = sum((x - mx) * (y - my) for x, y in pts)
    b = sum((x - mx) ** 2 for x, _ in pts)
    return a / b if b else 0.0


class Line:
    """O perfuzie: punga, tubul, clema și numărătoarea de picături."""

    def __init__(self, target):
        self.vol = BAG_ML
        self.q = 0.0
        self.acc = 0.0
        self.drops = 0
        self.drops_at_start = 0
        self.last_drop = -1.0
        self.interval = 0.0
        self.pos = START_POS                   # % închis, întreg (ce trimite Uno pe serial)
        self.pos_f = float(START_POS)          # cu zecimale: 1 % = 18 pași e prea grosier pentru camă
        self.step = round(START_POS * STEPS_CLOSED / 100)
        self.moving = False
        self.roller = 0.0                      # rola clasică de rezervă (0 = complet deschisă)
        self.hand = False                      # mod manual: tubul scos din clema cu motor
        self.free_since = -1.0
        self.integ = 0.0
        self.good_pos = float(START_POS)
        self.alarm = OK
        self.latched = False
        self.plan = 0.0
        self.given = 0.0
        self.left = BAG_ML
        self.dpm = 0.0
        self.low_since = -1.0
        self.back_since = -1.0
        self.dose = 0.0
        self.target = target
        self.air = 0.0


class Device:
    def __init__(self, target=125.0, verbose=True):
        self.verbose = verbose
        self.t = 0.0
        self.L = Line(target)
        self.ev = dict(occl=0.0, occl_on=False, stop=False, kink=False, lower=0.0,
                       move_until=-1.0, air=False, fast=False)
        self.event = "none"
        self.ffwd = False
        self.next_pid = 2.0
        self.next_ai = 1.0
        # ESP32: istoric, linia de bază, clasa curentă
        self.hist = []
        self.base = None
        self.cls, self.conf, self.cls_since = "normal", 0.0, 0.0
        self.cand, self.cand_n = None, 0
        self.step_at, self.last_drop_ok = None, None
        self.eta_bag = self.eta_dose = self.raise_in = self.acc = None
        self.batt, self.on, self.warned, self.ma = 100.0, True, False, I_IDLE
        self.ai_t0, self.off_drops, self.ack_t = 0.0, 0, -1e9

    def log(self, msg):
        if self.verbose:
            print(f"[{self.t / 60:6.1f} min] {msg}", file=sys.stderr)

    # ---------- fizica ----------
    def head(self):
        h = H0 - self.ev["lower"] + 10 * self.L.vol / BAG_ML
        if self.t < self.ev["move_until"]:
            k = self.t - self.ev["move_until"] + 120
            h += -16 * (1 + math.sin(k * 0.45)) * (0.7 + 0.3 * math.sin(k * 0.13))
        return h

    def q_static(self):
        L, e = self.L, self.ev
        if L.vol <= 0.05 or e["stop"]:
            return 0.0
        creep = 1 + 0.25 * (1 - math.exp(-self.t / 1800))      # tubul cedează încet sub camă / rolă
        rc = 0.0 if (e["fast"] or L.hand) else r_cam(L.step) * creep
        rc += r_clamp(L.roller) * creep
        r = R_FIX + rc
        if e["occl_on"]:
            if e["occl"] >= 1:
                return 0.0
            r += R_FIX * (math.exp(5 * e["occl"]) - 1)
        if e["kink"]:
            r += 1.3 * (1 + 0.35 * math.sin(self.t * 1.3))
        h = self.head()
        return h / r if h > 0 else 0.0

    def physics(self):
        L = self.L
        qs = self.q_static()
        L.q += (qs - L.q) * min(1.0, DT / 3)
        if qs == 0 and L.q < 0.5:
            L.q = 0.0
        L.acc += L.q / 3600 * DROPS_PER_ML * DT
        while L.acc >= 1:
            L.acc -= 1
            t = self.t - L.acc / (L.q / 3600 * DROPS_PER_ML or 1)
            if L.last_drop >= 0:
                iv = t - L.last_drop
                L.interval = iv if L.interval == 0 else 0.7 * L.interval + 0.3 * iv
            L.last_drop = t
            L.drops += 1
            L.vol = max(0.0, L.vol - 1 / DROPS_PER_ML)
        L.air = 380 + random.random() * 60 if self.ev["air"] else random.random() * 18

    # ---------- ce face Uno (aceeași ordine ca dripguard_uno_kit.ino) ----------
    def since_drop(self):
        L = self.L
        return min(self.t - L.last_drop, 999.0) if L.last_drop >= 0 else 0.0

    def drops_per_min(self):
        L = self.L
        if L.last_drop < 0:
            return 0.0
        iv = max(L.interval, self.t - L.last_drop)
        return 60 / iv if iv > 0 else 0.0

    def target_dpm(self):
        return self.L.target * DROPS_PER_ML / 60

    def stop_after_s(self):
        return max(STOP_MIN_S, 4 * 60 / self.target_dpm())

    def set_alarm(self, a, close):
        L = self.L
        if a == L.alarm:
            return
        L.alarm = a
        if close:
            L.pos, L.pos_f = 100, 100.0                # motorul ajunge acolo în 2–3 s
            L.latched = True
        if a != OK:
            self.log(f"ALARMĂ: {ALARMS[a]}" + (" (clema închisă)" if close else ""))

    def check_safety(self):
        L = self.L
        if L.latched:
            return
        since, mlh = self.since_drop(), L.dpm * 60 / DROPS_PER_ML
        if L.pos <= 2 and mlh < 0.8 * L.target:
            if L.low_since < 0:
                L.low_since = self.t
        else:
            L.low_since = -1
        # PERFUZIE OPRITA rămâne până revin picăturile (5 s la cel puțin jumătate din țintă)
        if since < 2 * 60 / self.target_dpm() and L.dpm > 0.5 * self.target_dpm():
            if L.back_since < 0:
                L.back_since = self.t
        else:
            L.back_since = -1
        back = L.back_since >= 0 and self.t - L.back_since > 5
        if L.pos >= 95 and L.dpm > 1.5 * self.target_dpm() and L.drops - L.drops_at_start >= 5:
            if L.free_since < 0:
                L.free_since = self.t
        else:
            L.free_since = -1.0
        if L.air > AIR_THR:
            self.set_alarm(AIR, True)
        elif L.left < EMPTY_ML:
            self.set_alarm(EMPTY, True)
        elif L.dose > 0 and L.given >= L.dose:
            self.set_alarm(DOSE_DONE, True)
        elif L.alarm == STOPPED and not back:
            pass                                     # ține alarma
        elif (L.last_drop >= 0 and L.pos < 95 and since > self.stop_after_s()
              and self.t - self.ack_t > self.stop_after_s()):
            self.set_alarm(STOPPED, False)
        elif L.free_since >= 0 and self.t - L.free_since > 5:
            self.set_alarm(FREE_FLOW, False)
        elif L.low_since >= 0 and self.t - L.low_since > LOWFLOW_S:
            self.set_alarm(LOW_FLOW, False)
        elif L.left < LOW_ML:
            self.set_alarm(BAG_LOW, False)
        else:
            self.set_alarm(OK, False)

    def pid_step(self, dt):
        L = self.L
        if self.since_drop() > 3 * 60 / self.target_dpm():   # anti-bolus: nu curge, nu deschidem la nesfârșit
            if L.pos >= 95 and L.good_pos < 95:              # dar nu rămâne închisă pe tăcute
                L.integ = (L.good_pos - START_POS) / KI
                L.pos_f, L.pos = L.good_pos, int(round(L.good_pos))
            return
        catch = max(-0.2 * L.target, min(0.2 * L.target, (L.plan - L.given) * 60 / CATCHUP_MIN))
        if L.dose > 0 and L.given >= L.dose - 1:
            catch = 0
        target = (L.target + catch) * DROPS_PER_ML / 60
        err = L.dpm - target
        if abs(err) < 0.1 * target:
            L.good_pos = 0.9 * L.good_pos + 0.1 * L.pos_f
        if abs(err) < 1:
            return
        i_max = 100 / KI
        sat_c, sat_o = L.pos >= 100 and err > 0, L.pos <= 0 and err < 0
        if not sat_c and not sat_o:
            L.integ = max(-i_max, min(i_max, L.integ + err * dt))
        L.pos_f = max(0.0, min(100.0, START_POS + KP * err + KI * L.integ))
        L.pos = int(round(L.pos_f))

    def step(self):
        L, e = self.L, self.ev
        self.t += DT
        if e["occl_on"] and e["occl"] < 1.15:
            e["occl"] += DT / 300                    # se înfundă în ~5 minute
        self.physics()
        if not self.on:                              # fără curent: nimic nu numără, cama stă pe loc
            self.next_pid, self.next_ai = self.t + 2, self.t + 1
            return
        goal = round(L.pos_f * STEPS_CLOSED / 100)   # motorul: 1 pas la 3 ms spre poziția cerută
        mv = min(abs(goal - L.step), round(STEP_RATE * DT))
        L.step += mv if goal > L.step else -mv
        L.moving = mv > 0
        self.ma = I_IDLE + (I_MOVE if L.moving else 0)
        self.batt = max(0.0, self.batt - self.ma * DT / 3600 / PB_MAH * 100)
        if self.batt <= BATT_LOW and not self.warned:
            self.warned = True
            self.log(f"powerbank aproape gol: mai ține ~{self.batt / 100 * PB_MAH / I_IDLE * 60:.0f} min (ESP32 trimite pe telefon)")
        if self.batt <= 0:
            self.on, L.moving = False, False
            self.off_drops = L.drops
            self.log(f"OPRIT: baterie goală. Clema rămâne la pasul {L.step}; perfuzia curge necontrolat")
            return
        L.given = (L.drops - L.drops_at_start) / DROPS_PER_ML
        L.left = BAG_ML - L.drops / DROPS_PER_ML
        if not L.latched and L.drops > 0:
            L.plan += L.target * DT / 3600
        if L.dose > 0:
            L.plan = min(L.plan, L.dose)
        L.dpm = self.drops_per_min()
        self.check_safety()
        if self.t >= self.next_pid:
            self.next_pid += 2
            if not L.latched:
                self.pid_step(2.0)
        if self.t >= self.next_ai:
            self.next_ai += 1
            self.ai_tick()
        if self.ffwd and L.left < 45:
            self.ffwd = False

    # ---------- ce face ESP32: predicții + AI ----------
    def win(self, G, a, b):
        v = [h[3] for h in G if self.t - a < h[0] <= self.t - b]
        return mean(v) if v else None

    def ai_tick(self):
        L, mlh = self.L, self.L.dpm * 60 / DROPS_PER_ML
        g = None if L.pos >= 99 else mlh * (R_FIX + r_cam(L.pos * STEPS_CLOSED / 100)) / 90   # „conductanța” liniei
        self.hist.append((self.t, mlh, L.pos, g))
        self.hist = [h for h in self.hist if h[0] >= self.t - 360]
        self.eta_bag = (L.left - EMPTY_ML) / mlh * 60 if L.left > EMPTY_ML and mlh > 1 and not L.latched else None
        self.eta_dose = max(0.0, (L.dose - L.given) / mlh * 60) if L.dose > 0 and mlh > 1 and not L.latched else None
        self.acc = (L.given - L.plan) / L.plan * 100 if L.plan >= 5 else None
        ph = [(h[0] / 60, h[2]) for h in self.hist if h[0] > self.t - 300]
        sl = fit(ph)
        self.raise_in = L.pos / -sl if len(ph) > 60 and sl < -0.4 and not L.latched and L.pos > 0 else None
        if self.raise_in is not None and self.raise_in > 60:
            self.raise_in = None
        if L.latched or L.alarm == FREE_FLOW or L.pos >= 90 or self.t - self.ai_t0 < 90:
            self.cand = None
            return
        G = [h for h in self.hist if h[3] is not None]
        if self.base is None:
            self.base = self.win(G, 60, 0)
            return

        def r(x):
            return None if x is None else x / self.base

        now = r(self.win(G, 10, 0))
        g5, g20 = r(self.win(G, 5, 0)), r(self.win(G, 25, 12))
        if g5 is not None and g20 is not None and abs(g5 - g20) > 0.22:
            self.step_at = self.t                    # salt brusc (punga mutată, tub strivit)
        stopped = self.since_drop() > max(8, 3 * 60 / self.target_dpm())
        if stopped and self.last_drop_ok is not None and self.t - self.last_drop_ok < 40 \
                and self.cls != "branula_se_infunda":
            self.step_at = self.t
        if not stopped:
            self.last_drop_ok = self.t
        no_step = self.step_at is None or self.t - self.step_at > 200
        a1, a2, a3, a4 = (r(self.win(G, 15, 0)), r(self.win(G, 45, 30)),
                          r(self.win(G, 75, 60)), r(self.win(G, 105, 90)))
        mono = None not in (a1, a2, a3, a4) and a1 < a2 - 0.02 and a2 < a3 - 0.02 and a3 < a4 - 0.02
        s180 = fit([(h[0] / 60, h[3] / self.base) for h in G if h[0] > self.t - 180])
        p60 = [(h[0] / 60, h[3] / self.base) for h in G if h[0] > self.t - 60]
        k60, m60, mx = fit(p60), mean([p[1] for p in p60]), mean([p[0] for p in p60])
        sd = math.sqrt(mean([(y - m60 - k60 * (x - mx)) ** 2 for x, y in p60])) / max(0.2, m60)
        zc, sg = 0, 0                                # de câte ori trece prin medie: mișcarea „tremură”
        for x, y in p60:
            e = y - m60 - k60 * (x - mx)
            if abs(e) > 0.03:
                s2 = 1 if e > 0 else -1
                if sg and s2 != sg:
                    zc += 1
                sg = s2
        held = abs(mlh - L.target) < 0.15 * L.target
        gradual = no_step and mono and s180 < -0.04

        cls, conf = "normal", 0.9
        if stopped or (not held and L.pos <= 5):
            if self.cls == "branula_se_infunda" or gradual:
                cls, conf = "branula_se_infunda", 0.9
            else:
                cls, conf = "tub_indoit", 0.74 if stopped else 0.82
        elif gradual and sd < 0.08 and now is not None and now < 0.88:
            cls, conf = "branula_se_infunda", min(0.96, 0.7 + (0.88 - now))
        elif sd > 0.08 and zc >= 5:
            cls, conf = "pacient_miscat", min(0.93, 0.62 + sd)
        elif not no_step and self.t - self.step_at > 20 and now is not None and now < 0.85:
            cls, conf = ("punga_coborata", 0.82) if held else ("tub_indoit", 0.8)

        if cls != self.cls:                          # clasa nouă: de 3 ori la rând
            if self.cand == cls:
                self.cand_n += 1
            else:
                self.cand, self.cand_n = cls, 1
            if self.cand_n >= (8 if cls == "pacient_miscat" else 3):   # mișcarea: 8 s la rând
                self.cls, self.cls_since, self.cand = cls, self.t, None
                if cls != "normal":
                    self.log(f"AI: {cls} ({conf:.0%})")
        else:
            self.cand = None
        self.conf = max(0.6, 0.95 - sd) if self.cls == "normal" else conf
        if self.cls == "punga_coborata" and self.t - self.cls_since > 120 and held:
            self.base = self.win(G, 30, 0) or self.base   # noua presiune devine „normală”
            self.cls, self.cls_since = "normal", self.t
            self.log("AI: presiune nouă învățată, clema a compensat")
        if self.cls == "normal" and sd < 0.06 and held:
            b = self.win(G, 20, 0)
            if b:
                self.base = 0.99 * self.base + 0.01 * b

    # ---------- comenzi ----------
    def ack(self):
        L = self.L
        if not self.on:
            return
        if L.alarm == EMPTY:                         # pungă nouă
            L.drops = L.drops_at_start = 0
            L.plan = L.given = 0.0
            L.vol, L.last_drop, L.interval = BAG_ML, -1.0, 0.0
        if L.alarm == DOSE_DONE:
            L.dose = 0
            self.reset_volume()
        # cine confirmă a rezolvat cauza: tubul îndreptat, branula schimbată, aerul scos
        self.ev.update(occl=0.0, occl_on=False, stop=False, kink=False, air=False, fast=False)
        self.ack_t = self.t
        L.latched = False
        L.alarm = 255
        self.set_alarm(OK, False)
        L.integ = (L.good_pos - START_POS) / KI
        L.pos_f = L.good_pos
        L.pos = int(round(L.good_pos))
        self.hist, self.cls, self.conf = [], "normal", 0.0
        self.log("alarmă confirmată")

    def power_on(self):
        """Ca setup(): din EEPROM revin pasul clemei, picăturile, planul și ținta („Reluare perfuzie”).
        Picăturile căzute cât a fost oprit nu au fost numărate."""
        L = self.L
        if self.on:
            return
        self.on, self.batt, self.warned = True, 100.0, False
        L.hand, L.roller = False, 0.0
        lost = (L.drops - self.off_drops) / DROPS_PER_ML
        L.drops = self.off_drops
        L.last_drop, L.interval, L.dpm = -1.0, 0.0, 0.0
        L.integ, L.good_pos = (L.pos_f - START_POS) / KI, L.pos_f
        if L.latched and DOSE_DONE <= L.alarm <= EMPTY:   # aer / pungă goală / doză: închisă până la ack
            L.pos, L.pos_f = 100, 100.0
        else:
            L.latched, L.alarm = False, OK
        L.low_since, L.back_since = -1.0, -1.0
        self.hist, self.base, self.cls, self.conf = [], None, "normal", 0.0
        self.ai_t0 = self.t
        self.log(f"repornit: reluare perfuzie din EEPROM; ~{lost:.0f} ml au curs nenumărați cât a fost oprit")

    def set_roller(self):
        L = self.L
        if self.on:
            self.log("modul manual e pentru când DripGuard e oprit")
            return
        self.ev.update(occl=0.0, occl_on=False, stop=False, kink=False, air=False, fast=False)
        creep = 1 + 0.25 * (1 - math.exp(-self.t / 1800))
        L.hand = True
        L.roller = pos_for(max(0.01, self.head() / L.target - R_FIX) / creep)
        self.log("mod manual: tubul scos din clema cu motor, debitul pe rola clasică")

    def reset_volume(self):
        L = self.L
        L.drops_at_start, L.plan, L.given = L.drops, 0.0, 0.0

    def set_target(self, v):
        L = self.L
        L.target = max(20.0, min(250.0, v))
        L.dose = 0
        self.reset_volume()

    def start_dose(self, ml, minutes):
        L = self.L
        if ml <= 0 or minutes <= 0:
            L.dose = 0
            return
        L.dose = ml
        L.target = max(20.0, min(250.0, ml * 60 / minutes))
        self.reset_volume()

    def set_event(self, ev):
        e = self.ev
        if ev == "occl":
            e["occl_on"], e["occl"] = True, 0.0
        elif ev == "stop":
            e["stop"] = True
        elif ev == "kink":
            e["kink"] = True
        elif ev == "lower":
            e["lower"] = min(60.0, e["lower"] + 30)
        elif ev == "raise":
            e["lower"] = max(-30.0, e["lower"] - 30)
        elif ev == "move":
            e["move_until"] = self.t + 120
        elif ev == "air":
            e["air"] = True
        elif ev == "fast":
            e["fast"] = True
        elif ev == "empty":
            self.ffwd = True
        elif ev == "batt":
            if self.on:
                self.batt, self.warned = min(self.batt, 0.25), False
        elif ev == "roller":
            self.set_roller()
        elif ev == "power":
            self.power_on()
        else:
            return False
        self.event = ev
        self.log(f"eveniment: {ev}")
        return True

    # ---------- ieșiri ----------
    def serial_line(self):
        """Linia Uno, protocol v3: doseMl,leftMl,mlh,target,pos,alarm,air,givenMl,planMl,sinceDrop"""
        L = self.L
        return (f"{L.dose:.2f},{L.left:.2f},{L.dpm * 60 / DROPS_PER_ML:.2f},{L.target:.2f},{L.pos},"
                f"{L.alarm},{L.air:.0f},{L.given:.2f},{L.plan:.2f},{self.since_drop():.1f}")

    def to_json(self):
        """Exact cheile din broadcast() al dripguard_bridge."""
        L = self.L

        def rnd(x, n=1):
            return None if x is None else round(x, n)

        return json.dumps({
            "dose": round(L.dose), "left": round(L.left, 1), "mlh": round(L.dpm * 60 / DROPS_PER_ML, 1),
            "target": round(L.target), "pos": L.pos, "alarm": ALARMS[L.alarm], "air": round(L.air),
            "given": round(L.given, 1), "plan": round(L.plan, 1), "since": round(self.since_drop(), 1),
            "acc": rnd(self.acc), "etaBag": rnd(self.eta_bag), "etaDose": rnd(self.eta_dose),
            "raiseIn": rnd(self.raise_in), "ml": self.cls, "mlc": round(self.conf, 2), "sim": True,
        })


def handle_command(dev, msg):
    msg = msg.strip()
    if not msg:
        return
    if msg.startswith("sim:"):
        msg = msg[4:]
    if msg.startswith("target:"):
        try:
            dev.set_target(float(msg[7:]))
        except ValueError:
            pass
    elif msg.startswith("dose:"):
        try:
            ml, minutes = (float(x) for x in msg[5:].split(","))
            dev.start_dose(ml, minutes)
        except ValueError:
            pass
    elif msg == "ack":
        dev.ack()
    elif msg == "reset":
        dev.__init__(target=dev.L.target, verbose=dev.verbose)
        dev.log("reset: pungă nouă")
    elif not dev.set_event(msg):
        print(f"Comandă necunoscută: {msg}", file=sys.stderr)


async def run_server(port, speed, serial_out):
    try:
        from websockets.asyncio.server import serve
    except ImportError:
        sys.exit("Lipsește biblioteca: rulează  pip install websockets")

    dev = Device()
    clients = set()

    async def handler(ws):
        clients.add(ws)
        try:
            async for m in ws:
                handle_command(dev, m)
        finally:
            clients.discard(ws)

    async def physics():
        n = 0
        while True:
            steps = 600 if dev.ffwd else max(1, int(speed))
            for _ in range(steps):
                dev.step()
            n += 1
            if not dev.on:                           # Uno și ESP32 oprite: nu trimit nimic
                await asyncio.sleep(DT)
                continue
            if serial_out:
                print(dev.serial_line(), flush=True)
            if n % 5 == 0:                           # 2 Hz, ca broadcast() din bridge
                msg = dev.to_json()
                for c in list(clients):
                    try:
                        await c.send(msg)
                    except Exception:
                        clients.discard(c)
            await asyncio.sleep(DT)

    async def stdin_reader():
        loop = asyncio.get_running_loop()
        while True:
            line = await loop.run_in_executor(None, sys.stdin.readline)
            if not line:
                return
            handle_command(dev, line)

    async with serve(handler, "0.0.0.0", port):
        print(f"Simulator DripGuard v4 (motor pas cu pas) pe ws://localhost:{port}  (dashboard: index.html?ip=localhost:{port}&sim=1)",
              file=sys.stderr)
        print("Scrie + Enter: occl stop kink lower raise move air empty fast batt roller power reset ack target:120 dose:100,60",
              file=sys.stderr)
        await asyncio.gather(physics(), stdin_reader())


def run_csv(path, event, seconds, target):
    dev = Device(target=target, verbose=False)
    for _ in range(int(120 / DT)):                   # 2 minute normale: PID-ul se așază, AI-ul învață
        dev.step()
    if event != "none":
        dev.set_event(event)
    label = TRUE_LABEL.get(event, "normal")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "dose", "left", "mlh", "target", "pos", "alarm", "air",
                    "given", "plan", "since", "label", "ai_sim"])
        for i in range(int(seconds / DT)):
            dev.step()
            if not dev.on:                           # oprit: Uno nu trimite nimic
                continue
            w.writerow([i * 100] + dev.serial_line().split(",") + [label, dev.cls])
    print(f"Scris {path}: {int(seconds / DT)} rânduri, eveniment '{event}', eticheta '{label}'", file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Simulator DripGuard v4 (clemă cu came, motor pas cu pas)")
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--speed", type=float, default=1, help="de câte ori mai repede decât timpul real")
    ap.add_argument("--serial", action="store_true", help="scrie și linia serială v3 a Uno-ului pe stdout")
    ap.add_argument("--csv", help="scrie date sintetice în acest fișier și iese")
    ap.add_argument("--event", default="none", choices=["none"] + EVENTS)
    ap.add_argument("--seconds", type=float, default=300)
    ap.add_argument("--target", type=float, default=125)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    random.seed(a.seed)
    if a.csv:
        run_csv(a.csv, a.event, a.seconds, a.target)
    else:
        try:
            asyncio.run(run_server(a.port, a.speed, a.serial))
        except KeyboardInterrupt:
            pass

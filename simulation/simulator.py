#!/usr/bin/env python3
"""DripGuard: simulator fără hardware.

Imită ESP32-ul din firmware/esp32: aceeași logică de siguranță, același PID,
același JSON pe WebSocket. Dashboard-ul nu vede diferența, așa că puteți
lucra la dashboard, la pitch și la demo înainte să aveți placa montată.

Pornire:
    pip install websockets
    python simulator.py                 # WebSocket pe ws://localhost:8081
Apoi deschideți dashboard/index.html?ip=localhost:8081&sim=1

Evenimente (scrise în terminal + Enter, sau din butoanele dashboard-ului):
    air      aer în tub            -> tubul se închide, alarmă
    empty    punga se golește       -> tubul se închide, alarmă
    occl     ac blocat / ocluzie    -> picăturile se opresc
    kink     tub îndoit             -> debitul scade neregulat
    pull     linie smulsă           -> Z sare, tubul se închide
    infil    infiltrație            -> ΔT crește, Z scade în ~1 min
    move     pacient mișcat         -> salturi scurte
    fast     curgere liberă         -> tubul scos din servo
    reset    totul înapoi la normal (pungă plină)
    ack      confirmă alarma (ca butonul de pe placă)

Date sintetice pentru Edge Impulse (doar ca să testați fluxul, NU pentru
cifrele din pitch, acelea trebuie măsurate pe banc):
    python simulator.py --csv normal.csv --event none --seconds 60
    python simulator.py --csv smulsa.csv --event pull --seconds 30
"""

import argparse
import asyncio
import csv
import json
import math
import random
import sys

# ---- aceleași constante ca în firmware ----
DROPS_PER_ML = 20.0
ANGLE_OPEN, ANGLE_CLOSED, ANGLE_START = 0, 90, 45
AIR_THR, EMPTY_G, LOW_G, OCCL_S = 300, 40, 100, 45
DT_INFILTR, Z_DROP_PCT, Z_OPEN = 1.5, 15, 1800
KP, KI = 0.8, 0.05

ALARM_TXT = ["OK", "Punga aproape goala", "AER IN TUB", "PUNGA GOALA",
             "OCLUZIE", "CURGERE LIBERA", "POSIBILA INFILTRATIE", "LINIE SMULSA"]
OK, BAG_LOW, AIR, EMPTY, OCCLUSION, FREE_FLOW, INFILTRATION, LINE_PULLED = range(8)

# ce eticheta ar da modelul ML pentru fiecare eveniment (simulat)
ML_LABEL = {"none": "normal", "kink": "tub_indoit", "occl": "ac_blocat",
            "infil": "infiltratie", "move": "pacient_miscat", "pull": "linie_smulsa"}

DT = 0.1  # pas de simulare: 10 Hz, ca firmware-ul


class Device:
    def __init__(self, target=100.0, bag_g=520.0):
        self.target = target
        self.weight = bag_g
        self.angle = ANGLE_START
        self.integ = 0.0
        self.alarm = OK
        self.latched = False
        self.event = "none"
        self.event_t = 0.0
        self.t = 0.0
        self.q = 0.0
        self.last_drop_t = 0.0
        self.dpm = 0.0
        self.flow_w = 0.0
        self._w_prev, self._t_w = self.weight, 0.0
        self.air_delta = 0.0
        self.t_ref, self.t_site = 33.0, 33.2
        self.z_base = 1200.0
        self.z = self.z_base

    # ---- fizica perfuziei ----
    def true_flow_mlh(self):
        """Debit real (ml/h) în funcție de cât e strâns tubul și de eveniment."""
        if self.event == "fast":
            return 650.0                          # tubul nu mai trece prin servo
        if self.weight <= 15 or self.event in ("occl",):
            return 0.0
        opening = max(0.0, 1.0 - self.angle / ANGLE_CLOSED)
        q = 600.0 * opening ** 1.6                # gravitațional, pe tub deschis ~600 ml/h
        if self.event == "kink":
            q *= 0.25 + 0.2 * math.sin(self.t * 0.7)
        if self.event == "move":
            q *= 1.0 + 0.6 * math.sin(self.t * 3.1) * (random.random() > 0.5)
        if self.event == "pull":
            q *= 1.8                              # fără rezistența branulei
        if self.event == "infil":
            q *= 0.9
        return max(0.0, q)

    def step(self):
        self.t += DT
        et = self.t - self.event_t
        # debitul real nu sare instant: camera de picurare și tubul au inerție (~4 s)
        self.q += (self.true_flow_mlh() - self.q) * DT / 4.0
        q = self.q

        # punga: greutatea scade cu debitul real (1 ml ≈ 1 g) + zgomot de cântar
        self.weight = max(0.0, self.weight - q / 3600.0 * DT)
        w_meas = self.weight + random.gauss(0, 0.05)
        if self.event == "pull" and et < 2:
            w_meas += 25 * math.sin(et * 9)       # punga se leagănă

        # picături: ce ar măsura senzorul IR
        if q > 0.5:
            self.last_drop_t = self.t
            raw = q * DROPS_PER_ML / 60.0 * random.uniform(0.95, 1.05)
            self.dpm = 0.7 * self.dpm + 0.3 * raw  # mediere ca în firmware
        else:
            since = self.t - self.last_drop_t
            self.dpm = 60.0 / since if since > 1 else self.dpm

        # debit din cântar, la 5 s, ca în firmware
        if self.t - self._t_w >= 5:
            self.flow_w = 0.8 * self.flow_w + 0.2 * ((self._w_prev - w_meas) / 5 * 3600)
            self._w_prev, self._t_w = w_meas, self.t

        # aer, temperaturi, impedanță
        self.air_delta = abs(random.gauss(0, 15)) + (900 if self.event == "air" else 0)
        self.t_ref = 33.0 + random.gauss(0, 0.03)
        cool = min(2.5, et / 40) if self.event == "infil" else 0.0
        self.t_site = 33.2 - cool + random.gauss(0, 0.03)
        if self.event == "pull":
            self.z = 2300 + random.gauss(0, 40)
        elif self.event == "infil":
            self.z = self.z_base * (1 - min(0.3, et / 200)) + random.gauss(0, 10)
        elif self.event == "move":
            self.z = self.z_base * (1 + 0.15 * math.sin(self.t * 2.3)) + random.gauss(0, 10)
        else:
            self.z = self.z_base + random.gauss(0, 10)

        self.weight_meas = w_meas
        self.check_safety()
        if round(self.t / DT) % 20 == 0 and not self.latched:   # PID la 2 s
            self.pid_step(2.0)

    # ---- aceeași logică ca firmware-ul ----
    def raise_alarm(self, a, close_tube):
        if a == self.alarm:
            return
        self.alarm = a
        if close_tube:
            self.angle = ANGLE_CLOSED
            self.latched = True
        print(f"[{self.t:6.1f}s] ALARMĂ: {ALARM_TXT[a]}", file=sys.stderr)

    def check_safety(self):
        if self.latched:
            return
        since = self.t - self.last_drop_t
        target_dpm = self.target * DROPS_PER_ML / 60.0
        w = self.weight_meas
        if self.air_delta > AIR_THR:
            self.raise_alarm(AIR, True)
        elif w < EMPTY_G:
            self.raise_alarm(EMPTY, True)
        elif self.z > Z_OPEN:
            self.raise_alarm(LINE_PULLED, True)
        elif self.angle <= ANGLE_OPEN + 5 and since > OCCL_S:
            self.raise_alarm(OCCLUSION, False)
        elif self.angle >= ANGLE_CLOSED - 5 and self.dpm > 1.5 * target_dpm:
            self.raise_alarm(FREE_FLOW, False)
        elif (self.t_ref - self.t_site > DT_INFILTR
              and self.z < self.z_base * (1 - Z_DROP_PCT / 100)):
            self.raise_alarm(INFILTRATION, False)
        elif w < LOW_G:
            self.raise_alarm(BAG_LOW, False)
        elif self.alarm not in (OK, INFILTRATION):
            self.alarm = OK

    def pid_step(self, dt):
        target_dpm = self.target * DROPS_PER_ML / 60.0
        err = self.dpm - target_dpm
        self.integ = max(-300.0, min(300.0, self.integ + err * dt))
        out = ANGLE_START + KP * err + KI * self.integ
        self.angle = int(max(ANGLE_OPEN, min(ANGLE_CLOSED, out)))

    def ack(self):
        # în demo, cine apasă „Confirm” a rezolvat deja problema pe banc
        if self.event in ("air", "pull", "occl", "kink", "fast"):
            self.event = "none"
        self.alarm = OK
        self.latched = False
        self.angle = ANGLE_START
        self.integ = 0.0

    def set_event(self, ev):
        if ev == "reset":
            self.__init__(target=self.target)
            return
        if ev == "ack":
            self.ack()
            return
        if ev == "empty":
            self.weight = 38.0                    # sub pragul de pungă goală (40 g)
            ev = "none"
        self.event, self.event_t = ev, self.t

    # ---- ieșiri ----
    def ml_label(self):
        lab = ML_LABEL.get(self.event)
        return (lab, 0.93) if lab else ("-", 0.0)

    def to_json(self):
        lab, conf = self.ml_label()
        return json.dumps({
            "dpm": round(self.dpm, 1), "mlh": round(self.dpm * 60 / DROPS_PER_ML),
            "flowW": round(self.flow_w), "w": round(self.weight_meas),
            "air": round(self.air_delta), "tS": round(self.t_site, 2), "tR": round(self.t_ref, 2),
            "z": round(self.z), "zB": round(self.z_base), "ang": self.angle,
            "alarm": ALARM_TXT[self.alarm], "target": round(self.target),
            "ml": lab, "mlc": conf, "sim": True,
        })

    def csv_row(self):  # aceeași ordine ca logCsv() din firmware
        return [f"{self.dpm:.2f}", f"{self.weight_meas:.1f}", f"{self.flow_w:.1f}",
                f"{self.air_delta:.0f}", f"{self.t_site:.2f}", f"{self.t_ref:.2f}",
                f"{self.z:.0f}", self.angle]


def handle_command(dev, msg):
    msg = msg.strip()
    if msg.startswith("target:"):
        try:
            dev.target = float(msg[7:])
        except ValueError:
            pass
    elif msg == "ack":
        dev.ack()
    elif msg.startswith("sim:"):
        dev.set_event(msg[4:])
    elif msg:
        dev.set_event(msg)


async def run_server(port):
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
            dev.step()
            n += 1
            if n % 5 == 0:                        # 2 Hz, ca broadcast() din firmware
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
        print(f"Simulator DripGuard pe ws://localhost:{port}  "
              f"(dashboard: index.html?ip=localhost:{port}&sim=1)", file=sys.stderr)
        print("Scrie un eveniment + Enter: air empty occl kink pull infil move fast reset ack",
              file=sys.stderr)
        await asyncio.gather(physics(), stdin_reader())


def run_csv(path, event, seconds, target):
    dev = Device(target=target)
    for _ in range(int(60 / DT)):                 # 60 s de normal ca să se stabilizeze PID-ul
        dev.step()
    if event != "none":
        dev.set_event(event)
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["timestamp", "dpm", "weight", "flowW", "air", "tSite", "tRef", "z", "angle"])
        for i in range(int(seconds / DT)):
            dev.step()
            w.writerow([i * 100] + dev.csv_row())  # timestamp în ms, pentru Edge Impulse
    print(f"Scris {path}: {int(seconds / DT)} rânduri, eveniment '{event}'", file=sys.stderr)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Simulator DripGuard")
    ap.add_argument("--port", type=int, default=8081)
    ap.add_argument("--csv", help="scrie date sintetice în acest fișier și iese")
    ap.add_argument("--event", default="none",
                    choices=["none", "air", "occl", "kink", "pull", "infil", "move", "fast"])
    ap.add_argument("--seconds", type=float, default=60)
    ap.add_argument("--target", type=float, default=100)
    a = ap.parse_args()
    if a.csv:
        run_csv(a.csv, a.event, a.seconds, a.target)
    else:
        try:
            asyncio.run(run_server(a.port))
        except KeyboardInterrupt:
            pass

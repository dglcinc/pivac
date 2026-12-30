#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright David Lewis
"""Great room ceiling fan against the air handler: output, heat demand, duty, call length, humidity.

  fan-analysis.py pull DIR [--host pi@10.0.0.82] [--start 2026-11-23T05:00:00Z]
  fan-analysis.py report DIR

`pull` fetches 5-minute means from InfluxDB, one measurement at a time with a pause between, and writes
one CSV per measurement into DIR. Run it on the Pi, or name the Pi with --host to go over ssh.
`report` needs pandas (`uv run --with pandas`). docs/great-room-fan-analysis.md explains each figure.
"""
import argparse, datetime as dt, glob, os, subprocess, sys, time

AH = "environment.inside.hvac.ah.greatroom."
TS = "environment.inside.thermostat.GREAT_ROOM."
SERIES = {  # measurement -> column
    AH + "air.supply.temperature": "sa", AH + "air.return.temperature": "ra",
    AH + "water.supply.temperature": "ws", AH + "water.return.temperature": "wr",
    AH + "call.w1": "w1", AH + "call.w2": "w2", AH + "fan.airflow": "cfm",
    "environment.inside.greatroom.fan.speed": "spd",
    TS + "temperature": "tstat", TS + "heatset": "set", TS + "humidity": "rh",
    "environment.outside.thermostat.temperature": "oat",
    "environment.outside.thermostat.humidity": "orh",
    "electrical.ac.switch.utility.BLR.statenum": "blr",
}
KELVIN = ("sa", "ra", "ws", "wr", "tstat", "oat")       # heatset is stored in degrees F
TZ = "America/New_York"
HOT = "2026-12-16"            # supply water rose about 14 F: baseline B from here
FAN = "2026-12-19 21:45"      # the fan's record starts
HELD = ("2026-12-24", "2026-12-25", "2026-12-26")       # nights the fan sat at 2 (return-air entity unavailable)
BOILER_WS = 118.0             # coil supply water above this is boiler water


def pull(a):
    os.makedirs(a.dir, exist_ok=True)
    for m in SERIES:
        flux = ('from(bucket:"pivac") |> range(start: %s) |> filter(fn:(r)=> r._measurement=="%s" and '
                'r._field=="value") |> aggregateWindow(every:5m, fn: mean, createEmpty:false) |> group() '
                '|> keep(columns:["_time","_value"])' % (a.start, m))
        cmd = ["influx", "query", "--raw", flux]
        if a.host:
            cmd = ["ssh", a.host, "influx query --raw '%s'" % flux]
        out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
        open(os.path.join(a.dir, m + ".csv"), "w").write(out)
        print(len(out.splitlines()), m)
        time.sleep(1)


def load(d):
    import pandas as pd
    cols = {}
    for m, c in SERIES.items():
        x = pd.read_csv(os.path.join(d, m + ".csv"), comment="#", usecols=["_time", "_value"])
        t = pd.to_datetime(x["_time"], format="ISO8601").dt.floor("5min")
        cols[c] = x.groupby(t)["_value"].mean()
    df = pd.DataFrame(cols)
    df.index = df.index.tz_convert(TZ)
    for c in KELVIN:
        df[c] = (df[c] - 273.15) * 9 / 5 + 32
    return df


def ols(y, xs, names):
    import numpy as np
    X = np.column_stack([np.ones(len(y))] + xs)
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    r = y - X @ b
    se = np.sqrt(np.diag(r @ r / (len(y) - X.shape[1]) * np.linalg.inv(X.T @ X)))
    print("   n=%d  " % len(y) + "  ".join("%s %.4g ± %.2g" % t for t in zip(["const"] + names, b, se)))


def report(a):
    import numpy as np, pandas as pd
    pd.set_option("display.width", 200)
    df = load(a.dir)
    ts = lambda s: pd.Timestamp(s, tz=TZ)
    df["per"] = np.where(df.index < ts(HOT), "A no fan", np.where(df.index < ts(FAN), "B no fan, hot", "C fan"))
    df["src"] = np.where(df.ws > BOILER_WS, "boiler", "chiller")
    df["strat"] = df.ra - df.tstat                      # return air at the vault's peak minus the thermostat
    df["dT"] = df.tstat - df.oat
    df["q"] = np.where(df.cfm > 50, 1.08 * df.cfm * (df.sa - df.ra), 0.0) * (df.w1 > 0)   # BTU/h, W1 only
    df["eff"] = (df.sa - df.ra) / (df.ws - df.ra)
    df["qroom"] = df.q / (df.ws - df.tstat)             # output per F of water above the room
    df["wd"] = df.ws - df.wr
    # steady: a whole 5 min of W1 after a whole 5 min of W1, at the stored airflow, no second stage
    df["steady"] = (df.w1 >= 0.99) & (df.w1.shift(1) >= 0.99) & (df.cfm > 350) & (df.w2 < 0.01)
    held_lo, held_hi = ts(HELD[0] + " 12:00"), ts(HELD[-1] + " 10:00") + pd.Timedelta(days=1)
    df["grp"] = np.where(df.per != "C fan", "no fan",
                         np.where((df.index >= held_lo) & (df.index < held_hi), "held at 2", "automated"))
    st = df[df.steady]
    print("== steady W1 intervals")
    print(st.groupby(["src", "grp"]).agg(n=("q", "size"), ws=("ws", "mean"), strat=("strat", "mean"),
          eff=("eff", "mean"), q=("q", "mean"), qroom=("qroom", "mean"), wd=("wd", "mean"),
          spd=("spd", "mean")).round(2))
    f = st[st.per == "C fan"]
    print("== fan period, steady, by speed")
    print(f.groupby(["src", f.spd.round()]).agg(n=("q", "size"), ws=("ws", "mean"), strat=("strat", "mean"),
          q=("q", "mean")).round(2))

    night = df[(df.index.hour >= 22) | (df.index.hour < 7)].copy()
    night["nid"] = (night.index - pd.Timedelta(hours=12)).date
    g = night.groupby("nid").agg(per=("per", "last"), dT=("dT", "mean"), q=("q", "mean"), w1=("w1", "mean"),
                                 blr=("blr", "mean"), orh=("orh", "mean"), rh=("rh", "mean"), spd=("spd", "mean"),
                                 short=("set", lambda s: (s - night.loc[s.index, "tstat"]).max()))
    g = g[(g.short < 1) & (g.dT > 20)]                  # drop setback recoveries and mild nights
    held = [dt.date.fromisoformat(d) for d in HELD]
    g["fan"] = (g.per == "C fan").astype(float)
    g["auto"] = g.fan * ~g.index.isin(held)
    g["held"] = g.fan * g.index.isin(held)
    v = lambda *c: [g[k].values for k in c]
    print("== nights 22:00 to 07:00"); print(g.round(2).to_string())
    print("night heat ~ dT + fan"); ols(g.q.values, v("dT", "fan"), ["dT", "fan"])
    print("night heat ~ dT + automated + held"); ols(g.q.values, v("dT", "auto", "held"), ["dT", "auto", "held"])
    print("night duty ~ dT + automated + held + blr")
    ols(g.w1.values, v("dT", "auto", "held", "blr"), ["dT", "auto", "held", "blr"])
    print("night heat ~ dT + fan + fan x (dT - 33)")
    ols(g.q.values, v("dT", "fan") + [g.fan.values * (g.dT.values - 33)], ["dT", "fan", "fan x dT"])
    print("night heat ~ dT + fan + outdoor RH + indoor RH"); ols(g.q.values, v("dT", "fan", "orh", "rh"), ["dT", "fan", "orh", "rh"])
    c = g[g.blr < 0.1]; print("chiller nights: heat ~ dT + fan"); ols(c.q.values, [c.dT.values, c.fan.values], ["dT", "fan"])
    b = g[g.blr > 0.7]; print("boiler nights: heat ~ dT + fan"); ols(b.q.values, [b.dT.values, b.fan.values], ["dT", "fan"])

    h = night[(night.blr < 0.05) & (night.per != "B no fan, hot")].copy()
    h["band"] = pd.cut(h.dT, [20, 25, 30, 35, 40])
    print("== night duty on chiller water by indoor minus outdoor")
    print(h.groupby(["band", "per"], observed=True).agg(hours=("w1", lambda x: len(x) / 12), duty=("w1", "mean"),
          q=("q", "mean")).round(2))

    d = df[(df.index.hour >= 9) & (df.index.hour < 16)]
    d = d.groupby(d.index.date).agg(per=("per", "last"), dT=("dT", "mean"), q=("q", "mean"), orh=("orh", "mean"))
    d = d[d.dT > 20]
    print("== days 09:00 to 16:00: heat ~ dT + fan + outdoor RH")
    ols(d.q.values, [d.dT.values, (d.per == "C fan").astype(float).values, d.orh.values], ["dT", "fan", "orh"])

    on = (df.w1 > 0.5).astype(int)
    cid = (on.diff() == 1).cumsum()
    for lab, sel in (("calls", on == 1), ("gaps", on == 0)):
        c = df[sel].groupby(cid[sel]).agg(n=("q", "size"), per=("per", "first"), oat=("oat", "mean"), blr=("blr", "mean"))
        c["min"] = c.n * 5
        c["band"] = pd.cut(c.oat, [35, 40, 45, 55])
        print("== %s on chiller water, minutes" % lab)
        print(c[c.blr < 0.2].groupby(["band", "per"], observed=True)["min"].agg(["count", "median"]))


p = argparse.ArgumentParser()
p.add_argument("cmd", choices=["pull", "report"]); p.add_argument("dir")
p.add_argument("--host"); p.add_argument("--start", default="2026-11-23T05:00:00Z")
a = p.parse_args()
{"pull": pull, "report": report}[a.cmd](a)

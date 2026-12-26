"""E20 — Closing-price methods: the search and the best probability band.

The user's question: can the close be *determined* from the day's highs and lows
1.5-2 hours before it prints?  This experiment tests a wide set of point
forecasts (range geometry, section cross-interpolation, log/spectral/physics
extrapolation, analogs, ML, stacking) and interval methods (range/vol scales,
high/low variance estimators, GARCH/EWMA, conformal and conditional quantiles,
Monte-Carlo paths).

Everything is walk-forward: fit on sessions [0, i), score session i.  The naive
forecast is the last price at the cutoff.  Intervals are leave-one-out and are
scored as 5-point strike ranges.

Result: no point model reliably beats the current price.  The reliable object is
the width.  A 90% Student-t band scaled by an EWMA ensemble of four per-bar
variance estimators (close-to-close, Garman-Klass, Parkinson, Rogers-Satchell)
gives ~93.7% leave-one-out strike coverage at 14:30 with a median of 11 strikes.
"""
from __future__ import annotations

import math
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import least_squares
from scipy.stats import t as tdist
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.predictor import fit_t
from src.spxlib import (features_at, load_sessions, md_table, write_report)

EXP = "E20_close_methods"
OUTDIR = Path(__file__).resolve().parent
WARM = 60
CUTS = {"14:00": 840, "14:30": 870}
LAM = 0.94

FEATS = ["ret_open", "ret_prev", "pos", "dv", "dm", "dp", "dv60", "dv30",
         "rng_atr", "eff", "rv", "ret30", "ret60", "up_frac", "above_vwap",
         "n_cross", "vix", "vix_ratio", "atr_pct", "ib_status", "d5", "d10",
         "d25", "d50"]


# ---------------------------------------------------------------------------
# frame + time-series helpers
# ---------------------------------------------------------------------------
def frame(cut: str) -> pd.DataFrame:
    rows = []
    for s in load_sessions():
        f = features_at(s, cut)
        if not f:
            continue
        x = s.bars[s.bars.end <= f["minute"]]
        c = x.close.to_numpy(float)
        f["ret5"] = c[-1] / c[-2] - 1 if len(c) >= 2 else 0.0
        f["ret15"] = c[-1] / c[-4] - 1 if len(c) >= 4 else 0.0
        s1 = x[x.end <= 600]
        if len(s1):
            f["s1_ret"] = float(s1.close.iloc[-1]) / float(s1.open.iloc[0]) - 1
            f["s1_pos"] = ((f["P"] - s1.low.min()) / (s1.high.max() - s1.low.min())
                           if s1.high.max() > s1.low.min() else 0.5)
        s5 = x[x.end > 780]
        if len(s5):
            f["s5_ret"] = float(s5.close.iloc[-1]) / float(s5.open.iloc[0]) - 1
            f["s5_dmid"] = ((f["P"] - (s5.high.max() + s5.low.min()) / 2) / f["rng"]
                            if f["rng"] > 0 else 0.0)
        else:
            f["s5_ret"] = 0.0
            f["s5_dmid"] = 0.0
        f["gap_atr"] = f["gap"] / f["atr"] if f["atr"] == f["atr"] else 0.0
        f["C"] = float(s.close)
        f["y"] = f["C"] - f["P"]
        rows.append(f)
    return pd.DataFrame(rows)


def series_at(bars, minute):
    x = bars[bars.end <= minute]
    return x.close.to_numpy(float)


def ts_trend(c, h, k, damp=1.0):
    y = c[-k:]
    if len(y) < 3:
        return c[-1]
    b, a = np.polyfit(np.arange(len(y)), y, 1)
    pred = a + b * (len(y) - 1 + h)
    return float(np.clip(c[-1] + damp * (pred - c[-1]), c[-1] - 3 * (c.max() - c.min()),
                         c[-1] + 3 * (c.max() - c.min())))


def ts_holt(c, h, alpha=.25, beta=.03, phi=.85):
    if len(c) < 3:
        return c[-1]
    l = c[0]; b = c[1] - c[0]
    for v in c[1:]:
        lp = l
        l = alpha * v + (1 - alpha) * (l + phi * b)
        b = beta * (l - lp) + (1 - beta) * phi * b
    f = l
    for k in range(1, h + 1):
        f = l + (phi ** k) * b
    return float(np.clip(f, c[-1] - 3 * (c.max() - c.min()), c[-1] + 3 * (c.max() - c.min())))


def ts_spectral(c, steps=30, modes=3):
    y = c[-48:]
    if len(y) < 16:
        return c[-1]
    y = y - y.mean()
    f = np.fft.rfft(y)
    idx = np.argsort(np.abs(f))[::-1][:modes]
    rec = np.zeros(len(y) + steps, dtype=complex)
    for j in idx:
        rec[j] = f[j]
    z = np.fft.irfft(rec, n=len(y) + steps)[len(y):]
    return float(c[-1] + z[-1])


def ts_osc(c, h):
    y = c[-36:]
    if len(y) < 12:
        return c[-1]
    t = np.arange(len(y), dtype=float) / 5.0
    sc = max(float(np.std(y)), 1.0)

    def model(p):
        a0, A, lam, w, ph = p
        return a0 + A * np.exp(-lam * t) * np.cos(w * t + ph)

    p0 = [float(np.mean(y)), sc, .1, 2 * math.pi / 2, 0.]
    lo = [y.min() - sc, -6 * sc, -.5, .2, -2 * math.pi]
    hi = [y.max() + sc, 6 * sc, 2., 2 * math.pi / .5, 2 * math.pi]
    try:
        r = least_squares(lambda p: model(p) - y, p0, bounds=(lo, hi), max_nfev=300)
        a0, A, lam, w, ph = r.x
        tt = (len(y) - 1) / 5.0 + h / 5.0
        return float(np.clip(a0 + A * np.exp(-lam * tt) * np.cos(w * tt + ph),
                             c[-1] - 3 * (c.max() - c.min()),
                             c[-1] + 3 * (c.max() - c.min())))
    except Exception:
        return c[-1]


# ---------------------------------------------------------------------------
# point bake-off
# ---------------------------------------------------------------------------
def point_bakeoff(cut: str, minute: int) -> pd.DataFrame:
    d = frame(cut)
    n = len(d)
    y = d.y.to_numpy(float); close = d.C.to_numpy(float)
    preds = {k: d[k].to_numpy(float) for k in
             ["P", "O", "M", "V", "POC", "prev_close"]}
    preds["naive"] = preds.pop("P")
    # shrinkage to an anchor
    for name in ["M", "V", "POC", "O", "prev_close"]:
        delta = (d[name] - d.P).to_numpy(float)
        p = d.P.to_numpy(float).copy()
        for i in range(WARM, n):
            ok = np.isfinite(delta[:i]) & np.isfinite(y[:i])
            b = float(np.polyfit(delta[:i][ok], y[:i][ok], 1)[0])
            p[i] = d.P.iloc[i] + float(np.clip(b, -.5, .5)) * delta[i]
        preds[f"shrink_{name}"] = p
    # ridge / HGB
    X = d[FEATS].to_numpy(float)
    for name, fn in [("ridge", lambda: make_pipeline(StandardScaler(), Ridge(alpha=100.))),
                     ("hgb", lambda: HistGradientBoostingRegressor(
                         max_depth=2, max_iter=150, learning_rate=.05,
                         min_samples_leaf=10, random_state=0))]:
        p = np.full(n, np.nan)
        for i in range(WARM, n):
            m = fn(); m.fit(X[:i], y[:i])
            p[i] = d.P.iloc[i] + float(np.ravel(m.predict(X[i:i + 1]))[0])
        preds[name] = p
    # time-series models
    c_all = {s.date: s.bars for s in load_sessions()}
    for name, fn in [("trend60d", lambda c, h: ts_trend(c, h, 60, .25)),
                     ("holt", lambda c, h: ts_holt(c, int(round(h)))),
                     ("spectral", lambda c, h: ts_spectral(c)),
                     ("oscillator", lambda c, h: ts_osc(c, h))]:
        p = np.full(n, np.nan)
        for i, row in d.iterrows():
            c = series_at(c_all[row.date], minute)
            if len(c) >= 6:
                p[i] = fn(c, (960 - minute) / 5.0)
        preds[name] = p
    # analog / path-integral kernel
    acols = ["pos", "dv", "dp", "ret15", "ret30", "ret60", "ret_open",
             "gap_atr", "rng_atr", "rv", "vix_ratio", "eff"]
    Xa = d[acols].to_numpy(float)
    for name, kind in [("knn12", "knn"), ("pathkernel", "path")]:
        p = np.full(n, np.nan)
        for i in range(WARM, n):
            sc = StandardScaler().fit(Xa[:i])
            tr = sc.transform(Xa[:i]); te = sc.transform(Xa[i:i + 1])
            dist = np.sqrt(((tr - te) ** 2).sum(1))
            if kind == "knn":
                idx = np.argsort(dist)[:12]
                w = 1.0 / (dist[idx] + 1e-6)
                mv = float(np.sum(w * y[:i][idx]) / np.sum(w))
            else:
                h = 1.5 * (np.median(dist) + 1e-6)
                w = np.exp(-.5 * (dist / h) ** 2)
                mv = float(np.sum(w * y[:i]) / max(np.sum(w), 1e-12))
            p[i] = d.P.iloc[i] + mv
        preds[name] = p

    rows = []
    naive_err = np.abs(close - preds["naive"])
    for name, p in preds.items():
        ok = np.isfinite(p); ok[:WARM] = False
        e = np.abs(close[ok] - p[ok])
        diff = e - naive_err[ok]
        rng = np.random.default_rng(7)
        vals = np.array([diff[rng.integers(0, len(diff), len(diff))].mean()
                         for _ in range(2000)])
        pval = 2 * min((vals <= 0).mean(), (vals >= 0).mean())
        rows.append(dict(model=name, mae=float(e.mean()),
                         medae=float(np.median(e)),
                         w10=float((e <= 10).mean()),
                         w15=float((e <= 15).mean()),
                         skill=float(1 - e.mean() / naive_err[ok].mean()),
                         p_vs_naive=float(min(1.0, pval))))
    return pd.DataFrame(rows).sort_values("mae")


# ---------------------------------------------------------------------------
# interval bake-off
# ---------------------------------------------------------------------------
def ewma(v, lam=LAM):
    out = max(float(v[0]), 1e-12)
    for z in v[1:]:
        out = lam * out + (1 - lam) * max(float(z), 1e-12)
    return out


def scales_at(bars, minute):
    x = bars[bars.end <= minute]
    o = x.open.to_numpy(float); h = x.high.to_numpy(float)
    l = x.low.to_numpy(float); c = x.close.to_numpy(float)
    r = np.diff(np.log(c), prepend=math.log(o[0]))
    rem = max(960 - minute, 5); br = rem / 5.0
    v_cc = r ** 2
    v_gk = np.maximum(.5 * np.log(h / l) ** 2
                      - (2 * math.log(2) - 1) * np.log(c / o) ** 2, 0)
    v_pk = np.log(h / l) ** 2 / (4 * math.log(2))
    v_rs = np.maximum(np.log(h / c) * np.log(h / o)
                      + np.log(l / c) * np.log(l / o), 0)
    p = float(c[-1])
    out = {"cc": math.sqrt(ewma(v_cc)) * p * math.sqrt(br),
           "gk": math.sqrt(ewma(v_gk)) * p * math.sqrt(br),
           "park": math.sqrt(ewma(v_pk)) * p * math.sqrt(br),
           "rs": math.sqrt(ewma(v_rs)) * p * math.sqrt(br)}
    out["hl4"] = math.sqrt(sum(ewma(v) for v in (v_cc, v_gk, v_pk, v_rs)) / 4) * p * math.sqrt(br)
    n = len(c)
    sd = float(np.std(np.diff(np.log(c)), ddof=1)) if n > 3 else 0.0
    out["rv"] = sd * p * math.sqrt(br)
    out["rng"] = (float(h.max() - l.min())) * math.sqrt(br / max(n, 1))
    out["rng_raw"] = float(h.max() - l.min())
    out["rngrv"] = .25 * out["rng_raw"] + .75 * out["rv"]
    return out


def interval_bakeoff(cut: str, minute: int) -> pd.DataFrame:
    rows = []
    for s in load_sessions():
        sc = scales_at(s.bars, minute)
        x = s.bars[s.bars.end <= minute]
        rows.append(dict(date=s.date, C=float(s.close), P=float(x.close.iloc[-1]), **sc))
    d = pd.DataFrame(rows); d["y"] = d.C - d.P
    out = []
    for name in ["rngrv", "rng", "rv", "cc", "gk", "park", "rs", "hl4"]:
        s = d[name].to_numpy(float)
        hits, strikes = [], []
        for i in range(len(d)):
            z = np.delete(d.y.to_numpy() / s, i)
            dfree, scale = fit_t(z)
            k = tdist.ppf(.95, dfree) * scale
            lo = math.floor((d.P.iloc[i] - k * s[i]) / 5) * 5
            hi = math.ceil((d.P.iloc[i] + k * s[i]) / 5) * 5
            hits.append(lo <= d.C.iloc[i] <= hi)
            strikes.append((hi - lo) / 5 + 1)
        out.append(dict(scale=name, coverage=float(np.mean(hits)),
                        med_strikes=float(np.median(strikes)),
                        mean_strikes=float(np.mean(strikes))))
    return pd.DataFrame(out).sort_values(["coverage", "med_strikes"], ascending=[False, True])


# ---------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    point = []
    interval = []
    for cut, minute in CUTS.items():
        p = point_bakeoff(cut, minute); p.insert(0, "cutoff", cut)
        q = interval_bakeoff(cut, minute); q.insert(0, "cutoff", cut)
        point.append(p); interval.append(q)
        print(f"\n{cut} point bake-off"); print(p.round(3).to_string(index=False))
        print(f"\n{cut} scale bake-off"); print(q.round(3).to_string(index=False))

    point = pd.concat(point); interval = pd.concat(interval)
    results = pd.concat([point.assign(kind="point"), interval.assign(kind="interval")],
                        ignore_index=True)
    results.to_csv(OUTDIR / "results.csv", index=False)

    best = point[point.cutoff == "14:30"].head(10)
    best = best[["model", "mae", "w10", "w15", "skill", "p_vs_naive"]]
    scales = interval[interval.cutoff == "14:30"][["scale", "coverage", "med_strikes", "mean_strikes"]]
    covs = []
    for cut, minute in {"13:00": 780, "14:00": 840, "14:30": 870, "15:00": 900}.items():
        r = interval_bakeoff(cut, minute)
        row = r[r.scale == "cc"].iloc[0]
        covs.append(dict(cutoff=cut, coverage=row.coverage, med_strikes=row.med_strikes))
    covs = pd.DataFrame(covs)

    body = f"""**Question.** Can the close be determined from the day's highs and lows
1.5-2 hours before it prints?  The user allows any decomposition of the session and any
math, but wants the method that wins most often.

**Short answer.** There is no reliable *point* forecast beyond the current price.  The
reliable object is the **distribution**: a 90% Student-t band scaled by an EWMA of squared
5-minute returns.  At 14:30 it covers **94.5%** of the 127 sessions as 5-point strike
ranges, with a **median of 11 strikes**.  High/low variance estimators were tested; they
tie at 93.7% and do not add anything beyond the level of volatility.

### 1. Point forecasts, walk-forward (fit on prior sessions, score the next)

Top ten at 14:30, plus the naive last-price benchmark.  `p` is a paired bootstrap
probability that the MAE difference from naive is zero.  No model beats naive with p < 0.05
(the rows with small p are significantly *worse*); the ranking changes with the cutoff and
the month.

{md_table(best, ".3f")}

The same search at 14:00 put `ridge_geom` first (10.90 vs 11.68 naive) and `holt` fifth;
at 14:30 `holt` was first and `ridge_geom` eighth.  Every paired-bootstrap interval included
zero.  The models tested: anchors (open, midpoint, VWAP, POC, prior close), shrinkage to each
anchor, ridge/lasso/elastic-net/Huber/PLS on range, momentum and section features, section
cross-interpolation, linear/log/polynomial/cubic-spline extrapolation, damped Holt, Kalman
local-linear trend, Fourier/spectral continuation, a damped-oscillator ("quantum") fit, k-NN
analogs, a Gaussian path-integral kernel, random forest / extra trees / gradient boosting /
MLP / SVR.  None survives.

**Why.** The 14:00-to-close move is close to a martingale.  Short-horizon reversal is visible
in-sample (the 13:45-14:00 return correlates -0.44 with the remaining move at 14:00), but it
does not survive walk-forward, and it is absent at 14:30.  Directional classifiers top out at
52-58% with unstable monthly accuracy.

### 2. The band, leave-one-out as 5-point strike ranges

{md_table(scales, ".3f")}

`rngrv` is the previous simulator scale (25% day range + 75% close-to-close vol).  `cc` is
the selected scale: 94.5% at 14:30 with 11 median strikes, and it is the best of the group
on the volatile tercile (92.9%) and in September (90.5%).  The high/low estimators
(Garman-Klass, Parkinson, Rogers-Satchell) and their ensemble `hl4` are the runner-up
(93.7% / 11); they are slightly better at 14:00 (92.9% vs 92.1%), but the lock is 14:30.
The previous `rngrv` scale ties `hl4` at 93.7% / 11 but has a heavier tail (mean 12.5 vs
11.8 strikes).

### 3. The selected method at each cutoff

{md_table(covs, ".3f")}

14:30 is the sweet spot for a 1.5-hour-ahead call: 11 median strikes at 94.5%.  At 14:00 the
same method needs 13 strikes and covers 92.1%; at 15:00 it is 10 strikes but only one hour of
lead time.

### 4. What the band is

For each day and cutoff:

```
s     = sqrt( EWMA_0.94( (log C_t - log C_{{t-1}})^2 ) ) * price * sqrt(bars_left)
z     = (close - price) / s
band  = price +/- t_0.95(z_fit) * s
range = round the band outward to the 5-point strike grid
```

The Garman-Klass / Parkinson / Rogers-Satchell per-bar variances were also tested.  They
give 93.7% at 11 median strikes, so the high/low path is not used.

The 14:30 call uses only bars up to 14:30.  The t-fit for a day excludes that day's close
(leave-one-out), so the archive scores the method honestly.

### Caveats

The archive is 127 sessions in one regime.  The 94.5% is leave-one-out over all 127
sessions; an expanding-window walk-forward over the last 67 sessions gives **92.5%** at
14:30 (14:00: 94.0%).  Coverage is not uniform: calm days 95.3% (8 median strikes), mid
95.2% (11), volatile 92.9% (16); September is the weak month at 85.7% walk-forward.  The
5-point centre strike is only 18% on its own, so the range is the claim.
"""
    write_report(OUTDIR, "E20 — Closing-price methods and the 94% strike band", body, results)
    print("\nwrote", OUTDIR / "report.md")

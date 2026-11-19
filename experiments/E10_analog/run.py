"""E10 — Analog / chart-pattern matching.

Systemizes "line the chart up against previous days": normalize the intraday path to a fixed
length, find the k most similar prior sessions, and use their close-minus-current-price moves
as the forecast.  Strictly walk-forward: only earlier sessions can be neighbours.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (fig_path, load_sessions, md_table, prev_daily_row, setup_mpl, write_report)

EXP = "E10_analog"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
CUTS = ["12:00", "13:00", "14:00"]

def shape_vector(s, cutoff, npts=12):
    x = s.until(cutoff)
    if x.empty or len(x) < 6:
        return None
    o = float(x.open.iloc[0])
    atr = float(prev_daily_row(s.date).get("atr14", np.nan))
    if not np.isfinite(atr) or atr <= 0:
        return None
    c = x.close.to_numpy()
    idx = np.linspace(0, len(c) - 1, npts).round().astype(int)
    path = (c[idx] - o) / atr
    return path

sessions = load_sessions()
rows = []
for s in sessions:
    for c in CUTS:
        v = shape_vector(s, c)
        if v is None:
            continue
        x = s.until(c)
        p = float(x.close.iloc[-1]); o = float(x.open.iloc[0])
        h, l = float(x.high.max()), float(x.low.min())
        prev = prev_daily_row(s.date)
        atr = float(prev.get("atr14", np.nan))
        tp = (x.high + x.low + x.close) / 3
        rec = dict(date=s.date, cutoff=c, y=s.close - p, P=p, C=s.close,
                   pos=(p - l) / (h - l) if h > l else .5,
                   eff=abs(p - o) / max(np.abs(np.diff(x.close)).sum(), 1e-9),
                   dv=(p - tp.mean()) / atr if atr else 0,
                   rng_atr=(h - l) / atr if atr else 0)
        for i, val in enumerate(v):
            rec[f"p{i}"] = val
        rows.append(rec)
df = pd.DataFrame(rows)

PATH = [f"p{i}" for i in range(12)]
CTX = ["pos", "eff", "dv", "rng_atr"]

def wf(features, k, cutoff, weighted=True):
    g = df[df.cutoff == cutoff].sort_values("date").reset_index(drop=True)
    X = g[features].to_numpy(float)
    y = g.y.to_numpy(float)
    pred = np.full(len(g), np.nan)
    lo = np.full(len(g), np.nan); hi = np.full(len(g), np.nan)
    for i in range(60, len(g)):
        d = np.sqrt(((X[:i] - X[i]) ** 2).sum(axis=1))
        order = np.argsort(d)[:k]
        w = 1 / (d[order] + 1e-6) if weighted else np.ones(k)
        yy = y[order]
        pred[i] = np.average(yy, weights=w)
        lo[i] = np.quantile(yy, .1); hi[i] = np.quantile(yy, .9)
    return g, pred, lo, hi

rows = []
for c in CUTS:
    for feats, lab in [(PATH, "path shape"), (PATH + CTX, "path + context")]:
        for k in [5, 10, 20, 40]:
            for weighted in [True, False]:
                g, pred, lo, hi = wf(feats, k, c, weighted)
                ok = np.isfinite(pred)
                y = g.y.to_numpy()[ok]; p = pred[ok]
                e = np.abs(y - p); base = np.abs(y).mean()
                inside = (y >= lo[ok]) & (y <= hi[ok])
                rows.append(dict(cutoff=c, features=lab, k=k, weighted=weighted, n=len(y),
                                 mae=e.mean(), base_mae=base, skill=1 - e.mean() / base,
                                 w10=(e <= 10).mean(), direction=(np.sign(p) == np.sign(y)).mean(),
                                 cov80=inside.mean(), width80=np.mean(hi[ok] - lo[ok])))
res = pd.DataFrame(rows)
res.to_csv(OUTDIR / "results.csv", index=False)

show = res[(res.cutoff == "13:00") & (res.weighted)].copy()
show = show[["features", "k", "n", "mae", "base_mae", "skill", "w10", "direction", "cov80", "width80"]]
show.columns = ["features", "k", "n", "MAE", "naive MAE", "skill", "±10", "direction", "80% coverage", "width"]

best = res[res.cutoff == "13:00"].sort_values("mae").iloc[0]

# example: nearest neighbours to 2026-11-17 at 13:00
g = df[df.cutoff == "13:00"].sort_values("date").reset_index(drop=True)
i = g.index[g.date == "2026-11-17"][0]
X = g[PATH].to_numpy(float)
d = np.sqrt(((X[:i] - X[i]) ** 2).sum(axis=1))
order = np.argsort(d)[:8]
nb = g.iloc[order][["date", "y", "pos", "eff"]].copy()
nb["distance"] = d[order]
nb.columns = ["analog date", "close − price", "range pos", "efficiency", "distance"]

# figure: actual vs analog prediction at 13:00, k=10 path+context
g, pred, lo, hi = wf(PATH + CTX, 10, "13:00", True)
ok = np.isfinite(pred)
fig, ax = plt.subplots(figsize=(6.6, 4.0))
ax.scatter(g.y[ok], pred[ok], s=18, alpha=.7)
lim = np.nanmax(np.abs(np.r_[g.y[ok], pred[ok]])) * 1.05
ax.plot([-lim, lim], [-lim, lim], color="k", lw=.8)
ax.set_xlabel("actual close − price (points)"); ax.set_ylabel("analog prediction")
ax.set_title("E10: analog forecasts at 13:00 ET (k=10, path + context)")
ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
fig.tight_layout(); fig.savefig(fig_path(EXP, "analog_scatter")); plt.close(fig)

body = f"""**Question.** Does the shape of the morning path repeat?  If a day "looks like" an
earlier day, does it close the same way relative to the current price?  This is the
quantitative version of lining up charts.

**Method.** Normalize the 5m close path from the open to the cutoff to 12 equally spaced
points in units of the prior ATR.  For each session (from the 61st onward), find the k nearest
prior sessions by Euclidean distance and predict `close − price` as the distance-weighted
average of their outcomes.  "Path + context" adds position in range, efficiency, VWAP
distance and range/ATR.  No future session is a neighbour.

**13:00 ET, distance-weighted**

{md_table(show)}

**Best 13:00 configuration:** {best.features}, k={best.k}, MAE {best.mae:.2f} vs
{best.base_mae:.2f} naive (skill {best.skill:+.3f}); 80% neighbour interval covers
{best.cov80*100:.0f}% with width {best.width80:.0f} points.

**Nearest historical analogs to 2026-11-17 at 13:00**

{md_table(nb)}

### What this says

* Analog matching does **not** beat the current price.  The best configuration at 13:00 has
  skill {best.skill:+.3f}; most are between −5% and +1%.  The morning shape simply does not
  carry enough information about the 3-hour-later close.
* The neighbor spread is informative but wide: an 80% analog interval is about
  {best.width80:.0f} points at 13:00, comparable to the volatility cone (E08), not tighter.
* 2026-11-17 is a good illustration: its closest analogs do not cluster near the eventual
  +5-point outcome; the correct call came from the level, not from the pattern.

**Verdict.** Rejected as a point-forecast mechanism.  Chart-shape similarity is a useful
*description* and a way to generate scenarios, but it does not add predictive edge over the
current price.  (This is also a warning against selecting the analog that "looks right" after
the fact.)
"""
write_report(OUTDIR, "E10 — Analog / chart-pattern matching", body, res)
print(show.to_string(index=False)); print(nb.to_string(index=False))

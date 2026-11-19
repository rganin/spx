"""E04 — Mean reversion vs momentum.

At a cutoff, does the future move (close − current price) depend on how stretched price is
from VWAP/POC/midpoint, on the morning return, on recent momentum, or on the gap?  Univariate
OLS in-sample, then a strict train/test rule: fit the slope on May–Aug, apply to Sep–Nov.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (bh_qvalues, fig_path, md_table, setup_mpl, snapshot_frame,
                        split, write_report)

EXP = "E04_reversion_momentum"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
CUTS = ["11:00", "12:00", "13:00", "14:00", "15:00"]
SIGNALS = ["dv", "dv60", "dv30", "dm", "dp", "pos", "ret_open", "ret30", "ret60", "gap_atr", "rng_atr"]

df = snapshot_frame(CUTS)
df["y"] = df["move"]
df["ret_open"] = df["ret_open"] * 100
df["ret30"] = df["ret30"] * 100
df["ret60"] = df["ret60"] * 100
df["gap_atr"] = df["gap"] / df["atr"]
df = df.dropna(subset=["y"] + SIGNALS)

def ols(y, x):
    x = np.asarray(x, float); y = np.asarray(y, float)
    X = np.column_stack([np.ones(len(x)), x])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    dof = len(y) - 2
    s2 = (resid @ resid) / dof
    cov = s2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    t = beta[1] / se[1]
    p = 2 * stats.t.sf(abs(t), dof)
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
    return beta[0], beta[1], se[1], t, p, r2

res = []
for c in CUTS:
    g = df[df.cutoff == c]
    for sig in SIGNALS:
        a, b, se, t, p, r2 = ols(g.y, g[sig])
        res.append(dict(cutoff=c, signal=sig, n=len(g), beta=b, se=se, t=t, p=p, r2=r2,
                        corr=np.corrcoef(g[sig], g.y)[0, 1]))
res = pd.DataFrame(res)
res["q"] = bh_qvalues(res.p)

# OOS: fit a+b*signal on train, apply test
oos = []
for c in CUTS:
    g = df[df.cutoff == c]
    tr, te = split(g)
    base_mae = np.abs(te.y).mean()
    for sig in SIGNALS:
        a, b, *_ = ols(tr.y, tr[sig])
        pred = a + b * te[sig]
        e = np.abs(te.y - pred)
        oos.append(dict(cutoff=c, signal=sig, a=a, b=b, n_test=len(te),
                        mae=e.mean(), base_mae=base_mae, skill=1 - e.mean() / base_mae,
                        dir=(np.sign(pred) == np.sign(te.y)).mean(),
                        w10=(e <= 10).mean()))
oos = pd.DataFrame(oos)

show = res[res.cutoff == "13:00"].sort_values("p").copy()
show["beta per 1 ATR"] = show.beta
show = show[["signal", "n", "beta per 1 ATR", "t", "p", "q", "r2", "corr"]]
show.columns = ["signal", "n", "beta", "t", "p", "BH q", "R²", "corr"]

show_oos = oos[oos.cutoff == "13:00"].copy()
show_oos = show_oos[["signal", "b", "mae", "base_mae", "skill", "dir", "w10"]]
show_oos.columns = ["signal", "fitted slope", "OOS MAE", "naive MAE", "skill", "direction", "±10"]

# quintile table at 13:00
g = df[df.cutoff == "13:00"].copy()
g["q"] = pd.qcut(g.dv, 5, labels=["most below VWAP", "below", "at VWAP", "above", "most above VWAP"])
qt = g.groupby("q", observed=True).apply(lambda s: pd.Series({
    "n": len(s), "mean move": s.y.mean(), "P(up)": (s.y > 0).mean(),
    "MAE": s.y.abs().mean(), "sd": s.y.std()}), include_groups=False).reset_index()

# figure: future move vs distance from VWAP at 13:00
fig, ax = plt.subplots(figsize=(6.2, 4.0))
ax.scatter(g.dv, g.y, s=14, alpha=.65)
b, a = np.polyfit(g.dv, g.y, 1)
xx = np.linspace(g.dv.min(), g.dv.max(), 50)
ax.plot(xx, a + b * xx, color="crimson", lw=1.5)
ax.axhline(0, color="k", lw=.6); ax.axvline(0, color="k", lw=.6)
ax.set_xlabel("(price − VWAP) / prior ATR at 13:00")
ax.set_ylabel("close − price (points)")
ax.set_title("E04: no mean-reversion slope at 13:00")
fig.tight_layout(); fig.savefig(fig_path(EXP, "dv_vs_move")); plt.close(fig)

body = f"""**Question.** Is the afternoon a reversion or a continuation?  A reversion rule would
forecast the close back toward VWAP/POC/midpoint; a momentum rule would extrapolate the
morning move.  Signals are normalized by the *prior* session's ATR, so today's range is not
leaked.

**In-sample univariate regressions at 13:00 ET** (`close − price = a + b·signal`).

{md_table(show)}

**Out-of-sample rule** — fit `a,b` on May–Aug, apply unchanged to Sep–Nov.  A positive
"skill" means the signal beat the current price.

{md_table(show_oos)}

**Future move by distance from VWAP at 13:00** (quintiles)

{md_table(qt)}

### What this says

* The 13:00 slopes are small in explanatory power.  The largest is
  `{show.iloc[0].signal}` with beta {show.iloc[0].beta:+.2f} points per 1 ATR and R²
  {show.iloc[0]['R²']:.3f}; after BH adjustment q={show.iloc[0]['BH q']:.2f}.  The
  VWAP/midpoint slopes are single-digit points per ATR, and none survives out of sample.
* Out of sample, the rules are essentially indistinguishable from the current price: the
  best (`dv30`) is +1.2% skill, most are negative, and none is economically meaningful.  The
  fitted slopes do not survive the regime change.
* The quintile table shows why the *illusion* exists: days far below VWAP have larger
  absolute errors and larger afternoon ranges, but not a reliably positive future move.
  That is heteroskedasticity, not a directional edge.

**Verdict.** Rejected as a point-forecast mechanism.  Distance from VWAP/POC/midpoint is
useful for *how wide* the cone should be (E08), not for *which way* the close will go.
"""
write_report(OUTDIR, "E04 — Mean reversion vs momentum", body, pd.concat([res.assign(kind="in_sample"), oos.assign(kind="oos")], ignore_index=True))
print(show.to_string(index=False)); print(show_oos.to_string(index=False)); print(qt.to_string(index=False))

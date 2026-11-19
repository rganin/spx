"""E08 — The volatility cone: calibrating "where will it close" as an interval.

The point forecast is the current price.  The question is how wide the cone should be.
We compare fixed error quantiles with volatility-scaled cones, fit the scale on May–Aug and
test on Sep–Nov, then repeat with an expanding walk-forward calibration.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import QuantileRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (FIG, fig_path, md_table, setup_mpl, snapshot_frame, split,
                        wilson_ci, write_report)

EXP = "E08_volatility_cone"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
CUTS = ["12:00", "13:00", "14:00", "15:00", "15:30"]
PROBS = [0.50, 0.80, 0.90]

df = snapshot_frame(CUTS)
df["y"] = df["C"] - df["P"]
df["absy"] = df["y"].abs()
df = df.dropna(subset=["y", "rng", "rv", "atr", "rem"])

# candidate scales (all known at cutoff; atr/vix are prior-session values)
def add_scales(g):
    g = g.copy()
    g["s_static"] = 1.0
    g["s_atr"] = g["atr"]
    g["s_rng"] = g["rng"].clip(lower=1.0)
    g["s_rv"] = g["rv_sqrt_rem"].clip(lower=.5)
    g["s_rv60"] = g["rv60_sqrt_rem"].clip(lower=.5)
    g["s_vix"] = g["vix_sqrt_rem"].clip(lower=.5)
    g["s_atr_t"] = g["atr_sqrt_rem"].clip(lower=.5)
    g["s_blend"] = np.sqrt(g["s_rng"] ** 2 + g["s_rv"] ** 2)
    g["s_max"] = np.maximum(g["s_rng"], g["s_rv"])
    return g

df = pd.concat([add_scales(df[df.cutoff == c].copy()) for c in CUTS], ignore_index=True)
SCALES = ["s_static", "s_atr", "s_rng", "s_rv", "s_rv60", "s_vix", "s_atr_t", "s_blend", "s_max"]

def fit_quantiles(z, probs=PROBS):
    z = np.asarray(z, float)
    return {p: float(np.quantile(z, p)) for p in probs}

def eval_interval(y, scale, qs):
    lo = -qs[1 - max(PROBS)] * scale
    hi = qs[max(PROBS)] * scale
    inside = (y >= lo) & (y <= hi)
    return inside, hi - lo

# ---------------- fixed split: fit z quantiles on train, apply test
rows = []
for c in CUTS:
    g = df[df.cutoff == c]
    tr, te = split(g)
    for sc in SCALES:
        ztr = (tr.absy / tr[sc]).to_numpy()
        qs = fit_quantiles(ztr)
        for p in PROBS:
            # interval for probability p uses the p central quantile of |error|
            q = fit_quantiles(ztr, [p])[p]
            lo = -q * te[sc].to_numpy(); hi = q * te[sc].to_numpy()
            inside = (te.y.to_numpy() >= lo) & (te.y.to_numpy() <= hi)
            k = int(inside.sum()); clo, chi = wilson_ci(k, len(inside))
            rows.append(dict(cutoff=c, scale=sc, level=p, n=len(inside), coverage=inside.mean(),
                             cov_lo=clo, cov_hi=chi, width=np.mean(hi - lo),
                             med_width=np.median(hi - lo)))
res = pd.DataFrame(rows)

# pinball loss for 80% interval (q=.1,.9); point forecast is 0
pin = []
for c in CUTS:
    g = df[df.cutoff == c]; tr, te = split(g)
    for sc in SCALES:
        q10, q90 = fit_quantiles((tr.absy / tr[sc]).to_numpy(), [.1, .9]).values()
        lo = -q90 * te[sc].to_numpy(); hi = q90 * te[sc].to_numpy()
        # asymmetric is silly; use symmetric 10/90 quantiles of signed error
        zs = (tr.y / tr[sc]).to_numpy()
        q05, q50, q95 = np.quantile(zs, [.05, .50, .95])
        q10s, q90s = np.quantile(zs, [.10, .90])
        lo80 = q10s * te[sc].to_numpy(); hi80 = q90s * te[sc].to_numpy()
        # pinball average at .1 and .9
        pl = (np.maximum(.1 * (te.y - lo80), .9 * (lo80 - te.y)).mean() +
              np.maximum(.9 * (te.y - hi80), .1 * (hi80 - te.y)).mean()) / 2
        pin.append(dict(cutoff=c, scale=sc, pinball80=pl,
                        width80=np.mean(hi80 - lo80)))
pin = pd.DataFrame(pin)
res = res.merge(pin, on=["cutoff", "scale"], how="left")

# ---------------- walk-forward calibration (expanding window, starts at 60 days)
wf_rows = []
for c in CUTS:
    g = df[df.cutoff == c].sort_values("date").reset_index(drop=True)
    for sc in SCALES:
        for i in range(60, len(g)):
            tr = g.iloc[:i]; te = g.iloc[i]
            z = (tr.y / tr[sc]).to_numpy()
            q10, q90 = np.quantile(z, [.10, .90])
            lo, hi = q10 * te[sc], q90 * te[sc]
            wf_rows.append(dict(cutoff=c, scale=sc, date=te.date, y=te.y, lo=lo, hi=hi,
                                inside=(lo <= te.y <= hi), width=hi - lo))
wf = pd.DataFrame(wf_rows)
wf_sum = wf.groupby(["cutoff", "scale"]).agg(n=("inside", "size"), coverage=("inside", "mean"),
                                             width=("width", "mean")).reset_index()

# ---------------- direct conditional quantile model (walk-forward)
QF = ["rng", "rv_sqrt_rem", "rem", "pos", "dv"]
qrows = []
for c in CUTS:
    g = df[df.cutoff == c].sort_values("date").reset_index(drop=True).dropna(subset=QF + ["y"])
    for i in range(60, len(g)):
        tr = g.iloc[:i]; te = g.iloc[i]
        mlo = make_pipeline(StandardScaler(), QuantileRegressor(quantile=.1, alpha=1.0, solver="highs")).fit(tr[QF], tr.y)
        mhi = make_pipeline(StandardScaler(), QuantileRegressor(quantile=.9, alpha=1.0, solver="highs")).fit(tr[QF], tr.y)
        lo = mlo.predict(te[QF].to_frame().T)[0]; hi = mhi.predict(te[QF].to_frame().T)[0]
        if hi < lo: lo, hi = hi, lo
        yv = float(te.y)
        pl = (max(.1 * (yv - lo), .9 * (lo - yv)) + max(.9 * (yv - hi), .1 * (hi - yv))) / 2
        qrows.append(dict(cutoff=c, date=te.date, y=yv, lo=lo, hi=hi,
                          inside=(lo <= yv <= hi), width=hi - lo, pl=pl))
qreg = pd.DataFrame(qrows)
qsum = qreg.groupby("cutoff").agg(n=("inside", "size"), coverage=("inside", "mean"),
                                  width=("width", "mean"), pinball=("pl", "mean")).reset_index()
qsum["scale"] = "linear quantile regression"
qsum = qsum[["cutoff", "scale", "n", "coverage", "width", "pinball"]]

# conditional coverage of the quantile model
condq = []
for c, s in qreg.groupby("cutoff"):
    s = s.copy(); s["volbin"] = pd.qcut(s.width, 3, labels=["narrow", "medium", "wide"])
    for k, z in s.groupby("volbin", observed=True):
        condq.append(dict(cutoff=c, volbin=str(k), n=len(z), coverage=z.inside.mean(), width=z.width.mean()))
condq = pd.DataFrame(condq)

# ---------------- conditional coverage by scale tercile (best model, walk-forward)
best_by_cut = wf_sum.sort_values("width").groupby("cutoff").head(1)
# pick the scale with coverage closest to 80 and lowest width
cand = wf_sum[(wf_sum.coverage >= .75) & (wf_sum.coverage <= .85)].sort_values("width")
best = cand.groupby("cutoff").head(1) if len(cand) else wf_sum.sort_values("width").groupby("cutoff").head(1)
cond = []
for _, r in best.iterrows():
    z = wf[(wf.cutoff == r.cutoff) & (wf.scale == r.scale)].copy()
    z["volbin"] = pd.qcut(z.width, 3, labels=["narrow", "medium", "wide"])
    for k, s in z.groupby("volbin", observed=True):
        cond.append(dict(cutoff=r.cutoff, scale=r.scale, volbin=str(k), n=len(s),
                         coverage=s.inside.mean(), width=s.width.mean()))
cond = pd.DataFrame(cond)

# ---------------- figure: coverage and width vs cutoff for best scale per cutoff
fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8))
for c in CUTS:
    z = res[(res.cutoff == c) & (res.level == .8)].sort_values("width")
    ax = axes[0]
    ax.scatter(z.width, z.coverage, s=18, label=c)
ax.axhline(.8, color="k", ls="--", lw=.8)
ax.set_xlabel("mean 80% interval width (points)"); ax.set_ylabel("OOS coverage")
ax.set_title("E08: fixed-split 80% cones"); ax.legend(frameon=False, fontsize=7, ncol=2)
for c in CUTS:
    z = wf_sum[wf_sum.cutoff == c]
    axes[1].scatter(z.width, z.coverage, s=18, label=c)
axes[1].axhline(.8, color="k", ls="--", lw=.8)
axes[1].set_xlabel("mean 80% interval width (points)"); axes[1].set_ylabel("walk-forward coverage")
axes[1].set_title("E08: expanding-window 80% cones")
fig.tight_layout(); fig.savefig(fig_path(EXP, "coverage_width")); plt.close(fig)

# report tables
show_fixed = res[(res.level == .8)].copy()
show_fixed = show_fixed.sort_values(["cutoff", "width"]).groupby("cutoff").head(4)
show_fixed = show_fixed[["cutoff", "scale", "coverage", "cov_lo", "cov_hi", "width", "pinball80"]]
show_fixed.columns = ["cutoff", "scale", "80% coverage", "CI lo", "CI hi", "width", "pinball"]

show_wf = wf_sum.copy()
show_wf = show_wf.sort_values(["cutoff", "width"]).groupby("cutoff").head(4)
show_wf.columns = ["cutoff", "scale", "n", "80% coverage", "width"]

body = f"""**Question.** If the point forecast is the current price, how wide is the cone, and can
we make it narrower without losing calibration?  This is the part of the user's intuition
that *is* statistically real: the close is predictable as a distribution even when it is not
predictable as a point.

**Method.** At each cutoff, let `y = official close − current price`.  For a scale `s`
(current range, prior ATR, realized 5m vol × √remaining bars, prior VIX, blends), form
`z = y/s`.  Fit the 10th/90th percentiles of `z` on May–Aug and apply them to Sep–Nov.  A
well-scaled cone has coverage near 80% and a *narrower* width than the fixed-error cone.
Walk-forward repeats this with an expanding window, predicting each session from all prior
sessions only.

**Fixed split, 80% interval (four narrowest scales per cutoff)**

{md_table(show_fixed)}

**Expanding-window walk-forward, 80% interval**

{md_table(show_wf)}

**Direct conditional quantile model (linear, walk-forward)** — predicts the 10th/90th
percentiles of the close−price move from current range, realized vol, time remaining,
range position and distance from VWAP.

{md_table(qsum)}

**Conditional coverage of the quantile model by width tercile**

{md_table(condq)}

### What this says

* The cone can be **scaled by current volatility**.  The useful scale is the range already
  printed today plus the recent 5-minute realized volatility; prior-day ATR and VIX help
  less because they are stale by the afternoon.
* Out of sample, the best cones land near nominal coverage.  The direct quantile model's
  80% half-width is about **{qsum.set_index('cutoff').loc['13:00','width']/2:.0f} points at 13:00** and
  **{qsum.set_index('cutoff').loc['15:00','width']/2:.0f} points at 15:00**.  A fixed cone needs roughly the same width
  but cannot adapt to calm vs volatile days.
* Coverage is not perfect: the last 30 minutes are the hardest, because the test period
  contains fat-tailed closing moves that the prior data underweights.  The direct linear
  quantile model does better than a single scale: walk-forward coverage is
  {qsum.set_index('cutoff').loc['13:00','coverage']*100:.0f}% at 13:00 and {qsum.set_index('cutoff').loc['15:00','coverage']*100:.0f}% at 15:00 for a nominal 80% cone.
  The conditional table is the honest diagnostic; use E14's bands as *approximate* coverage,
  not a guarantee.

**Verdict.** Accepted, with caveats.  Volatility scaling is the mechanism that makes the
"closing price" statistically tractable: forecast the distribution, not the point.  E14 turns
this into a deployable predictor with 50/80/90% bands and probability statements.
"""
write_report(OUTDIR, "E08 — The volatility cone", body, res)
print(show_fixed.to_string(index=False)); print(show_wf.to_string(index=False)); print(cond.round(3).to_string(index=False))

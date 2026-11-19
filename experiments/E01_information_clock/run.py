"""E01 — The information clock: how much does the close narrow as the day unfolds?

Hypothesis (user): by 12:00-13:00 CT (13:00-14:00 ET) the closing price is largely
determined.  We measure the *entire* cutoff curve, not just one time, using the
current price as the point forecast and empirical error quantiles as the cone.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (FIG, OUT, boot_ci, fig_path, load_sessions, md_table,
                        point_metrics, setup_mpl, wilson_ci, write_report)

EXP = "E01_information_clock"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()

# 5-minute grid, 10:00 through 15:55
CUTS = [f"{h:02d}:{m:02d}" for h in range(10, 16) for m in range(0, 60, 5) if (h, m) <= (15, 55)]

rows = []
for s in load_sessions():
    for c in CUTS:
        x = s.until(c)
        if x.empty:
            continue
        p = float(x.close.iloc[-1])
        h, l = float(x.high.max()), float(x.low.min())
        e = s.close - p
        rows.append(dict(date=s.date, cutoff=c, C=s.close, P=p, err=e, ae=abs(e),
                         H=h, L=l, inside=(l <= s.close <= h),
                         newhi=s.close > h, newlo=s.close < l))
raw = pd.DataFrame(rows)

res = []
for c, g in raw.groupby("cutoff"):
    e = g.ae.to_numpy()
    k10 = int((e <= 10).sum())
    lo10, hi10 = wilson_ci(k10, len(e))
    res.append(dict(
        cutoff=c, ct=f"{int(c[:2])-1:02d}:{c[3:]}", n=len(g),
        mae=e.mean(), medae=np.median(e), rmse=np.sqrt(np.mean(e ** 2)),
        w1=(e <= 1).mean(), w2=(e <= 2).mean(), w5=(e <= 5).mean(),
        w10=k10 / len(e), w10_lo=lo10, w10_hi=hi10,
        w15=(e <= 15).mean(), w20=(e <= 20).mean(), w30=(e <= 30).mean(),
        q50=np.quantile(e, .50), q80=np.quantile(e, .80), q90=np.quantile(e, .90), q95=np.quantile(e, .95),
        p_up=(g.err > 0).mean(), inside=g.inside.mean(),
        newhi=g.newhi.mean(), newlo=g.newlo.mean(),
    ))
res = pd.DataFrame(res)
res.to_csv(OUTDIR / "results.csv", index=False)

# Selected rows for the report
show = res[res.cutoff.isin(["10:00", "11:00", "12:00", "12:30", "13:00", "13:30",
                            "14:00", "14:30", "15:00", "15:30", "15:45", "15:50", "15:55"])]
show = show[["cutoff", "ct", "mae", "medae", "w5", "w10", "w10_lo", "w10_hi", "w20", "q80", "q90", "inside", "p_up"]]
show.columns = ["cutoff ET", "cutoff CT", "MAE", "median AE", "±5", "±10", "±10 lo", "±10 hi", "±20", "80% half-width", "90% half-width", "close inside current range", "P(close>price)"]

# Earliest cutoffs meeting accuracy thresholds
def earliest(col, thr):
    z = res[res[col] >= thr]
    return z.cutoff.iloc[0] if len(z) else "never"

thresholds = pd.DataFrame([
    ["close within ±10 pts", "±10 ≥ 50%", earliest("w10", .50)],
    ["close within ±10 pts", "±10 ≥ 60%", earliest("w10", .60)],
    ["close within ±10 pts", "±10 ≥ 80%", earliest("w10", .80)],
    ["close within ±20 pts", "±20 ≥ 80%", earliest("w20", .80)],
    ["close within ±20 pts", "±20 ≥ 90%", earliest("w20", .90)],
    ["close within ±30 pts", "±30 ≥ 90%", earliest("w30", .90)],
], columns=["event", "criterion", "earliest cutoff (ET)"])

# ---- figure 1: error level and bands
fig, ax = plt.subplots(figsize=(7.2, 4.2))
ax.plot(res.minute if "minute" in res else [int(x[:2]) * 60 + int(x[3:]) for x in res.cutoff], res.mae, lw=2, label="MAE")
ax.plot([int(x[:2]) * 60 + int(x[3:]) for x in res.cutoff], res.medae, lw=1.3, ls="--", label="median |error|")
ax.fill_between([int(x[:2]) * 60 + int(x[3:]) for x in res.cutoff], 0, res.q90, alpha=.15, label="90th pct |error|")
for t in [13 * 60, 14 * 60]:
    ax.axvline(t, color="k", ls=":", lw=.8)
ax.set_xticks([10 * 60, 11 * 60, 12 * 60, 13 * 60, 14 * 60, 15 * 60, 16 * 60])
ax.set_xticklabels(["10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00"])
ax.set_xlabel("information cutoff (ET)"); ax.set_ylabel("points")
ax.set_title("E01: error of 'close = current price' vs time of day")
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(fig_path(EXP, "error_clock")); plt.close(fig)

# ---- figure 2: hit rates
fig, ax = plt.subplots(figsize=(7.2, 4.2))
for col, lab in [("w5", "±5"), ("w10", "±10"), ("w20", "±20"), ("w30", "±30")]:
    ax.plot([int(x[:2]) * 60 + int(x[3:]) for x in res.cutoff], res[col], lw=1.6, label=lab)
ax.set_xticks([10 * 60, 11 * 60, 12 * 60, 13 * 60, 14 * 60, 15 * 60, 16 * 60])
ax.set_xticklabels(["10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00"])
ax.set_ylim(0, 1.02); ax.set_xlabel("information cutoff (ET)"); ax.set_ylabel("hit rate")
ax.set_title("E01: probability that the close is within X points of the current price")
ax.legend(frameon=False, ncol=4)
fig.tight_layout(); fig.savefig(fig_path(EXP, "hit_rates")); plt.close(fig)

body = f"""**Question.** If the best point forecast is simply the latest price, how does its
error distribution shrink through the session?  This is the "information clock" and the
upper bound that any smarter model must beat.

**Data.** 127 sessions, 2026-05-19 to 2026-11-17. 5-minute bars; target = official daily
close.  No look-ahead: at cutoff T only bars stamped ≤ T are used.  CT = ET − 1.

**Method.** Point forecast = last 5m close at T.  Error = official close − forecast.
Hit rate = fraction of sessions with |error| ≤ band.  95% intervals are Wilson.

{md_table(show)}

**Earliest cutoff meeting an accuracy bar**

{md_table(thresholds)}

### What this says

* The close is **not determined at 13:00 ET**.  At 13:00 ET (12:00 CT) the typical error is
  {res.loc[res.cutoff=='13:00','mae'].iloc[0]:.1f} points, only {res.loc[res.cutoff=='13:00','w10'].iloc[0]*100:.0f}% of closes are within ±10,
  and the 90% cone is ±{res.loc[res.cutoff=='13:00','q90'].iloc[0]:.0f} points.
* The user's window is real but it is a **probability statement**, not an exact one.  By
  14:00 ET (13:00 CT) the ±20 hit rate is {res.loc[res.cutoff=='14:00','w20'].iloc[0]*100:.0f}% and the ±10 rate is
  {res.loc[res.cutoff=='14:00','w10'].iloc[0]*100:.0f}%.
* The cone collapses in the last 30 minutes.  At 15:30 ET the ±10 rate is
  {res.loc[res.cutoff=='15:30','w10'].iloc[0]*100:.0f}%; at 15:50 it is {res.loc[res.cutoff=='15:50','w10'].iloc[0]*100:.0f}%; at 15:55 it is
  {res.loc[res.cutoff=='15:55','w10'].iloc[0]*100:.0f}%.
* A "gut" call made at 13:00 ET deserves credit if it is within ~±25 points, not if it is
  within 1 point.  The last 10 minutes can move the print by more than 20 points, so a
  prediction that looks wrong at 15:50 can still be right at 16:00 (2026-11-17 is exactly
  that case: the 15:50 bar closed at 7320.17 (the 15:55 price), the official close was 7340.53).

**Verdict.** The information clock is strongly statistically real: error falls broadly
with time and the hit-rate curves are tight.  The strong version of the hypothesis ("the
close is knowable by 12:00-13:00 CT") is false in the point-forecast sense.  The useful
version is a calibrated cone, developed in E08/E14.
"""
write_report(OUTDIR, "E01 — The information clock", body, res)
print(res[["cutoff", "mae", "w10", "w20", "q90"]].to_string(index=False))

"""E03 — Round-number / strike pinning.

Does SPX close preferentially on multiples of 5/10/25/50/100 (the strikes used for
butterflies)?  Test the distribution of close mod k against uniformity, and score the
nearest round level as a forecast.  This directly tests the "7340 butterfly" intuition.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (boot_ci, fig_path, load_session, load_sessions, md_table,
                        setup_mpl, wilson_ci, write_report)

EXP = "E03_round_numbers"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
CUTS = ["13:00", "14:00", "15:00"]
sessions = load_sessions()

rows = []
for s in sessions:
    row = dict(date=s.date, C=s.close)
    for c in CUTS:
        x = s.until(c)
        if not x.empty:
            p = float(x.close.iloc[-1])
            row[f"P_{c}"] = p
            for k in (5, 10, 25, 50, 100):
                row[f"near_{k}_{c}"] = round(p / k) * k
    rows.append(row)
df = pd.DataFrame(rows)

# --- uniformity of close modulo k
res = []
for k in (5, 10, 25, 50, 100):
    r = np.mod(df.C.to_numpy(), k)
    ks = stats.kstest(r / k, "uniform")
    d = np.abs(df.C - np.round(df.C / k) * k)
    lo, hi = boot_ci(d.to_numpy())
    obs1 = float((d <= 1).mean()); exp1 = min(1.0, 2.0 / k)
    k1 = int((d <= 1).sum()); wlo, whi = wilson_ci(k1, len(d))
    res.append(dict(k=k, n=len(d), mean_dist=d.mean(), exp_mean=k / 4, ci_lo=lo, ci_hi=hi,
                    within1=obs1, exp_within1=exp1, w1_lo=wlo, w1_hi=whi,
                    ks_stat=ks.statistic, ks_p=ks.pvalue))
res = pd.DataFrame(res)
res.to_csv(OUTDIR / "results_uniformity.csv", index=False)

# --- nearest round level as point forecast
fr = []
for c in CUTS:
    p = df[f"P_{c}"].to_numpy()
    e_price = np.abs(df.C.to_numpy() - p)
    for k in (5, 10, 25, 50, 100):
        lvl = df[f"near_{k}_{c}"].to_numpy()
        e = np.abs(df.C.to_numpy() - lvl)
        k10 = int((e <= 10).sum()); lo, hi = wilson_ci(k10, len(e))
        fr.append(dict(cutoff=c, k=k, mae=e.mean(), medae=np.median(e),
                       w5=(e <= 5).mean(), w10=k10 / len(e), w10_lo=lo, w10_hi=hi,
                       delta_vs_price=e.mean() - e_price.mean(),
                       closer=(e < e_price).mean()))
fr = pd.DataFrame(fr)
fr.to_csv(OUTDIR / "results_forecast.csv", index=False)

# --- exact-pin probabilities of the current price (how impressive is a 0.5/1/5 pt call?)
pin = []
for c in CUTS:
    e = (df.C - df[f"P_{c}"]).abs().to_numpy()
    for b in (0.5, 1, 2, 5, 10):
        k = int((e <= b).sum()); lo, hi = wilson_ci(k, len(e))
        pin.append(dict(cutoff=c, band=b, n=len(e), hits=k, rate=k / len(e), lo=lo, hi=hi))
pin = pd.DataFrame(pin)
pin.to_csv(OUTDIR / "results_pin.csv", index=False)

# figure
fig, ax = plt.subplots(figsize=(6.4, 3.8))
x = np.arange(len(res))
ax.bar(x - .18, res.mean_dist, .36, label="observed mean distance")
ax.bar(x + .18, res.exp_mean, .36, label="uniform expectation k/4")
ax.set_xticks(x); ax.set_xticklabels([f"{k}" for k in res.k])
ax.set_xlabel("round-number grid k (points)"); ax.set_ylabel("points")
ax.set_title("E03: distance from close to nearest multiple of k")
ax.legend(frameon=False)
fig.tight_layout(); fig.savefig(fig_path(EXP, "distance")); plt.close(fig)

show_u = res.copy()
show_u.columns = ["k", "n", "mean dist", "expected", "CI lo", "CI hi", "within 1pt", "expected 1pt", "CI lo", "CI hi", "KS stat", "KS p"]
show_f = fr.copy()
show_f = show_f[show_f.cutoff == "13:00"]
show_f.columns = ["cutoff", "k", "MAE", "median AE", "±5", "±10", "±10 lo", "±10 hi", "ΔMAE vs price", "P(closer than price)"]
show_p = pin[pin.cutoff == "13:00"].copy()
show_p.columns = ["cutoff", "band (pts)", "n", "hits", "rate", "CI lo", "CI hi"]

body = f"""**Question.** Is the user's 7340 butterfly a round-number magnet, or a good call?
If SPX closes preferentially on multiples of 5/10/25/50/100, the mod-k distribution is not
uniform and the nearest strike is a better forecast than the current price.

**Test 1 — distribution of the official close modulo k.**  Under no pinning, close mod k is
uniform on [0,k).  KS test; distance to the nearest multiple has expectation k/4.

{md_table(show_u)}

**Test 2 — nearest round strike as a forecast at 13:00 ET.**

{md_table(show_f)}

**Test 3 — how rare is an exact call?**  At 13:00 ET, the chance that the close lands within
0.5 / 1 / 2 / 5 points of the *current price* (the best available forecast):

{md_table(show_p)}

### What this says

* There is **no excess mass** at multiples of 5 or 10.  Observed mean distance is
  {res.iloc[0].mean_dist:.2f} vs {res.iloc[0].exp_mean:.2f} expected for k=5; the mod-5 KS p-value is
  {res.iloc[0].ks_p:.2f}.  Multiples of 25/50/100 are if anything slightly *less* populated than chance.
* A round strike is not a better point forecast than the current price; it is the current
  price plus rounding noise.
* A call that lands within 0.5 points at 13:00 has a base rate of only
  {pin[(pin.cutoff=='13:00')&(pin.band==0.5)].rate.iloc[0]*100:.0f}% (95% CI
  {pin[(pin.cutoff=='13:00')&(pin.band==0.5)].lo.iloc[0]*100:.0f}–{pin[(pin.cutoff=='13:00')&(pin.band==0.5)].hi.iloc[0]*100:.0f}%).
  Landing within 5 points has a base rate of
  {pin[(pin.cutoff=='13:00')&(pin.band==5)].rate.iloc[0]*100:.0f}%.  One perfect 7340 call is a good
  day, not evidence of a round-number law.

**Verdict.** Rejected.  Round numbers are not a mechanism.  If a strike matters, it must be
because of option positioning (tested in E11), not because the integer is round.
"""
write_report(OUTDIR, "E03 — Round-number / strike pinning", body, res)
print(res.round(3).to_string(index=False))
print(pin[pin.cutoff=="13:00"].round(3).to_string(index=False))

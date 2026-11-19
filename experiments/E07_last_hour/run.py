"""E07 — The last hour and the closing auction.

Does the last hour revert to VWAP/POC/midpoint, or continue?  How big is the closing-auction
move (15:59→16:00), and is it predictable from the day's direction?  This separates the
"last 10 minutes" story (E06) from the broader end-of-day structure.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (boot_ci, fig_path, load_sessions, md_table, poc, prev_daily_row,
                        setup_mpl, wilson_ci, write_report)

EXP = "E07_last_hour"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()

# 5m, all 127: last 30/60 min
rows = []
for s in load_sessions():
    b = s.bars
    for cutoff, bar in [("15:00", "14:55"), ("15:30", "15:25")]:
        p = float(b[b.time == bar].close.iloc[0])
        x = b[b.end <= int(cutoff[:2]) * 60 + int(cutoff[3:])]
        hi, lo = float(x.high.max()), float(x.low.min())
        tp = (x.high + x.low + x.close) / 3
        rows.append(dict(date=s.date, cutoff=cutoff, C=s.close, P=p,
                         r=s.close - p, pos=(p - lo) / (hi - lo) if hi > lo else .5,
                         gapV=float(tp.mean()) - p, gapM=(hi + lo) / 2 - p, gapP=poc(x) - p,
                         atr=float(prev_daily_row(s.date)["atr14"])))
df = pd.DataFrame(rows)
df.to_csv(OUTDIR / "last_hour.csv", index=False)

reg = []
for cutoff in ["15:00", "15:30"]:
    g = df[df.cutoff == cutoff]
    for col, lab in [("gapV", "VWAP"), ("gapM", "midpoint"), ("gapP", "POC")]:
        x = (g[col] / g.atr).to_numpy(); y = g.r.to_numpy()
        b = np.polyfit(x, y, 1)[0]
        reg.append(dict(cutoff=cutoff, anchor=lab, beta_per_atr=b, corr=np.corrcoef(x, y)[0, 1],
                        p=stats.linregress(x, y).pvalue))
reg = pd.DataFrame(reg)

rules = []
for cutoff in ["15:00", "15:30"]:
    g = df[df.cutoff == cutoff]
    for lab, s, sign in [("short top 20%", g[g.pos >= .8], -1),
                         ("long bottom 20%", g[g.pos <= .2], 1),
                         ("middle 60%", g[(g.pos > .2) & (g.pos < .8)], 1)]:
        pnl = sign * s.r
        k = int((pnl > 0).sum()); lo, hi = wilson_ci(k, len(pnl))
        rules.append(dict(cutoff=cutoff, rule=lab, n=len(pnl), mean=pnl.mean(), median=pnl.median(),
                          hit=k / len(pnl), ci_lo=lo, ci_hi=hi,
                          t_p=stats.ttest_1samp(pnl, 0).pvalue if len(pnl) > 2 else np.nan))
rules = pd.DataFrame(rules)

# 1m, 65: last 5 min and closing auction
au = []
for s in load_sessions(with_1m=True):
    b = s.bars1m
    if b is None or not (b.time == "16:00").any():
        continue
    def px(t): return float(b[b.time == t].open.iloc[0])
    p1555, p1559 = px("15:55"), px("15:59")
    au.append(dict(date=s.date, auction=s.close - p1559, last5=s.close - p1555,
                   day=s.close - float(b.open.iloc[0]), up_day=s.close > float(b.open.iloc[0])))
au = pd.DataFrame(au)
au.to_csv(OUTDIR / "auction.csv", index=False)

def desc(x):
    lo, hi = boot_ci(x)
    return dict(n=len(x), mean=x.mean(), median=np.median(x), sd=x.std(ddof=1),
                ci_lo=lo, ci_hi=hi, p_up=(x > 0).mean())

aud = pd.DataFrame([dict(window="closing auction (15:59→16:00)", **desc(au.auction)),
                    dict(window="last 5 minutes (15:55→16:00)", **desc(au.last5))])
au_split = pd.DataFrame([
    dict(period="up days", n=int(au.up_day.sum()), auction_mean=au[au.up_day].auction.mean(),
         auction_p_up=(au[au.up_day].auction > 0).mean()),
    dict(period="down days", n=int((~au.up_day).sum()), auction_mean=au[~au.up_day].auction.mean(),
         auction_p_up=(au[~au.up_day].auction > 0).mean()),
])
corr_au = np.corrcoef(au.day, au.auction)[0, 1]
corr_5 = np.corrcoef(au.day, au.last5)[0, 1]

# figure: last-hour extreme rule and auction distribution
fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.7))
z = rules[rules.cutoff == "15:00"]
axes[0].bar(z.rule, z["mean"], color=["#e34a33" if "top" in r else "#2b8cbe" if "bottom" in r else "#bdbdbd" for r in z.rule])
axes[0].set_ylabel("mean points (direction-adjusted)")
axes[0].set_title("E07: last-hour extreme rules at 15:00")
axes[0].tick_params(axis="x", rotation=15)
axes[1].hist(au.auction, bins=16, color="#74a9cf", edgecolor="white")
axes[1].axvline(0, color="k", lw=.8)
axes[1].set_xlabel("15:59→16:00 (points)"); axes[1].set_title("E07: closing auction")
fig.tight_layout(); fig.savefig(fig_path(EXP, "last_hour")); plt.close(fig)

show_reg = reg.copy(); show_reg.columns = ["cutoff", "anchor", "beta (pts per ATR)", "corr", "p"]
show_rules = rules.copy(); show_rules.columns = ["cutoff", "rule", "n", "mean", "median", "hit", "CI lo", "CI hi", "t p"]
show_au = aud.copy(); show_au.columns = ["window", "n", "mean", "median", "sd", "CI lo", "CI hi", "P(up)"]

body = f"""**Question.** Is the last hour a reversion window?  Does the closing auction systematically
push the print toward or away from the day's direction?  This is the bridge between the
13:00 forecast and the 16:00 print.

**Reversion regressions** — last-hour move on distance from anchor, in prior-ATR units

{md_table(show_reg)}

**Extreme rules at 15:00 / 15:30**

{md_table(show_rules)}

**Closing auction and last 5 minutes (1-minute, n=65)**

{md_table(show_au)}

**Auction by day direction**

{md_table(au_split)}

### What this says

* The last-hour slopes are **positive**, i.e. slightly *momentum*, not reversion: if price
  is above VWAP at 15:00 it tends to keep drifting up.  The correlations are 0.12–0.17 and
  economically small (a 1-ATR stretch is worth ~6–12 points).
* The 15:00 "short the top 20%" rule makes {rules[(rules.cutoff=='15:00')&(rules.rule=='short top 20%')]["mean"].iloc[0]:+.1f} points
  with a hit rate of {rules[(rules.cutoff=='15:00')&(rules.rule=='short top 20%')].hit.iloc[0]*100:.0f}%; the bottom does not mirror it
  ({rules[(rules.cutoff=='15:00')&(rules.rule=='long bottom 20%')]["mean"].iloc[0]:+.1f} points).  The late-day fade is therefore a
  **final-minutes** effect (E06), not a last-hour law.
* The closing auction itself is small: mean **{au.auction.mean():+.2f} points**, sd {au.auction.std():.1f},
  with a negative correlation to the day's move ({corr_au:+.2f}).  On up days the auction is
  {au[au.up_day].auction.mean():+.2f} points on average; on down days {au[~au.up_day].auction.mean():+.2f}.  That is the
  "fade the day into the close" effect, but it is only a fraction of a point on average.
* The last 5 minutes are more interesting: mean {au.last5.mean():+.2f}, sd {au.last5.std():.1f}, and a
  **positive** correlation with the day ({corr_5:+.2f}) — momentum, not reversion, at the 5-minute
  scale.  The sign flips only in the final auction print.

**Verdict.** Rejected as a last-hour reversion mechanism.  The end-of-day structure is:
slight momentum over 30–60 minutes, a noisy last 5 minutes, and a tiny mean-reverting
auction print.  None of it is strong enough to move the point forecast.
"""
write_report(OUTDIR, "E07 — The last hour and the closing auction", body, rules)
print(show_reg.round(3).to_string(index=False)); print(show_rules.round(3).to_string(index=False)); print(show_au.round(2).to_string(index=False)); print(au_split.round(2).to_string(index=False))

"""E13 — Gaps, prior-day levels and fill probabilities.

A different kind of "area": yesterday's close/high/low.  We test whether gaps fill, how
often the close stays on the gap side, and whether prior-day levels attract the close.
These are event probabilities, not point forecasts.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, fisher_exact

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (fig_path, load_sessions, md_table, prev_daily_row, setup_mpl,
                        wilson_ci, write_report)

EXP = "E13_gaps"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()

rows = []
for s in load_sessions():
    pr = prev_daily_row(s.date)
    if not len(pr) or not np.isfinite(pr.get("close", np.nan)):
        continue
    pc, ph, pl = float(pr["close"]), float(pr["high"]), float(pr["low"])
    o = float(s.bars.open.iloc[0])
    gap = o - pc
    direction = "up" if gap > 0 else ("down" if gap < 0 else "flat")
    filled_bar = None
    for _, r in s.bars.iterrows():
        if (direction == "up" and r.low <= pc) or (direction == "down" and r.high >= pc):
            filled_bar = r.end
            break
    # fill by 13:00
    fill_1300 = filled_bar is not None and filled_bar <= 13 * 60
    rows.append(dict(date=s.date, C=s.close, O=o, prev_close=pc, prev_hi=ph, prev_lo=pl,
                     gap=gap, gap_pct=gap / pc, direction=direction,
                     filled=filled_bar is not None, fill_1300=fill_1300,
                     fill_min=filled_bar,
                     close_above_pc=s.close > pc, close_below_pc=s.close < pc,
                     close_inside_prev=(pl <= s.close <= ph),
                     close_above_ph=s.close > ph, close_below_pl=s.close < pl))
df = pd.DataFrame(rows)
df.to_csv(OUTDIR / "sessions.csv", index=False)

res = []
for direction in ["up", "down"]:
    g = df[df.direction == direction]
    for label, col in [("touched prior close at any time", "filled"),
                       ("touched prior close by 13:00", "fill_1300")]:
        k = int(g[col].sum()); lo, hi = wilson_ci(k, len(g))
        p = binomtest(k, len(g), .5).pvalue
        res.append(dict(gap=direction, event=label, n=len(g), hits=k, rate=k / len(g),
                        ci_lo=lo, ci_hi=hi, p_vs_50=p))
    k = int(g.close_above_pc.sum()) if direction == "up" else int(g.close_below_pc.sum())
    lo, hi = wilson_ci(k, len(g))
    res.append(dict(gap=direction, event="close stays on gap side of prior close", n=len(g),
                    hits=k, rate=k / len(g), ci_lo=lo, ci_hi=hi,
                    p_vs_50=binomtest(k, len(g), .5).pvalue))
res = pd.DataFrame(res)

# gap size buckets
df["gap_bin"] = pd.cut(df.gap_pct.abs(), [0, .001, .003, .006, 1],
                       labels=["<0.10%", "0.10–0.30%", "0.30–0.60%", ">0.60%"])
buck = df.groupby("gap_bin", observed=True).apply(lambda s: pd.Series({
    "n": len(s), "fill rate": s.filled.mean(), "fill by 13:00": s.fill_1300.mean(),
    "mean gap %": s.gap_pct.mean() * 100}), include_groups=False).reset_index()

# prior-day level events
lev = []
for col, lab in [("close_above_ph", "close above prior high"),
                 ("close_below_pl", "close below prior low"),
                 ("close_inside_prev", "close inside prior range")]:
    k = int(df[col].sum()); lo, hi = wilson_ci(k, len(df))
    lev.append(dict(event=lab, n=len(df), hits=k, rate=k / len(df), ci_lo=lo, ci_hi=hi))
lev = pd.DataFrame(lev)

# 2x2: gap direction vs close side
tab = [[int(((df.direction == "up") & df.close_above_pc).sum()),
        int(((df.direction == "up") & ~df.close_above_pc).sum())],
       [int(((df.direction == "down") & df.close_below_pc).sum()),
        int(((df.direction == "down") & ~df.close_below_pc).sum())]]
_, p_fisher = fisher_exact(tab)

# figure: fill rate by gap bucket
fig, ax = plt.subplots(figsize=(6.4, 3.7))
ax.bar(buck.gap_bin.astype(str), buck["fill rate"], color="#74a9cf")
ax.axhline(.5, color="k", ls="--", lw=.8)
ax.set_ylim(0, 1); ax.set_ylabel("share of gaps filled")
ax.set_title("E13: gap fill rate by opening gap size")
for i, r in buck.iterrows():
    ax.text(i, r["fill rate"] + .02, f"n={int(r['n'])}", ha="center", fontsize=8)
fig.tight_layout(); fig.savefig(fig_path(EXP, "gap_fill")); plt.close(fig)

show = res.copy()
show.columns = ["gap", "event", "n", "hits", "rate", "CI lo", "CI hi", "p vs 50%"]

body = f"""**Question.** Do opening gaps fill?  Does the close stay on the gap side?  Are prior-day
high/low/close meaningful "areas" for the close?

**Method.** Gap = today's open − prior close.  A gap is "filled" if price touches the prior
close at any time.  We also measure fill by 13:00 and whether the official close finishes on
the gap side.  127 sessions.

**Gap events**

{md_table(show)}

**By gap size**

{md_table(buck)}

**Prior-day level events**

{md_table(lev)}

**Gap direction vs close side** — Fisher exact p={p_fisher:.3f}.

### What this says

* Gaps do **not** reliably fill — only {df[df.direction=='up'].filled.mean()*100:.0f}% of up-gaps and
  {df[df.direction=='down'].filled.mean()*100:.0f}% of down-gaps touch the prior close at any point.  The up-gap
  rate is indistinguishable from 50% (p={res[(res.gap=='up')&(res.event=='touched prior close at any time')].p_vs_50.iloc[0]:.2f});
  the down-gap rate is below 50% (p={res[(res.gap=='down')&(res.event=='touched prior close at any time')].p_vs_50.iloc[0]:.2f}).  About
  {df[df.direction=='up'].fill_1300.mean()*100:.0f}% / {df[df.direction=='down'].fill_1300.mean()*100:.0f}% have filled by 13:00, so the
  "fill" is mostly an afternoon event when it happens at all.
* The close stays on the gap side far more often than it fills: an up-gap closes above the
  prior close {df[df.direction=='up'].close_above_pc.mean()*100:.0f}% of the time, a down-gap closes below
  {df[df.direction=='down'].close_below_pc.mean()*100:.0f}%.  Gap direction is a weak trend signal for the day,
  not a magnet.
* Prior-day high/low are not close magnets: only {lev[lev.event=='close inside prior range'].rate.iloc[0]*100:.0f}% of
  closes finish inside yesterday's range; the rest break out.
* Larger gaps are **less** likely to fill, not more: fill rates fall from
  {buck.iloc[0]['fill rate']*100:.0f}% for gaps under 0.10% to {buck.iloc[-1]['fill rate']*100:.0f}% for gaps over 0.60%.
  The common "big gap must fill" rule is not supported.

**Verdict.** Rejected as a "gap fill" law and as a close forecast.  Gaps fill only about
half the time (less for big gaps), while the close usually stays on the gap side; prior-day
levels do not pull the close to them.
"""
write_report(OUTDIR, "E13 — Gaps, prior-day levels and fill probabilities", body, res)
print(show.to_string(index=False)); print(buck.round(3).to_string(index=False)); print(lev.round(3).to_string(index=False))

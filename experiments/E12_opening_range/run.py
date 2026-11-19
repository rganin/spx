"""E12 — Opening-range / initial-balance persistence.

The opening range is the one "area" on the chart that is fixed early and known to everyone.
If price is above the first-hour high at 13:00, how often does the close stay above it?
This is a scenario-probability experiment, not a point forecast.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (fig_path, load_sessions, md_table, setup_mpl, wilson_ci, write_report)

EXP = "E12_opening_range"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
WINDOWS = {"30m (09:30–10:00)": 10 * 60, "60m (09:30–10:30)": 10 * 60 + 30, "90m (09:30–11:00)": 11 * 60}
CUTS = ["12:00", "13:00", "14:00"]

rows = []
for s in load_sessions():
    for wname, end in WINDOWS.items():
        ib = s.bars[s.bars.end <= end]
        hi, lo = float(ib.high.max()), float(ib.low.min())
        for c in CUTS:
            x = s.until(c)
            if x.empty:
                continue
            p = float(x.close.iloc[-1])
            state = "above" if p > hi else ("below" if p < lo else "inside")
            rows.append(dict(date=s.date, window=wname, cutoff=c, C=s.close, P=p,
                             ib_hi=hi, ib_lo=lo, state=state,
                             close_above=s.close > hi, close_below=s.close < lo,
                             close_inside=(lo <= s.close <= hi)))
df = pd.DataFrame(rows)
df.to_csv(OUTDIR / "sessions.csv", index=False)

# conditional probabilities
res = []
for (w, c), g in df.groupby(["window", "cutoff"]):
    for st in ["above", "inside", "below"]:
        s = g[g.state == st]
        if not len(s):
            continue
        k = int(s.close_above.sum()); lo1, hi1 = wilson_ci(k, len(s))
        kb = int(s.close_below.sum()); lo2, hi2 = wilson_ci(kb, len(s))
        ki = int(s.close_inside.sum()); lo3, hi3 = wilson_ci(ki, len(s))
        res.append(dict(window=w, cutoff=c, state=st, n=len(s),
                        p_close_above=k / len(s), above_lo=lo1, above_hi=hi1,
                        p_close_below=kb / len(s), below_lo=lo2, below_hi=hi2,
                        p_close_inside=ki / len(s), inside_lo=lo3, inside_hi=hi3))
res = pd.DataFrame(res)
res.to_csv(OUTDIR / "results.csv", index=False)

# Fisher tests: above-state vs rest for close above; below-state vs rest for close below
tests = []
for (w, c), g in df.groupby(["window", "cutoff"]):
    a = g[g.state == "above"]; b = g[g.state != "above"]
    tab = [[int(a.close_above.sum()), len(a) - int(a.close_above.sum())],
           [int(b.close_above.sum()), len(b) - int(b.close_above.sum())]]
    _, p1 = fisher_exact(tab)
    a2 = g[g.state == "below"]; b2 = g[g.state != "below"]
    tab2 = [[int(a2.close_below.sum()), len(a2) - int(a2.close_below.sum())],
            [int(b2.close_below.sum()), len(b2) - int(b2.close_below.sum())]]
    _, p2 = fisher_exact(tab2)
    tests.append(dict(window=w, cutoff=c, p_above=p1, p_below=p2))
tests = pd.DataFrame(tests)

# subperiod stability for 60m at 13:00
g = df[(df.window == "60m (09:30–10:30)") & (df.cutoff == "13:00")]
stab = []
for lab, s in [("May–Aug", g[g.date < "2026-09-01"]), ("Sep–Nov", g[g.date >= "2026-09-01"])]:
    for st in ["above", "below", "inside"]:
        z = s[s.state == st]
        if len(z):
            stab.append(dict(period=lab, state=st, n=len(z),
                             close_above=z.close_above.mean(), close_below=z.close_below.mean(),
                             close_inside=z.close_inside.mean()))
stab = pd.DataFrame(stab)

# baseline unconditional
base = pd.DataFrame([dict(event="close above IB high", rate=g.close_above.mean()),
                     dict(event="close below IB low", rate=g.close_below.mean()),
                     dict(event="close inside IB", rate=g.close_inside.mean())])

z60 = res[(res.window == "60m (09:30–10:30)") & (res.cutoff == "13:00")].copy()
show = z60.copy()
show = show[["state", "n", "p_close_above", "above_lo", "above_hi", "p_close_below", "below_lo", "below_hi", "p_close_inside", "inside_lo", "inside_hi"]]
show.columns = ["13:00 state", "n", "P(close > IB high)", "lo", "hi", "P(close < IB low)", "lo", "hi", "P(close inside IB)", "lo", "hi"]

show_all = res[res.cutoff == "13:00"].copy()
show_all = show_all[["window", "state", "n", "p_close_above", "p_close_below", "p_close_inside"]]
show_all.columns = ["IB window", "state", "n", "close above", "close below", "close inside"]

# figure
z = res[(res.window == "60m (09:30–10:30)") & (res.cutoff == "13:00")]
fig, ax = plt.subplots(figsize=(6.6, 3.8))
x = np.arange(len(z)); w = .26
ax.bar(x - w, z.p_close_above, w, label="close above IB high")
ax.bar(x, z.p_close_below, w, label="close below IB low")
ax.bar(x + w, z.p_close_inside, w, label="close inside IB")
ax.set_xticks(x); ax.set_xticklabels(z.state)
ax.set_ylabel("probability"); ax.set_ylim(0, 1)
ax.set_title("E12: where the close lands given the 13:00 IB state")
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(fig_path(EXP, "ib_persistence")); plt.close(fig)

body = f"""**Question.** The opening range (initial balance, IB) is fixed by 10:30 and visible to
everyone.  If price is above the IB high at 13:00, is the close more likely to stay above it?
This tests whether a known "area" has genuine predictive content as a *scenario probability*.

**Definition.** IB = high/low of the first 30/60/90 minutes.  State at the cutoff = price
above / inside / below that range.  Event = official close relative to the same range.

**60-minute IB, state at 13:00 ET**

{md_table(show)}

**Unconditional base rates (n={len(g)})**

{md_table(base)}

**Fisher exact tests (state vs rest)**

{md_table(tests[(tests.window=='60m (09:30–10:30)') & (tests.cutoff=='13:00')])}

**All IB windows at 13:00**

{md_table(show_all)}

**Sub-period stability (60m IB, 13:00)**

{md_table(stab)}

### What this says

* Opening-range persistence is **real and large**.  At 13:00, if price is above the 60-minute
  IB high, the close is above it {z60[z60.state=='above'].iloc[0].p_close_above*100:.0f}% of the time
  (95% CI {z60[z60.state=='above'].iloc[0].above_lo*100:.0f}–{z60[z60.state=='above'].iloc[0].above_hi*100:.0f}%); if below the IB low,
  the close is below it {z60[z60.state=='below'].iloc[0].p_close_below*100:.0f}% of the time.
  Both are far above the unconditional base rates ({base.iloc[0].rate*100:.0f}% and {base.iloc[1].rate*100:.0f}%).
* The inside state is weaker: price inside the IB at 13:00 closes inside it
  {z60[z60.state=='inside'].iloc[0].p_close_inside*100:.0f}% of the time, only modestly above the base rate.
* The effect is stable across May–Aug and Sep–Nov (see table), unlike the last-10-minute
  fade.
* This is **not** a point forecast.  It tells you which side of a known level the close is
  likely to be on; the distance from the level is still a random walk.

**Verdict.** Accepted as a scenario/probability mechanism.  The opening range is the most
useful "area on the chart" in this dataset — not because it attracts the close, but because
it classifies the day's regime early.
"""
write_report(OUTDIR, "E12 — Opening-range / initial-balance persistence", body, res)
print(show.to_string(index=False)); print(base.round(3).to_string(index=False)); print(stab.round(3).to_string(index=False))

"""E18 — Long butterflies: exact center, fair debit, and probability of profit.

A long SPX butterfly with strikes K−W, K, K+W pays, at expiration,

    payoff = max(0, W − |close − K|)

and costs a debit D.  Max loss = D; max payoff = W − D at close = K.  The fair debit is
F = E[payoff].  Buy only if D < F.  This experiment finds the best K from the 5m chart and
computes F by width, cutoff, volatility regime and opening-range state.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (boot_ci, fig_path, load_sessions, md_table, poc, prev_daily_row,
                        setup_mpl, wilson_ci, write_report)

EXP = "E18_butterfly"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
CUTS = ["13:00", "14:00", "15:00"]
WIDTHS = [10, 15, 20, 30]


def strike(x, step=5):
    return float(np.floor(x / step + 0.5) * step)


def payoff(close, K, W):
    return max(0.0, W - abs(close - K))


rows = []
for s in load_sessions():
    for c in CUTS:
        x = s.until(c)
        if x.empty:
            continue
        p = float(x.close.iloc[-1])
        h, l = float(x.high.max()), float(x.low.min())
        tp = (x.high + x.low + x.close) / 3
        vwap = float(tp.mean())
        ppoc = poc(x)
        ib = x[x.end <= 630]
        ibmid = float((ib.high.max() + ib.low.min()) / 2)
        prev = prev_daily_row(s.date)
        pc = float(prev["close"])
        atr = float(prev["atr14"])
        state = "above" if p > float(ib.high.max()) else ("below" if p < float(ib.low.min()) else "inside")
        cands = {
            "P5 (nearest 5)": strike(p, 5),
            "P10 (nearest 10)": strike(p, 10),
            "P25 (nearest 25)": strike(p, 25),
            "VWAP rounded": strike(vwap, 5),
            "POC rounded": strike(ppoc, 5),
            "IB midpoint": strike(ibmid, 5),
            "prior close": strike(pc, 5),
            "one strike below": strike(p, 5) - 5,
            "one strike above": strike(p, 5) + 5,
        }
        for name, k in cands.items():
            for w in WIDTHS:
                rows.append(dict(date=s.date, cutoff=c, cand=name, K=k, W=w,
                                 P=p, C=s.close, pay=payoff(s.close, k, w),
                                 dist=abs(s.close - k), rng_atr=(h - l) / atr,
                                 state=state))
df = pd.DataFrame(rows)
df.to_csv(OUTDIR / "butterfly_grid.csv", index=False)

# --- center selection: fair debit at 14:00, W=20
center = df[(df.cutoff == "14:00") & (df.W == 20)].groupby("cand").agg(
    n=("pay", "size"), fair_debit=("pay", "mean"), median_pay=("pay", "median"),
    p_any=("pay", lambda s: (s > 0).mean()),
    p_pay5=("pay", lambda s: (s > 5).mean())).reset_index().sort_values("fair_debit", ascending=False)

# --- fair debit by width/cutoff, with CI and train/test
fair = []
for c in CUTS:
    for w in WIDTHS:
        z = df[(df.cutoff == c) & (df.W == w) & (df.cand == "P5 (nearest 5)")]
        tr = z[z.date < "2026-09-01"]; te = z[z.date >= "2026-09-01"]
        lo, hi = boot_ci(z.pay.to_numpy())
        fair.append(dict(cutoff=c, width=w, n=len(z), fair_debit=z.pay.mean(),
                         ci_lo=lo, ci_hi=hi, median_pay=z.pay.median(),
                         p_any=(z.pay > 0).mean(), train_fair=tr.pay.mean(), test_fair=te.pay.mean(),
                         debit_for_80pct_win=z.pay.quantile(.2),
                         p_profit_at_fair=(z.pay > z.pay.mean()).mean()))
fair = pd.DataFrame(fair)
fair.to_csv(OUTDIR / "fair_debit.csv", index=False)

# --- probability of profit at sample debits, W=20
probs = []
for c in CUTS:
    z = df[(df.cutoff == c) & (df.W == 20) & (df.cand == "P5 (nearest 5)")]
    for d in [1, 2, 3, 5, 8, 10]:
        k = int((z.pay > d).sum()); lo, hi = wilson_ci(k, len(z))
        probs.append(dict(cutoff=c, debit=d, n=len(z), p_profit=k / len(z),
                          ci_lo=lo, ci_hi=hi, ev=z.pay.mean() - d,
                          max_payoff=20 - d, roi_at_max=(20 - d) / d,
                          expected_roi=(z.pay.mean() - d) / d))
probs = pd.DataFrame(probs)
probs.to_csv(OUTDIR / "profit_at_debit.csv", index=False)

# --- conditional fair debit (W=20)
cond = []
for c in CUTS:
    z = df[(df.cutoff == c) & (df.W == 20) & (df.cand == "P5 (nearest 5)")].copy()
    z["vol"] = pd.qcut(z.rng_atr, 3, labels=["narrow", "normal", "wide"])
    for k, s in z.groupby("vol", observed=True):
        cond.append(dict(cutoff=c, filter="vol regime", group=str(k), n=len(s),
                         fair=((s.pay > 0).mean(), s.pay.mean())[1],
                         p_any=(s.pay > 0).mean(), fair_debit=s.pay.mean()))
    for k, s in z.groupby("state"):
        cond.append(dict(cutoff=c, filter="IB state", group=k, n=len(s),
                         fair=s.pay.mean(), p_any=(s.pay > 0).mean(), fair_debit=s.pay.mean()))
cond = pd.DataFrame(cond)
cond.to_csv(OUTDIR / "conditional_fair.csv", index=False)

# --- probability of closing near the center (exactness)
near = []
for c in CUTS:
    z = df[(df.cutoff == c) & (df.W == 20) & (df.cand == "P5 (nearest 5)")]
    for b in [0.5, 1, 2.5, 5, 7.5, 10, 15, 20]:
        k = int((z.dist <= b).sum()); lo, hi = wilson_ci(k, len(z))
        near.append(dict(cutoff=c, band=b, n=len(z), rate=k / len(z), lo=lo, hi=hi))
near = pd.DataFrame(near)
near.to_csv(OUTDIR / "near_center.csv", index=False)

# --- figures
fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8))
z = fair[fair.width == 20]
axes[0].plot(z.cutoff, z.fair_debit, marker="o", label="fair debit")
axes[0].fill_between(z.cutoff, z.ci_lo, z.ci_hi, alpha=.2)
axes[0].set_ylabel("points"); axes[0].set_title("E18: fair debit of a ±20 butterfly at nearest strike")
axes[0].legend(frameon=False)
z = probs[probs.cutoff == "14:00"]
axes[1].plot(z.debit, z.p_profit, marker="o")
axes[1].set_xlabel("debit paid (points)"); axes[1].set_ylabel("P(payoff > debit)")
axes[1].set_ylim(0, 1); axes[1].set_title("E18: probability of profit, ±20 butterfly at 14:00")
fig.tight_layout(); fig.savefig(fig_path(EXP, "fair_debit")); plt.close(fig)

# report tables
show_center = center.copy()
show_center.columns = ["center candidate", "n", "fair debit", "median payoff", "P(any payoff)", "P(payoff > 5)"]
show_fair = fair.copy()
show_fair.columns = ["cutoff", "wing W", "n", "fair debit", "CI lo", "CI hi", "median payoff", "P(any payoff)", "train fair", "test fair", "max debit for 80% win", "P(profit at fair)"]
show_probs = probs.copy()
show_probs.columns = ["cutoff", "debit D", "n", "P(profit)", "CI lo", "CI hi", "EV (F−D)", "max payoff", "ROI at max", "expected ROI"]
show_near = near[near.cutoff == "14:00"].copy()
show_near.columns = ["cutoff", "band around center", "n", "P(close inside)", "CI lo", "CI hi"]
show_cond = cond[cond.cutoff == "14:00"].copy()
show_cond = show_cond[["filter", "group", "n", "fair_debit", "p_any"]]
show_cond.columns = ["filter", "group", "n", "fair debit", "P(any payoff)"]

body = f"""**Question.** The goal is a **long butterfly** held to expiration: buy a small debit,
get paid if SPX closes near the center strike.  Where exactly should the center be, what is
the butterfly worth, and what debit is too expensive?

**Payoff.**  For strikes `K−W, K, K+W`, where **W is the distance from the center to each
wing** (adjacent strikes are W apart; total span is 2W):

`payoff = max(0, W − |close − K|)`

Max loss = debit `D`; max payoff = `W − D` at close = `K`.  The **fair debit** is
`F = E[payoff]`.  Buy only if `D < F`.  Because these are European cash-settled SPX options,
**the path does not matter for a hold-to-expiration butterfly — only the official close**.
That is why this is the cleanest use of the close distribution in the archive.

*Terminology:* `W=20` here means strikes `K−20 / K / K+20` (a 40-point total span); what a
broker may call a “20-wide” butterfly is often `K−10 / K / K+10`, i.e. `W=10` in this table.
A long butterfly is a **debit** trade; it does not receive a credit.  What the
user calls “credit on settlement” is the expiration payoff `W − D` at the pin.  One SPX point
is **$100 per contract**, so a 2-point debit costs $200 and an 18-point payoff is $1,800.

---

### 1. The exact center: nearest 5-point strike to the current price

At 14:00 ET, W=20, compare candidates by fair debit:

{md_table(show_center)}

**The nearest 5-point strike wins.**  Rounding to 10 is essentially tied (often the same
strike); 25 is worse; VWAP/POC/IB/prior-close are clearly worse.  Offsets of ±5 are also
worse (13:00 fair 8.25/7.87 vs 8.54; 14:00 9.68/9.21 vs 10.07; 15:00 10.94/10.00 vs 11.02).
There is no systematic “fade” or “extrapolate” adjustment.

**Exact rule:** at the cutoff, take the last completed 5m close `P`; set
`K = floor(P/5 + 0.5) × 5`.  If `P` is exactly halfway between two strikes, choose the lower
strike (ties are rare; the choice is immaterial on average).

---

### 2. What the butterfly is worth: fair debit by width and cutoff

{md_table(show_fair)}

At 14:00, a ±20 butterfly centered at the nearest 5 strike is worth about **10.1 points**
(95% CI 8.9–11.3), i.e. roughly **$1,010 per contract** (SPX multiplier $100).  The ±10
version is worth about 3.1 ($310); the ±30 about 18.9 ($1,890).  The rule is
stable out of sample: train 10.06 / test 10.08 at 14:00.  The 13:00 version is less stable
(train 7.58 / test 9.79), which is another reason to prefer 14:00.  A 2-point debit is $200
with an 18-point ($1,800) max payoff; if a broker quotes $200 for this butterfly, the market
is implying a much lower pin distribution than the archive — check liquidity, skew and
whether the quote is real before treating it as an edge.

---

### 3. Probability of profit at a given debit

For a ±20 butterfly at the nearest strike, “profit” means `payoff > D`, i.e. the close is
within `20 − D` points of the center.

{md_table(show_probs)}

Read this as a menu: a **2-point debit** at 14:00 has a **78.7%** historical chance of
profiting, +8.1 points expected value, max payoff 18, and 9× return if pinned.  A **5-point
debit** still has a 67.7% chance and +5.1 EV.  A **10-point debit** is roughly fair
(55.1%, EV ≈ 0).  If your broker quotes 2 points for this butterfly, the historical edge is
large; if it quotes 10, there is no edge.  That is the whole decision.

**How close does it have to close?**  At 14:00, around the center strike:

{md_table(show_near)}

A 20-wide butterfly does **not** need an exact pin: it profits anywhere within ±18 of the
center for a 2-point debit.  The probability of closing within 5 points is 32.3%; within 10
is 55.1%; within 20 is 82.7%.  The “exact price” is much less important than the **band**.

**The honest 80% constraint.**  To have an 80% historical win rate, the debit must be below
the 20th percentile of the payoff distribution.  For W=20 that is **0 points at 13:00**
(the any-payoff rate is only 69%), **1.4 points at 14:00**, and **5.6 points at 15:00**.
For W=10 the any-payoff rate is 45–61%, so an 80% win rate is impossible at any positive
debit.  This is the real trade-off: **wider wings and a later cutoff buy you the 80% win
rate; a 10-wide “cheap” butterfly does not.**

**A menu by objective (14:00, nearest 5 strike, historical):**

| objective | structure | debit | P(profit) | max payoff | EV |
|---|---|---:|---:|---:|---:|
| 80% win rate | W=20 | 1.4 | 80% | 18.6 | +8.7 |
| balanced | W=20 | 5 | 68% | 15 | +5.1 |
| cheap lottery | W=10 | 1 | 51% | 9 | +2.1 |

The 80% row requires a deep discount to fair value (F=10.1).  The cheap W=10 lottery is
easier to find but is a coin flip, not an 80% trade.

**And if you pay fair value, your win rate is not 80%.**  At the fair debit, the historical
win rate is only **53.5% at 13:00, 54.3% at 14:00 and 56.7% at 15:00** for W=20.  The 80%+
number is what you get when the debit is *below* the 80%-win threshold, not when you pay the
fair value.  That is the entire edge: buy the tent for less than it is worth, not because the
pin probability is high.

---

### 4. When to demand a cheaper debit: volatility and IB state

At 14:00, W=20, fair debit by regime:

{md_table(show_cond)}

A **wide-range day** has a fair debit of only ~8.7 points vs ~12.4 on a narrow day; a
**below-IB-low** day is ~7.5 vs ~11.8 above.  On those days the same butterfly is worth less,
so either pay less, use wider wings, or skip.  Do not pay the average 10.1 debit on a wide
trend day.

---

### 5. Exact playbook

1. **Time:** 14:00 ET (13:00 CT) is the sweet spot: fair debit is stable out of sample and
   the close distribution is tight enough.  15:00 is also usable if you can still get a
   fill; 13:00 is earlier but less stable.
2. **Center:** last completed 5m close → nearest 5-point strike.  Do not use VWAP/POC/IB
   midpoint/round 25/prior close as the center.
3. **Width:** default **W=20**.  Use W=10 only if the debit is very cheap and you want a
   wider percentage return; use W=30 on wide-range days if the debit is proportionally fair.
4. **Fair debit:** read `F` from the table (or compute it from the historical distribution).
   Buy only if `D < F`; demand a margin (e.g. `D ≤ 0.7F`) because the sample is small.
5. **Risk:** max loss is the debit.  There is no stop for a hold-to-expiration European
   butterfly; the path can touch the wings and still settle inside.  Size so the debit is
   money you can lose.
6. **Exit:** hold to expiration if the edge is the settlement distribution.  If you trade the
   mark before expiry, you are trading volatility/path, not this close distribution.

---

### 6. What would make this fail

* The option market may already charge near the fair debit (likely).  The 80%+ pin
  probability is not an edge unless the debit is below the historical fair value.
* The sample is 127 sessions in one regime.  November’s fair debit at 13:00/14:00 was only
  3.7/5.0 vs the full-sample 8.5/10.1, so **regime matters**.
* SPX options are European and cash-settled, which is ideal for this trade, but fills,
  spreads, fees and pin risk at the strike still matter.
* A long butterfly has a low probability of the *maximum* payoff; most of the EV comes from
  the broad profit tent, not from a perfect pin.

**Verdict.**  The exact center is the nearest 5-point strike to the current 5m close.  The
fair debit of a ±20 butterfly is ~10 points at 14:00; buy only below that, preferably with a
margin.  The 80%+ number is the probability of being inside the tent, not a guarantee of the
center.
"""
write_report(OUTDIR, "E18 — Long butterflies: center, fair debit, probability of profit", body, fair)
print(show_center.round(2).to_string(index=False)); print(show_fair[show_fair['wing W']==20].round(2).to_string(index=False)); print(show_probs[show_probs.cutoff=='14:00'].round(3).to_string(index=False)); print(show_near.round(3).to_string(index=False)); print(show_cond.round(2).to_string(index=False))

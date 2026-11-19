"""E17 — Applied probabilities: which 80%+ events are usable, and how.

Three different probabilities are often conflated:
  1. P(close inside a band)          — an expiry/pin probability.
  2. P(path never touches the band)  — a no-touch / stop probability.
  3. P(the event pays)               — a trade probability after entry price, costs and stops.

This experiment builds the bridge from E01/E06/E12/E14 to decision rules.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (boot_ci, fig_path, load_sessions, md_table, setup_mpl, snapshot_frame,
                        wilson_ci, write_report)

EXP = "E17_applied"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
BANDS = [10, 20, 30]
CUTS = ["13:00", "14:00", "15:00"]

# ---------------------------------------------------------------- 1. close vs path probability
def band_table(with_1m=False):
    rows = []
    for s in load_sessions(with_1m=with_1m):
        b = s.bars1m if with_1m else s.bars
        if with_1m and (b is None or not (b.time == "16:00").any()):
            continue
        for c in CUTS:
            cm = int(c[:2]) * 60 + int(c[3:])
            x = b[b.end <= cm]
            if x.empty:
                continue
            p = float(x.close.iloc[-1])
            post = b[(b.end > cm) & (b.time != "16:00")]
            if post.empty:
                continue
            for band in BANDS:
                hi, lo = p + band, p - band
                close_in = lo <= s.close <= hi
                touched = (post.high.max() > hi) or (post.low.min() < lo)
                maxexc = max(post.high.max() - p, p - post.low.min())
                rows.append(dict(date=s.date, cutoff=c, band=band, close_in=close_in,
                                 touched=touched, never_touched=not touched,
                                 touch_but_close_in=close_in and touched, maxexc=maxexc))
    df = pd.DataFrame(rows)
    tab = df.groupby(["cutoff", "band"]).apply(lambda s: pd.Series({
        "n": len(s), "close_in": s.close_in.mean(),
        "never_touched": s.never_touched.mean(), "touched": s.touched.mean(),
        "touch_but_close_in": s.touch_but_close_in.mean(),
        "median_max_excursion": s.maxexc.median()}), include_groups=False).reset_index()
    return df, tab

d5, t5 = band_table(False)
d1, t1 = band_table(True)
t5.to_csv(OUTDIR / "band_probabilities_5m.csv", index=False)
t1.to_csv(OUTDIR / "band_probabilities_1m.csv", index=False)

# ---------------------------------------------------------------- 2. IB: event vs trade
ibrows = []
for s in load_sessions():
    ib = s.bars[s.bars.end <= 630]
    hi, lo = float(ib.high.max()), float(ib.low.min())
    p = float(s.until("13:00").close.iloc[-1])
    st = "above" if p > hi else ("below" if p < lo else "inside")
    ibrows.append(dict(date=s.date, state=st, P=p, C=s.close, move=s.close - p,
                       close_above=s.close > hi, close_below=s.close < lo,
                       dist_above=p - hi, dist_below=lo - p))
ib = pd.DataFrame(ibrows)
ib.to_csv(OUTDIR / "ib_event_vs_trade.csv", index=False)
ibtab_rows = []
for st, s in ib.groupby("state"):
    ibtab_rows.append(dict(state=st, n=len(s),
        **{"P(close on IB side)": (s.close_above.mean() if st == "above"
                                   else s.close_below.mean() if st == "below" else np.nan),
           "mean move from 13:00": s.move.mean(), "P(move up)": (s.move > 0).mean(),
           "median move": s.move.median(), "sd move": s.move.std(ddof=1),
           "mean distance beyond level": (s.dist_above.mean() if st == "above"
                                          else s.dist_below.mean() if st == "below" else np.nan)}))
ibtab = pd.DataFrame(ibtab_rows).set_index("state").reindex(["above", "inside", "below"]).reset_index()

# ---------------------------------------------------------------- 3. late-high fade economics
l10 = pd.read_csv(OUTDIR.parent / "E06_last_10_minutes" / "last10_5m_proxy.csv")
top = l10[l10.pos >= .8].copy()
top["short_pnl"] = -top.r10_official
fade = dict(n=len(top), wins=int((top.short_pnl > 0).sum()),
            hit=(top.short_pnl > 0).mean(), mean=top.short_pnl.mean(),
            median=top.short_pnl.median(), sd=top.short_pnl.std(ddof=1),
            worst=top.short_pnl.min(), best=top.short_pnl.max(),
            profit_factor=(top.short_pnl[top.short_pnl > 0].sum() /
                           abs(top.short_pnl[top.short_pnl < 0].sum())))
fade_ci = boot_ci(top.short_pnl.to_numpy())
mon = top.groupby(top.date.str[:7]).short_pnl.agg(["count", "mean", "min", "max"]).reset_index()
mon.columns = ["month", "n", "mean", "worst", "best"]

# 1m path: MFE/MAE and stop/target grid for the same top-20% rule
sess1 = {s.date: s for s in load_sessions(with_1m=True)}
path_rows = []
for _, r in top.iterrows():
    s = sess1.get(r.date)
    if s is None or s.bars1m is None:
        continue
    b = s.bars1m
    entry = float(r.P1550)
    post = b[(b.end > 950) & (b.time != "16:00")]
    if post.empty:
        continue
    path_rows.append(dict(date=r.date, entry=entry, close=float(r.C),
                          pnl=entry - float(r.C), mfe=entry - post.low.min(),
                          mae=post.high.max() - entry, r10=float(r.C) - entry))
path = pd.DataFrame(path_rows)
path.to_csv(OUTDIR / "late_fade_path_1m.csv", index=False)

grid = []
for stop in [5, 10, 15, 20]:
    for target in [3, 5, 10, None]:
        pnls = []
        for _, r in path.iterrows():
            s = sess1[r.date]; entry = r.entry
            post = s.bars1m[(s.bars1m.end > 950) & (s.bars1m.time != "16:00")]
            pnl = None
            for _, bar in post.iterrows():
                if bar.high >= entry + stop:
                    pnl = -stop; break
                if target is not None and bar.low <= entry - target:
                    pnl = target; break
            if pnl is None:
                pnl = entry - float(s.close)
            pnls.append(pnl)
        pnls = np.array(pnls)
        losses = pnls[pnls < 0]
        grid.append(dict(stop=stop, target=target if target is not None else "close",
                         n=len(pnls), mean=pnls.mean(), hit=(pnls > 0).mean(),
                         worst=pnls.min(), best=pnls.max(),
                         profit_factor=(pnls[pnls > 0].sum() / abs(losses.sum()) if len(losses) else np.inf)))
grid = pd.DataFrame(grid)
grid.to_csv(OUTDIR / "late_fade_grid_1m.csv", index=False)

# ---------------------------------------------------------------- 4. butterfly fair value
def strike(x, step=5):
    return float(np.floor(x / step + 0.5) * step)

bf = []
for c in CUTS:
    for W in [10, 20, 30]:
        vals = []
        for s in load_sessions():
            x = s.until(c)
            if x.empty:
                continue
            k = strike(float(x.close.iloc[-1]))
            vals.append(max(0.0, W - abs(s.close - k)))
        p = t5[(t5.cutoff == c) & (t5.band == W)].close_in.iloc[0] if W in BANDS else np.nan
        bf.append(dict(cutoff=c, wing=W, p_close=p, fair_debit=float(np.mean(vals)),
                       binary_approx=W * (1 - p) if np.isfinite(p) else np.nan,
                       p_profit_2=float(np.mean(np.array(vals) > 2))))
bf = pd.DataFrame(bf)
bf.to_csv(OUTDIR / "butterfly_fair.csv", index=False)

# ---------------------------------------------------------------- 5. conditional band by vol regime
snap = snapshot_frame(CUTS)
snap["y"] = snap.C - snap.P
snap["rng_atr"] = snap.rng / snap.atr
cond = []
for c in CUTS:
    g = snap[snap.cutoff == c].copy()
    g["vol_regime"] = pd.qcut(g.rng_atr, 3, labels=["narrow", "normal", "wide"])
    for k, s in g.groupby("vol_regime", observed=True):
        cond.append(dict(cutoff=c, vol_regime=str(k), n=len(s),
                         P10=(s.y.abs() <= 10).mean(), P20=(s.y.abs() <= 20).mean(),
                         P30=(s.y.abs() <= 30).mean(),
                         median_abs=s.y.abs().median(), q80=s.y.abs().quantile(.8),
                         q90=s.y.abs().quantile(.9)))
cond = pd.DataFrame(cond)

# ---------------------------------------------------------------- figures
fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.8))
x = np.arange(len(t5[t5.cutoff == "14:00"]))
z = t5[t5.cutoff == "14:00"]
axes[0].bar(x - .2, z.close_in, .4, label="close inside")
axes[0].bar(x + .2, z.never_touched, .4, label="path never touches")
axes[0].set_xticks(x); axes[0].set_xticklabels([f"±{b}" for b in z.band])
axes[0].set_ylim(0, 1); axes[0].set_ylabel("probability")
axes[0].set_title("E17: close-inside vs never-touched at 14:00")
axes[0].legend(frameon=False, fontsize=8)

z = ibtab.set_index("state")
axes[1].bar(["above", "inside", "below"], z["mean move from 13:00"], color=["#2b8cbe", "#bdbdbd", "#e34a33"])
axes[1].axhline(0, color="k", lw=.8)
axes[1].set_ylabel("mean close − 13:00 price (pts)")
axes[1].set_title("E17: the IB event is not a directional trade")
fig.tight_layout(); fig.savefig(fig_path(EXP, "event_vs_trade")); plt.close(fig)

t5d = t5.rename(columns={"close_in":"close inside","never_touched":"never touched",
                         "touch_but_close_in":"touch but close in",
                         "median_max_excursion":"median max excursion"})
t1d = t1.rename(columns={"close_in":"close inside","never_touched":"never touched",
                         "touch_but_close_in":"touch but close in",
                         "median_max_excursion":"median max excursion"})
ibd = ibtab.rename(columns={"P(close on IB side)":"P(close on IB side)",
                            "mean move from 13:00":"mean move from 13:00",
                            "P(move up)":"P(move up)",
                            "mean distance beyond level":"mean distance beyond level"})
bfd = bf.rename(columns={"wing":"wing width W","p_close":"P(close inside)",
                         "fair_debit":"fair debit F (pts)",
                         "binary_approx":"binary approximation W(1−p)",
                         "p_profit_2":"P(profit at D=2)"})
condd = cond[cond.cutoff=="13:00"].rename(columns={"vol_regime":"vol regime","median_abs":"median |move|",
                                                    "q80":"80th pct","q90":"90th pct"})

body = f"""**Question.** Several experiments produce 80%+ hit rates.  Which of them can actually
be used, and how?  The trap is that a high probability of an *event* is not the same as a
high probability of *profit* after entry price, path, stops and option credit.

---

### 1. Three probabilities that must not be mixed

At 14:00 ET, for a ±20 point band around the current price:

* **P(close inside)** — relevant to an expiry-only butterfly: **{t5[(t5.cutoff=='14:00')&(t5.band==20)].close_in.iloc[0]*100:.0f}%**.
* **P(path never touches the band)** — relevant to a short strangle with stops or a no-touch
  structure: **{t5[(t5.cutoff=='14:00')&(t5.band==20)].never_touched.iloc[0]*100:.0f}%**.
* **P(touch but still close inside)** — the recovery rate: **{t5[(t5.cutoff=='14:00')&(t5.band==20)].touch_but_close_in.iloc[0]*100:.0f}%**.

The 82% headline is the first number.  If your structure can be stopped on a touch, use the
second.  This single distinction kills many “80% win rate” claims.

**5-minute bars, all 127 sessions**

{md_table(t5d)}

**1-minute bars, 65 sessions (robustness)**

{md_table(t1d)}

---

### 2. The opening-range 72%/82% is a classifier, not an entry

The E12 result is real: above the 60-minute IB high at 13:00, the close is above that high
71.8% of the time; below the low, it is below 82.1%.  But the price is already **14.7 points
above** the high (or **21.0 points below** the low) on average.  The event is largely priced.

{md_table(ibd)}

At 13:00, the above-IB state has a mean move to the close of
**{ibtab[ibtab.state=='above']['mean move from 13:00'].iloc[0]:+.1f} points** and a 48.7% chance of
finishing above the 13:00 price.  In other words: **the 72% is about where the close finishes
relative to a level the price has already passed, not about whether buying at 13:00 makes
money.**  Use it as a regime filter or for choosing the center of a butterfly, not as a
standalone long/short entry.

---

### 3. The late-high fade: the one tactical high-probability rule that survives costs

Rule: at 15:50, if price is in the **top 20% of the day's range**, short with the close as
the target.  Using the official close (not the 15:55 bar proxy):

{md_table(pd.DataFrame([fade]))}

The 5m sample has **{fade['wins']}/{fade['n']} winners ({fade['hit']*100:.0f}%)**, mean
**{fade['mean']:+.1f} points**, median {fade['median']:+.1f}, worst {fade['worst']:+.1f},
profit factor {fade['profit_factor']:.1f}.  The 95% bootstrap CI for the mean is
[{fade_ci[0]:+.1f}, {fade_ci[1]:+.1f}].

**By month**

{md_table(mon)}

This is not a free lunch: May was negative, July had a −7.9 loser, and the effect is
concentrated on up days in a falling market.  A practical version is: **small size, stop 10
points above entry, target the close, only when the 15:50 print is in the top quintile and
the day is not already in a violent short squeeze.**  On the 1-minute subset (n={len(path)}),
the path economics were:

{md_table(path[["date", "entry", "close", "pnl", "mfe", "mae"]].round(2))}

**Stop/target grid (1-minute path, n={len(path)}; descriptive, not optimized)**

{md_table(grid)}

Do not read the 100% hit rows as a strategy: n={len(path)} and the sample is selected.  The
honest expectation is the 5m number (+5 points gross, ~79% hit) with a 10-point stop.

---

### 4. Butterflies are tents, not binary bets

A butterfly does **not** pay “all or nothing.”  With strikes `K−W, K, K+W`, its expiration
value is `max(0, W − |close − K|)`.  The correct fair value is therefore

`F = E[max(0, W − |close − K|)]`

not `W·(1−p)`.  The binary formula ignores the partial payoffs near the wings and can be far
off in either direction: at 14:00 a ±20 butterfly is worth about **10.1 points** while the
binary formula gives 3.6; for a ±10 it gives 5.3 while the fair value is 2.5.  That is why
E18 does the full payoff calculation.

{md_table(bfd)}

**Long butterfly:** buy if the actual debit `D < F`; max loss is `D`, max payoff is `W−D`.
**Short butterfly:** sell if the actual credit `C > F`; max gain is `C`, max loss is `W−C`.
The same `F` prices both sides before costs.  The 82% pin probability is not an edge by
itself; the edge is the gap between the quoted debit/credit and `F`.  See E18 for the exact
center, fair debit by width, and probability of profit at any debit.

---

### 5. Conditional bands: the average 82% is not the right number on a wide day

At 13:00, split by current range/ATR:

{md_table(condd)}

On a narrow day, ±20 covers ~77%; on a normal day ~69%; on a wide day ~62%.  This is why the E14 system
uses a volatility-scaled cone instead of a fixed ±20.  For application: compute
`range/ATR` at the cutoff, pick the band from the conditional table (or use E14), and size
down on wide days.

---

### 6. Practical playbook

| Time (ET / CT) | Use | Do not use |
|---|---|---|
| 13:00 / 12:00 | point = current price; 80% band from E14 (±26 avg); IB state as a regime filter | a fixed ±20 band on a wide day; VWAP/POC/round strikes as magnets |
| 14:00 / 13:00 | best balance: ±20 close probability 82%, but never-touched only 58% | treating 82% as a no-touch probability |
| 15:00 / 14:00 | ±20 close probability 90%, never-touched 76%; useful for expiry butterflies | late directional bets based on the IB event alone |
| 15:50 / 14:50 | top-20% late fade: ~79% hit, +5 pts gross, stop 10, small size | bottom-quintile bounce (no edge); holding through a stop |
| any time | keep a prediction log; compare Brier/coverage with E14 | optimizing stops/targets on 12–28 trades |

**The one-sentence version:** the 80%+ numbers are real *conditional probabilities*, but they
become tradeable only when (a) the event is the one you are actually paid on (close vs touch),
(b) the entry price has not already discounted it (IB), and (c) the credit/stop math leaves a
positive expectancy after costs.

---

### Caveats

* n is small: 127 sessions, 65 with 1-minute bars, 28 top-quintile fade cases, 17 with
  1-minute path data.  Confidence intervals are wide (e.g. 22/28 = 60–90%).
* One regime: the 2026 decline.  The late-high fade and the negative drift are the most
  regime-sensitive results.
* SPX is an index; there are no fills, borrow, slippage or option prices in this archive.
  The butterfly math is a *necessary* condition, not a live edge; compare the historical p
  with the option-implied p before risking capital.
* This is research, not investment advice.
"""
write_report(OUTDIR, "E17 — Applied probabilities: using the 80%+ events", body, t5)
print(t5.round(3).to_string(index=False)); print(ibtab.round(2).to_string(index=False)); print(pd.DataFrame([fade]).round(2).to_string(index=False)); print(bf.round(3).to_string(index=False))

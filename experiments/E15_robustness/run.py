"""E15 — Robustness and multiple-testing audit.

Every experiment in this project tested many variants.  This file collects the headline
claims, recomputes them on the full sample, splits them by period/regime where possible, and
applies Benjamini-Hochberg to show which survive an honest multiple-testing correction.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import binomtest, fisher_exact

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (bh_qvalues, load_sessions, md_table, paired_boot_diff, poc,
                        prev_daily_row, setup_mpl, snapshot_frame, split, wilson_ci,
                        write_report)

EXP = "E15_robustness"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()

claims = []
def add(claim, effect, p, n, detail="", desired=0):
    # desired: +1 means the hypothesis predicts a positive effect, -1 negative, 0 two-sided.
    if desired == 0:
        p_support = p
        supports = np.nan
    else:
        supports = bool(effect * desired > 0)
        p_support = (p / 2) if supports else (1 - p / 2)
    claims.append(dict(claim=claim, effect=effect, p=p, p_support=p_support,
                       supports=supports, n=n, detail=detail))

# --- information clock at 13:00 / 14:00
snap = snapshot_frame(["13:00", "14:00"])
snap["y"] = snap.C - snap.P
for c in ["13:00", "14:00"]:
    g = snap[snap.cutoff == c]
    for b in [10, 20]:
        k = int((g.C - g.P).abs().le(b).sum())
        p = binomtest(k, len(g), .5).pvalue
        add(f"at {c}, P(|close-price|≤{b}) > 50%", k / len(g), p, len(g),
            f"{k}/{len(g)}; 95% CI {wilson_ci(k,len(g))[0]*100:.0f}-{wilson_ci(k,len(g))[1]*100:.0f}%", desired=1)

# --- level magnets vs price at 13:00 (paired MAE)
g = snap[snap.cutoff == "13:00"]
for col, lab in [("V", "VWAP"), ("M", "midpoint"), ("POC", "POC")]:
    lo, hi, p = paired_boot_diff((g.C - g[col]).abs().to_numpy(), (g.C - g.P).abs().to_numpy())
    add(f"{lab} improves on current price at 13:00", (g.C - g[col]).abs().mean() - (g.C - g.P).abs().mean(), p, len(g),
        f"ΔMAE={((g.C-g[col]).abs().mean()-(g.C-g.P).abs().mean()):+.2f} (negative is better)", desired=-1)

# --- last 10 minutes: 5m proxy
sessions = load_sessions()
l10 = []
for s in sessions:
    b = s.bars
    p1550 = float(b[b.time == "15:45"].close.iloc[0])
    p1600 = float(b[b.time == "15:55"].close.iloc[0])
    x = b[b.end <= 950]
    hi, lo = float(x.high.max()), float(x.low.min())
    l10.append(dict(date=s.date, r10=p1600 - p1550, r10_official=s.close - p1550,
                    pos=(p1550 - lo) / (hi - lo) if hi > lo else .5,
                    up_day=s.close > float(b.open.iloc[0])))
l10 = pd.DataFrame(l10)
top = l10[l10.pos >= .8]; bot = l10[l10.pos <= .2]
add("last-10m: top-20% range fades", -top.r10_official.mean(),
    binomtest(int((top.r10_official < 0).sum()), len(top), .5).pvalue, len(top),
    f"{int((top.r10_official<0).sum())}/{len(top)} down, mean {top.r10_official.mean():+.1f}", desired=1)
add("last-10m: bottom-20% bounces", bot.r10_official.mean(),
    binomtest(int((bot.r10_official > 0).sum()), len(bot), .5).pvalue, len(bot),
    f"{int((bot.r10_official>0).sum())}/{len(bot)} up, mean {bot.r10_official.mean():+.1f}", desired=1)
# reversion to 13:00 price (1m exact)
d1 = []
for s in load_sessions(with_1m=True):
    b = s.bars1m
    if b is None or not (b.time == "16:00").any():
        continue
    p1550 = float(b[b.time == "15:50"].open.iloc[0])
    p13 = float(b[b.time == "13:00"].open.iloc[0])
    d1.append(dict(r10=s.close - p1550, gap=p13 - p1550))
d1 = pd.DataFrame(d1)
add("last-10m reverts toward 13:00 price", np.corrcoef(d1.gap, d1.r10)[0, 1],
    stats.wilcoxon(np.abs(d1.gap), np.abs(d1.gap - d1.r10)).pvalue, len(d1),
    "corr and Wilcoxon on distance improvement", desired=1)

# --- opening-range persistence
ib_rows = []
for s in sessions:
    ib = s.bars[s.bars.end <= 630]
    hi, lo = float(ib.high.max()), float(ib.low.min())
    p = float(s.until("13:00").close.iloc[-1])
    st = "above" if p > hi else ("below" if p < lo else "inside")
    ib_rows.append(dict(state=st, close_above=s.close > hi, close_below=s.close < lo))
ib = pd.DataFrame(ib_rows)
for st, ev in [("above", "close_above"), ("below", "close_below")]:
    a = ib[ib.state == st]; b = ib[ib.state != st]
    tab = [[int(a[ev].sum()), len(a) - int(a[ev].sum())],
           [int(b[ev].sum()), len(b) - int(b[ev].sum())]]
    _, p = fisher_exact(tab)
    add(f"IB: state {st} predicts close {ev.replace('close_','')} the IB", a[ev].mean(), p, len(a),
        f"conditional {a[ev].mean()*100:.0f}% vs base {b[ev].mean()*100:.0f}%", desired=1)

# --- gaps
gap_rows = []
for s in sessions:
    pc = float(prev_daily_row(s.date)["close"])
    o = float(s.bars.open.iloc[0]); up = o > pc
    filled = ((s.bars.low <= pc).any() if up else (s.bars.high >= pc).any())
    gap_rows.append(dict(up=up, filled=filled))
gap = pd.DataFrame(gap_rows)
for up, lab in [(True, "up"), (False, "down")]:
    z = gap[gap.up == up]
    add(f"gap {lab} fills more than 50%", z.filled.mean(),
        binomtest(int(z.filled.sum()), len(z), .5).pvalue, len(z),
        f"{int(z.filled.sum())}/{len(z)}", desired=1)

# --- GEX peak vs spot at 13:00
try:
    gex = pd.read_csv(Path(__file__).resolve().parents[2] / "repo/gex/summary.csv", parse_dates=["date"])
    daily = pd.read_csv(Path(__file__).resolve().parents[2] / "repo/features/daily.csv", parse_dates=["date"]).set_index("date")
    gr = []
    for d, gg in gex.groupby("date"):
        ds = str(d.date())
        mins = gg.time.str[:2].astype(int) * 60 + gg.time.str[3:5].astype(int)
        past = gg[mins <= 780]
        if past.empty or ds not in daily.index:
            continue
        i = (mins[past.index] - 780).abs().idxmin()
        if 780 - mins.loc[i] > 90:
            continue
        gr.append(dict(C=float(daily.loc[ds, "close"]), spot=float(gg.loc[i, "spot"]),
                       peak=float(gg.loc[i, "peak_strike"])))
    gr = pd.DataFrame(gr)
    lo, hi, p = paired_boot_diff((gr.C - gr.peak).abs().to_numpy(), (gr.C - gr.spot).abs().to_numpy())
    add("GEX peak strike improves on spot at 13:00", (gr.C - gr.peak).abs().mean() - (gr.C - gr.spot).abs().mean(), p, len(gr),
        f"ΔMAE={((gr.C-gr.peak).abs().mean()-(gr.C-gr.spot).abs().mean()):+.2f}", desired=-1)
except Exception as e:
    gr = pd.DataFrame()

# --- round numbers
C = pd.Series([s.close for s in sessions])
ks = stats.kstest(np.mod(C, 5) / 5, "uniform")
add("close mod 5 is non-uniform", ks.statistic, ks.pvalue, len(C), "KS test")

# --- point model at 13:00 (best non-naive from E09 is worse)
# use ridge-like OOS result already in E09; recompute a simple mean-drift test
g = snap[snap.cutoff == "13:00"]
tr, te = split(g)
add("training-mean drift improves on price at 13:00", 1 - np.abs(te.y - tr.y.mean()).mean() / np.abs(te.y).mean(),
    stats.ttest_1samp(np.abs(te.y - tr.y.mean()) - np.abs(te.y), 0).pvalue, len(te),
    "paired t-test on absolute errors", desired=1)

claims = pd.DataFrame(claims)
claims["q"] = bh_qvalues(claims.p_support)
claims["survives 5%"] = (claims.q < .05) & (claims.supports == True)
claims = claims.sort_values("p")
claims.to_csv(OUTDIR / "claims.csv", index=False)

# period split for the three big effects
period = []
for lab, s in [("May–Aug", [x for x in sessions if x.date < "2026-09-01"]),
               ("Sep–Nov", [x for x in sessions if x.date >= "2026-09-01"])]:
    # info clock
    ss = snapshot_frame(["13:00"])
    ss = ss[ss.date.isin([x.date for x in s])]
    # last 10
    z = l10[l10.date.isin([x.date for x in s])]
    topz = z[z.pos >= .8]; botz = z[z.pos <= .2]
    # IB
    ibz = []
    for x in s:
        ibb = x.bars[x.bars.end <= 630]; hi, lo = ibb.high.max(), ibb.low.min()
        p = float(x.until("13:00").close.iloc[-1])
        st = "above" if p > hi else ("below" if p < lo else "inside")
        ibz.append(dict(state=st, above=x.close > hi, below=x.close < lo))
    ibz = pd.DataFrame(ibz)
    period.append(dict(period=lab, n=len(s),
                       within10_1300=(ss.C - ss.P).abs().le(10).mean(),
                       within20_1300=(ss.C - ss.P).abs().le(20).mean(),
                       top10_down=(topz.r10_official < 0).mean(), top10_n=len(topz),
                       bot10_up=(botz.r10_official > 0).mean(), bot10_n=len(botz),
                       ib_above=(ibz[ibz.state == 'above'].above.mean()),
                       ib_below=(ibz[ibz.state == 'below'].below.mean())))
period = pd.DataFrame(period)

show = claims[["claim", "effect", "p_support", "q", "survives 5%", "n", "detail"]].copy()
show.columns = ["claim", "effect", "p (one-sided)", "BH q", "supports & q<5%", "n", "detail"]

# figure: p vs q
fig, ax = plt.subplots(figsize=(6.6, 3.9))
ax.scatter(-np.log10(claims.p_support.clip(lower=1e-8)), -np.log10(claims.q.clip(lower=1e-8)), s=28)
ax.plot([0, 8], [0, 8], color="k", ls="--", lw=.8)
for _, r in claims.iterrows():
    if r.q < .05:
        ax.annotate(r.claim[:32], (-np.log10(max(r.p_support, 1e-8)), -np.log10(max(r.q, 1e-8))),
                    fontsize=6, xytext=(3, 3), textcoords="offset points")
ax.set_xlabel("−log10(raw p)"); ax.set_ylabel("−log10(BH q)")
ax.set_title("E15: multiple-testing audit")
fig.tight_layout(); fig.savefig(OUTDIR / "figures_pq.png"); plt.close(fig)

body = f"""**Question.** With this many variants, which findings are real and which are the best of
many coin flips?  We collect the headline claims, apply Benjamini-Hochberg, and split the
three most important effects by period.

**Claims and corrected significance**

{md_table(show)}

**Period split**

{md_table(period)}

### What this says

* **{int(claims['survives 5%'].sum())} of {len(claims)} claims survive** a 5% BH correction.  The
  survivors are: within ±20 at 13:00 and 14:00, opening-range persistence (both sides), and
  the late-day fade of highs.  The losers include VWAP/POC/midpoint as point forecasts, the
  GEX peak, the round-number law, gap fills, the bottom-quintile bounce, the "within ±10 at
  13:00" claim (47%, p=0.30), and the training-mean drift.
* The strongest and most stable result is **not a point forecast** — it is the information
  clock: at 13:00 ET the close is within ±20 of the current price ~72% of the time, and the
  probability rises broadly with time.  Within ±10 is only 47% at 13:00; it becomes a
  majority only around 13:15–13:30.
* The **opening-range state** is the most useful directional classifier: above the 60-minute
  IB high at 13:00, the close stays above it ~72% of the time; below the IB low, it stays
  below ~82%.  This holds in both halves of the sample.
* The **last-10-minute fade of highs** survives correction but is concentrated on up days and
  is the kind of effect that can disappear in a bull regime.  Do not treat it as a law.
* The number of tests matters: a p=0.01 result among hundreds of variants is not impressive.
  This audit covers the 17 *headline* claims, not every exploratory variant; treat the
  remaining results in the per-experiment `results.csv` files as exploratory until they are
  replicated on new data.  The five survivors also have a plausible mechanism and a stable
  sign.

**Verdict.** The archive supports a *probabilistic* closing-price system, not an exact
prediction.  The robust mechanisms are (1) time-of-day information decay, (2) volatility-
scaled cones, and (3) opening-range regime persistence.  Everything else is either weak,
regime-dependent, or rejected.
"""
write_report(OUTDIR, "E15 — Robustness and multiple-testing audit", body, claims)
print(show.to_string(index=False)); print(period.round(3).to_string(index=False))

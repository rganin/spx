#!/usr/bin/env python3
"""Build the master results table and REPORT.md from the experiment outputs."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src.spxlib import wilson_ci, md_table

OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

def W(k, n):
    lo, hi = wilson_ci(int(k), int(n))
    return k / n, lo, hi

rows = []
def add(exp, name, pattern, rule, k, n, baseline, verdict, metric="hit rate"):
    rate, lo, hi = W(k, n)
    rows.append(dict(experiment=exp, name=name, pattern_type=pattern, rule=rule, n=n,
                     metric=metric, hit_rate=rate, ci_low=lo, ci_high=hi,
                     baseline=baseline, verdict=verdict))

# --- E01
e1 = pd.read_csv(ROOT / "experiments/E01_information_clock/results.csv")
for c, b, base in [("13:00", 20, "coin flip"), ("14:00", 20, "13:00 rate"),
                   ("15:00", 10, "13:00 rate"), ("15:50", 10, "13:00 rate")]:
    r = e1[e1.cutoff == c].iloc[0]
    col = f"w{b}"
    add("E01", f"information clock {c}", "time-of-day decay",
        f"P(|close − price at {c}| ≤ {b})", round(r[col] * r.n), r.n, base,
        "Accepted" if r[col] > .6 else "Partial", "hit rate")

# --- E02
e2 = pd.read_csv(ROOT / "experiments/E02_level_magnets/results.csv")
for anchor, nm in [("VWAP last 30m", "recent VWAP"), ("POC (open→T)", "session POC"),
                   ("day midpoint", "day midpoint")]:
    r = e2[(e2.cutoff == "13:00") & (e2.anchor == anchor)].iloc[0]
    add("E02", f"{nm} at 13:00", "level magnet",
        f"P(|close − {nm}| ≤ 10)", round(r.w10 * r.n), r.n, "current price 47.2%",
        "Rejected (worse than price)", "hit rate")

# --- E03
p3 = pd.read_csv(ROOT / "experiments/E03_round_numbers/results_pin.csv")
r = p3[(p3.cutoff == "13:00") & (p3.band == 5)].iloc[0]
add("E03", "exact-call base rate", "round strike / exactness",
    "P(|close − 13:00 price| ≤ 5)", r.hits, r.n, "within ±20 = 69.3%",
    "Rare; a 7340 call is a good day, not a law", "hit rate")
p3u = pd.read_csv(ROOT / "experiments/E03_round_numbers/results_uniformity.csv")
r3u = p3u[p3u.k == 5].iloc[0]
rows.append(dict(experiment="E03", name="close mod 5", pattern_type="round-number pinning",
                 rule=f"KS test vs uniform (p={r3u.ks_p:.2f})", n=int(r3u.n), metric="KS p",
                 hit_rate=float(r3u.ks_p), ci_low=np.nan, ci_high=np.nan,
                 baseline="uniform", verdict="Rejected"))

# --- E04 / E05 / E09 / E10 (skill rows; no binomial hit rate)
e4 = pd.read_csv(ROOT / "experiments/E04_reversion_momentum/results.csv")
r = e4[(e4.kind == "oos") & (e4.cutoff == "13:00")].sort_values("skill", ascending=False).iloc[0]
rows.append(dict(experiment="E04", name="best reversion/momentum rule", pattern_type="mean reversion vs momentum",
                 rule=f"{r.signal}: close = price + b·signal", n=int(r.n_test), metric="OOS skill",
                 hit_rate=r.skill, ci_low=np.nan, ci_high=np.nan,
                 baseline="0% (current price)", verdict="No economic edge"))

e5 = pd.read_csv(ROOT / "experiments/E05_day_type/results_switch.csv")
r = e5.sort_values("mae_train").iloc[0]
rows.append(dict(experiment="E05", name="best day-type switch", pattern_type="trend vs range conditioning",
                 rule=f"{r.anchor} when efficiency {'≤' if r.direction=='range->anchor' else '>'} {r.thr:.3f}",
                 n=55, metric="OOS skill", hit_rate=r.skill, ci_low=np.nan, ci_high=np.nan,
                 baseline="0% (current price)", verdict="Rejected (negative skill)"))

e9 = pd.read_csv(ROOT / "experiments/E09_point_models/results.csv")
best_model = e9[(e9.cutoff == "13:00") & (~e9.model.isin(["naive", "drift"]))].sort_values("mae").iloc[0]
rows.append(dict(experiment="E09", name=f"best point model ({best_model.model})", pattern_type="ML / regression point forecast",
                 rule="walk-forward, 24 causal features", n=int(best_model.n), metric="OOS skill",
                 hit_rate=best_model.skill, ci_low=np.nan, ci_high=np.nan,
                 baseline=f"MAE {best_model.base_mae:.2f}", verdict="Rejected at 13:00"))

e10 = pd.read_csv(ROOT / "experiments/E10_analog/results.csv")
r = e10[e10.cutoff == "13:00"].sort_values("mae").iloc[0]
rows.append(dict(experiment="E10", name="best analog matcher", pattern_type="chart-shape analog",
                 rule=f"{r.features}, k={int(r.k)}", n=int(r.n), metric="OOS skill",
                 hit_rate=r.skill, ci_low=np.nan, ci_high=np.nan,
                 baseline=f"MAE {r.base_mae:.2f}", verdict="Rejected"))

# --- E06
l10 = pd.read_csv(ROOT / "experiments/E06_last_10_minutes/last10_5m_proxy.csv")
top = l10[l10.pos >= .8]; bot = l10[l10.pos <= .2]
add("E06", "fade the late high", "last-10-minute extreme",
    "short when 15:50 price is in top 20% of day range", int((top.r10_official < 0).sum()), len(top),
    "coin flip 50%", "Accepted, regime-dependent", "hit rate (down)")
add("E06", "buy the late low", "last-10-minute extreme",
    "long when 15:50 price is in bottom 20% of day range", int((bot.r10_official > 0).sum()), len(bot),
    "coin flip 50%", "Rejected (no bounce)", "hit rate (up)")

# --- E07
e7 = pd.read_csv(ROOT / "experiments/E07_last_hour/results.csv") if (ROOT / "experiments/E07_last_hour/results.csv").exists() else None
# E07 writes last_hour.csv/auction.csv, not results.csv; use sessions
l7 = pd.read_csv(ROOT / "experiments/E07_last_hour/last_hour.csv")
z = l7[(l7.cutoff == "15:30") & (l7.pos >= .8)]
add("E07", "fade the last-30m high", "last-hour extreme",
    "short at 15:30 when price is in top 20% of range", int((z.r < 0).sum()), len(z),
    "coin flip 50%", "Weak / unstable", "hit rate (down)")

# --- E08/E14 coverage
pred14 = pd.read_csv(ROOT / "experiments/E14_system/predictions.csv")
for c, lev in [("13:00", 80), ("15:00", 80), ("15:30", 80), ("13:00", 90)]:
    g = pred14[pred14.cutoff == c]
    k = int(((g.C >= g[f"lo{lev}"]) & (g.C <= g[f"hi{lev}"])).sum())
    cov = k / len(g)
    verdict = ("Accepted (conservative)" if cov >= .85 else
               "Accepted (approx.)" if cov >= .75 else "Weak / under-covers")
    add("E14" if lev == 80 else "E08", f"{lev}% cone at {c}", "volatility cone",
        f"P(close inside {lev}% Student-t cone)", k, len(g), f"nominal {lev}%",
        verdict, "coverage")

r = pred14[pred14.cutoff == "13:00"]
add("E14", "band probability at 13:00", "probability calibration",
    "predicted vs realised P(|close−price|≤10)", int((r.y.abs() <= 10).sum()), len(r),
    f"mean predicted {r.p10.mean()*100:.0f}%", "Approximate / slightly under-confident", "hit rate")

# --- E11
e11 = pd.read_csv(ROOT / "experiments/E11_gamma_pinning/results.csv")
for a, nm in [("peak", "peak-gamma strike"), ("spot", "spot")]:
    r = e11[(e11.cutoff == "13:00") & (e11.anchor == a)].iloc[0]
    add("E11", nm, "0DTE gamma pinning", f"P(|close − {nm}| ≤ 5)", round(r.w5 * r.n), r.n,
        "spot 29.4%" if a != "spot" else "—", "Rejected" if a != "spot" else "Benchmark", "hit rate")

# --- E12
e12 = pd.read_csv(ROOT / "experiments/E12_opening_range/results.csv")
for st, ev, nm in [("above", "p_close_above", "above IB high"), ("below", "p_close_below", "below IB low")]:
    r = e12[(e12.window == "60m (09:30–10:30)") & (e12.cutoff == "13:00") & (e12.state == st)].iloc[0]
    add("E12", f"IB state {st}", "opening-range persistence",
        f"P(close {st} the 60m IB | state at 13:00)", round(r[ev] * r.n), r.n,
        "base rate 28.3%/29.9%", "Accepted", "hit rate")

# --- E13
e13 = pd.read_csv(ROOT / "experiments/E13_gaps/results.csv")
for gap, nm in [("up", "gap up fills"), ("down", "gap down fills")]:
    r = e13[(e13.gap == gap) & (e13.event == "touched prior close at any time")].iloc[0]
    add("E13", nm, "gap fill", "P(touch prior close at any time)", r.hits, r.n,
        "coin flip 50%", "Rejected as a law", "hit rate")

# --- E16 descriptive
e16 = pd.read_csv(ROOT / "experiments/E16_spike_timing/range_completion.csv")
r16 = e16[e16.cutoff == "13:00"]
rows.append(dict(experiment="E16", name="range completion at 13:00", pattern_type="spike timing / range",
                 rule="median % of full-day range already printed", n=len(r16), metric="median completion",
                 hit_rate=r16.completion.median(), ci_low=np.nan, ci_high=np.nan,
                 baseline="58.7% at 10:30", verdict="Descriptive support"))
rows.append(dict(experiment="E16", name="morning spike timing", pattern_type="spike timing / range",
                 rule="share of first >95th-pct 5m move in 09:30–10:30", n=127, metric="share",
                 hit_rate=.850, ci_low=np.nan, ci_high=np.nan,
                 baseline="uniform 1/6", verdict="Spikes are a morning phenomenon"))

# --- E17 applied
t17 = pd.read_csv(ROOT / "experiments/E17_applied/band_probabilities_5m.csv")
r17 = t17[(t17.cutoff == "14:00") & (t17.band == 20)].iloc[0]
add("E17", "close vs path probability", "applied probability",
    f"P(close inside ±20) = {r17.close_in*100:.0f}%, P(never touch) = {r17.never_touched*100:.0f}%",
    round(r17.close_in * 127), 127, f"never touch {r17.never_touched*100:.0f}%",
    "Use close probability only for expiry structures", "hit rate")
ib17 = pd.read_csv(ROOT / "experiments/E17_applied/ib_event_vs_trade.csv")
a17 = ib17[ib17.state == "above"]
rows.append(dict(experiment="E17", name="IB event is not a trade", pattern_type="applied probability",
                 rule="above 60m IB high at 13:00: P(close above) vs P(13:00→close up)",
                 n=len(a17), metric="trade hit rate", hit_rate=(a17.move > 0).mean(),
                 ci_low=np.nan, ci_high=np.nan, baseline="event probability 71.8%",
                 verdict="Classifier, not entry"))
e18f = pd.read_csv(ROOT / "experiments/E18_butterfly/fair_debit.csv")
r18f = e18f[(e18f.cutoff == "14:00") & (e18f.width == 20)].iloc[0]
rows.append(dict(experiment="E18", name="long butterfly fair debit", pattern_type="butterfly / long premium",
                 rule="±20-wing butterfly at nearest 5 strike, 14:00", n=int(r18f.n), metric="fair debit",
                 hit_rate=r18f.fair_debit, ci_low=r18f.ci_lo, ci_high=r18f.ci_hi,
                 baseline=f"P(any payoff) {r18f.p_any*100:.0f}%",
                 verdict=f"{r18f.fair_debit:.1f} pts fair debit"))
e18p = pd.read_csv(ROOT / "experiments/E18_butterfly/profit_at_debit.csv")
r18p = e18p[(e18p.cutoff == "14:00") & (e18p.debit == 2)].iloc[0]
add("E18", "long butterfly at 2-pt debit", "butterfly / long premium",
    "P(payoff > 2) for ±20-wing at 14:00", int(round(r18p.p_profit * r18p.n)), int(r18p.n),
    f"EV {r18p.ev:+.1f} pts", f"{r18p.p_profit*100:.0f}% profit probability", "hit rate")

# --- E19
e19par = pd.read_csv(ROOT / "experiments/E19_cheap_structures/pareto.csv")
par14 = e19par[e19par.cutoff == "14:00"].set_index("structure")
for struct, nm in [("butterfly W=20", "W=20 butterfly at 0.7F"),
                   ("butterfly W=5", "W=5 butterfly at 0.7F"),
                   ("condor 35/40 M=5", "±35/±40 condor at 0.7F")]:
    r = par14.loc[struct]
    rows.append(dict(experiment="E19", name=nm, pattern_type="butterfly / condor frontier",
                     rule=f"P(win) buying at 0.7 x fair, {struct}", n=127, metric="win rate",
                     hit_rate=r.P_win, ci_low=r.ci_lo, ci_high=r.ci_hi,
                     baseline=f"debit {r.D:.2f}, max return {r.max_return*100:.0f}%",
                     verdict=f"{r.P_win*100:.0f}% win, {r.max_return*100:.0f}% max return"))

# --- E15
cl = pd.read_csv(ROOT / "experiments/E15_robustness/claims.csv")
surv = int(cl["survives 5%"].sum())
rows.append(dict(experiment="E15", name="multiple-testing audit", pattern_type="robustness",
                 rule="BH correction across headline claims", n=len(cl), metric="claims surviving",
                 hit_rate=surv / len(cl), ci_low=np.nan, ci_high=np.nan,
                 baseline=f"{len(cl)} claims", verdict=f"{surv}/{len(cl)} survive 5% BH"))

master = pd.DataFrame(rows)
master.to_csv(OUT / "master_results.csv", index=False)

# --- markdown table
def fmt_pct(x):
    return f"{x*100:.1f}%"

tbl = master.copy()
def _hit(row):
    if row.metric == "OOS skill":
        return f"{row.hit_rate:+.1%}"
    if row.metric == "KS p":
        return f"p={row.hit_rate:.2f}"
    if row.metric in ("fair debit", "breakeven credit"):
        return f"{row.hit_rate:.1f} pts"
    return fmt_pct(row.hit_rate)
tbl["hit"] = tbl.apply(_hit, axis=1)
def _ci(row):
    if pd.isna(row.ci_low):
        return "—"
    if row.metric == "fair debit":
        return f"{row.ci_low:.1f}–{row.ci_high:.1f}"
    return f"{row.ci_low*100:.0f}–{row.ci_high*100:.0f}%"
tbl["95% CI"] = tbl.apply(_ci, axis=1)
tbl = tbl[["experiment", "name", "pattern_type", "rule", "n", "hit", "95% CI", "baseline", "verdict"]]
tbl.columns = ["exp", "experiment", "pattern type", "rule / event", "n", "hit rate", "95% CI", "baseline", "verdict"]

# --- key numbers for narrative
g13 = e1[e1.cutoff == "13:00"].iloc[0]
g14 = e1[e1.cutoff == "14:00"].iloc[0]
g15 = e1[e1.cutoff == "15:00"].iloc[0]
g1550 = e1[e1.cutoff == "15:50"].iloc[0]
m13 = pred14[pred14.cutoff == "13:00"]
m15 = pred14[pred14.cutoff == "15:00"]
m1530 = pred14[pred14.cutoff == "15:30"]
cov13 = ((m13.C >= m13.lo80) & (m13.C <= m13.hi80)).mean()
cov15 = ((m15.C >= m15.lo80) & (m15.C <= m15.hi80)).mean()
cov1530 = ((m1530.C >= m1530.lo80) & (m1530.C <= m1530.hi80)).mean()
w13 = (m13.hi80 - m13.lo80).mean()
w15 = (m15.hi80 - m15.lo80).mean()
w1530 = (m1530.hi80 - m1530.lo80).mean()
m14 = pred14[pred14.cutoff == "14:00"]
w14 = (m14.hi80 - m14.lo80).mean()
cov14 = ((m14.C >= m14.lo80) & (m14.C <= m14.hi80)).mean()
ib_above = e12[(e12.window == "60m (09:30–10:30)") & (e12.cutoff == "13:00") & (e12.state == "above")].iloc[0]
ib_below = e12[(e12.window == "60m (09:30–10:30)") & (e12.cutoff == "13:00") & (e12.state == "below")].iloc[0]
top_rate = (top.r10_official < 0).mean(); bot_rate = (bot.r10_official > 0).mean()
t17 = pd.read_csv(ROOT / "experiments/E17_applied/band_probabilities_5m.csv")
r17_14 = t17[(t17.cutoff == "14:00") & (t17.band == 20)].iloc[0]
r17_15 = t17[(t17.cutoff == "15:00") & (t17.band == 20)].iloc[0]
ib17 = pd.read_csv(ROOT / "experiments/E17_applied/ib_event_vs_trade.csv")
ib17a = ib17[ib17.state == "above"]; ib17b = ib17[ib17.state == "below"]
e18f = pd.read_csv(ROOT / "experiments/E18_butterfly/fair_debit.csv")
r18 = e18f[(e18f.cutoff == "14:00") & (e18f.width == 20)].iloc[0]
e18p = pd.read_csv(ROOT / "experiments/E18_butterfly/profit_at_debit.csv")
r18p2 = e18p[(e18p.cutoff == "14:00") & (e18p.debit == 2)].iloc[0]
r18p5 = e18p[(e18p.cutoff == "14:00") & (e18p.debit == 5)].iloc[0]
near18 = pd.read_csv(ROOT / "experiments/E18_butterfly/near_center.csv")
cond18 = pd.read_csv(ROOT / "experiments/E18_butterfly/conditional_fair.csv")
r13f = e18f[(e18f.cutoff == "13:00") & (e18f.width == 20)].iloc[0]
r14f = e18f[(e18f.cutoff == "14:00") & (e18f.width == 20)].iloc[0]
r15f = e18f[(e18f.cutoff == "15:00") & (e18f.width == 20)].iloc[0]
p13_2 = e18p[(e18p.cutoff == "13:00") & (e18p.debit == 2)].iloc[0]
p15_2 = e18p[(e18p.cutoff == "15:00") & (e18p.debit == 2)].iloc[0]
n14_5 = near18[(near18.cutoff == "14:00") & (near18.band == 5)].iloc[0]
n14_10 = near18[(near18.cutoff == "14:00") & (near18.band == 10)].iloc[0]
n14_20 = near18[(near18.cutoff == "14:00") & (near18.band == 20)].iloc[0]
n13_5 = near18[(near18.cutoff == "13:00") & (near18.band == 5)].iloc[0]
n13_10 = near18[(near18.cutoff == "13:00") & (near18.band == 10)].iloc[0]
n13_20 = near18[(near18.cutoff == "13:00") & (near18.band == 20)].iloc[0]
n15_5 = near18[(near18.cutoff == "15:00") & (near18.band == 5)].iloc[0]
n15_10 = near18[(near18.cutoff == "15:00") & (near18.band == 10)].iloc[0]
n15_20 = near18[(near18.cutoff == "15:00") & (near18.band == 20)].iloc[0]
c14_wide = cond18[(cond18.cutoff == "14:00") & (cond18["filter"] == "vol regime") & (cond18.group == "wide")].iloc[0]
c14_below = cond18[(cond18.cutoff == "14:00") & (cond18["filter"] == "IB state") & (cond18.group == "below")].iloc[0]
e19par_all = pd.read_csv(ROOT / "experiments/E19_cheap_structures/pareto.csv")
p14 = e19par_all[e19par_all.cutoff == "14:00"].set_index("structure")
p15 = e19par_all[e19par_all.cutoff == "15:00"].set_index("structure")
e19tick = pd.read_csv(ROOT / "experiments/E19_cheap_structures/cheap_ticket.csv")
tk14_035 = e19tick[(e19tick.cutoff == "14:00") & (e19tick.quote == 0.35)].iloc[0]
e19vis = pd.read_csv(ROOT / "experiments/E19_cheap_structures/visibility.csv")
v14 = e19vis[(e19vis.cutoff == "14:00") & (e19vis.group == "all")].iloc[0]
fade17 = pd.read_csv(ROOT / "experiments/E17_applied/late_fade_path_1m.csv")
e11p = e11[(e11.cutoff == "13:00") & (e11.anchor == "peak")].iloc[0]
e11s = e11[(e11.cutoff == "13:00") & (e11.anchor == "spot")].iloc[0]

report = f"""# SPX closing-price research — what actually predicts the 16:00 print?

**Dataset:** 127 sessions, 2026-05-19 → 2026-11-17, 5-minute bars; 65 sessions with
1-minute bars and a 16:00 official print; 0DTE GEX snapshots for ~57 sessions.
Target: official daily close from `features/daily.csv`.  All features are causal at the
cutoff; daily ATR/VIX are lagged one session.  *CT = ET − 1.*

**Scope.** 19 experiment families and **more than 500 scored variants**: 72 five-minute
cutoffs, 24 candidate levels, 11 signals, 9 volatility scales, 7 point models, 16 analog
configurations, 11 GEX anchors, three opening-range definitions, and the full 1-minute
last-10-minutes grid.  Every result is in a per-experiment `results.csv`; the master table
below is the short list.

---

## The answer in one page

1. **The close is not knowable exactly at 12:00–13:00 CT.**  At **13:00 ET (12:00 CT)** the
   median error of “close = current price” is **{g13.medae:.1f} points**, the MAE is
   **{g13.mae:.1f}**, only **{g13.w10*100:.0f}%** of closes are within ±10, and
   **{g13.w20*100:.0f}%** are within ±20.  At **14:00 ET (13:00 CT)** it is
   **{g14.w10*100:.0f}% / {g14.w20*100:.0f}%.**
2. **A perfect-looking call is rare.**  At 13:00, only **1.6%** of closes are within 0.5
   points of the current price, **4.7%** within 1 point, and **26.8%** within 5.  The
   2026-11-17 7340 call (close 7340.53, price 7333.99 at 13:00) was a good day, not a
   repeatable law.
3. **No point forecast beats the current price.**  VWAP, POC, midpoint, opening range, prior
   day, round strikes, GEX peak, ridge/lasso/RF/GBM/kNN and chart analogs all lose out of
   sample at 13:00.  The best ML model is **{best_model.mae:.1f} MAE vs {best_model.base_mae:.1f}** for naive
   (skill {best_model.skill:+.1%}).
4. **The distribution is predictable.**  A volatility-scaled Student-t cone covers the close
   **{cov13*100:.0f}%** of the time at 13:00 and **{cov15*100:.0f}%** at 15:00 for a nominal
   80% band.  The 80% half-width falls from about **{w13/2:.0f} points at
   13:00** to **{w15/2:.0f} at 15:00**.
5. **Opening-range persistence is the one strong directional fact.**  At 13:00, if price is
   above the 60-minute IB high, the close is above it **{ib_above.p_close_above*100:.0f}%** of
   the time; if below the IB low, it is below **{ib_below.p_close_below*100:.0f}%**.
6. **The last 10 minutes are noise, not a magnet.**  There is no reliable “spike up from the
   lows” (**{bot_rate*100:.0f}%** of bottom-quintile days close up).  The measurable effect is
   the opposite and asymmetric: late highs fade (**{top_rate*100:.0f}%** of top-quintile days
   close down, mean −5.1 pts), concentrated on up days and likely regime-dependent.
7. **Gaps do not reliably fill** (up **53%**, down **39%**), and **GEX peak strikes do not
   beat spot** (within ±5: **{e11p.w5*100:.0f}%** vs **{e11s.w5*100:.0f}%**).
8. **A cheap structure's win rate is fixed by arithmetic, not by the chart.**  For any
   butterfly or condor, `P(win) × average winner multiple = fair / debit`.  A fairly-priced
   0.35 ticket that pays 13x wins **~14%** of the time; to get **80–92%** you must buy a wide
   condor or a W=30 butterfly, and the payoff is then only **1.5–2.3x**.  The edge is buying
   **below fair**, never the pin probability by itself (E19).

> Your gut is reading the *shape of the distribution* correctly — by 13:00 CT the close is
> usually in a ±20–30 point neighborhood of the current price.  It is not reading an exact
> level.  The system below makes that neighborhood explicit and calibrated.

---

## Master results table

`hit rate` is the event named in the rule; `OOS skill` is 1 − MAE_model/MAE_naive on
held-out data.  CIs are Wilson 95% for hit rates.

{md_table(tbl)}

---

## What works, what doesn't

### Accepted (with caveats)

| Finding | Evidence | Why it matters |
|---|---|---|
| **Information clock** | at 13:00 ±20 = {g13.w20*100:.0f}%; at 14:00 = {g14.w20*100:.0f}%; at 15:00 ±10 = {g15.w10*100:.0f}%; at 15:50 ±10 = {g1550.w10*100:.0f}% | the cone narrows broadly with time; this is the backbone of the system |
| **Volatility cone** | 80% coverage {cov13*100:.0f}% at 13:00, {cov15*100:.0f}% at 15:00; 90% coverage 91% | forecast the distribution, not the point |
| **Opening-range persistence** | above IB high → {ib_above.p_close_above*100:.0f}% close above; below IB low → {ib_below.p_close_below*100:.0f}% close below; stable in both halves | the best “area on the chart” signal |
| **Late-high fade** | top 20% of range at 15:50: {top_rate*100:.0f}% close down, mean −5.1 pts (n=28) | real in this sample, but asymmetric and regime-dependent |
| **Morning range completion** | median **96%** of the full-day range is printed by 13:00; 71% of highs and 70% of lows are already set | the 13:00 chart contains the day's shape, not its close |
| **Long-butterfly fair debit** | ±20 at nearest 5 strike: **10.1 pts** at 14:00; 2-pt debit → 79% profit probability | the practical bridge from probabilities to a butterfly trade |

### Rejected

| Hypothesis | Result |
|---|---|
| “The close is determined at 12:00–13:00 CT” | ±10 only {g13.w10*100:.0f}% / ±20 {g13.w20*100:.0f}% at 13:00 ET; a ±20 call is respectable, a ±5 call is not |
| VWAP / POC / midpoint is a magnet | recent VWAP is close (+0.07 pts MAE), but session POC and midpoint are +6 to +7 points worse; BH q ≈ 1 |
| Round strikes / 7340 butterfly | close mod 5 is uniform (KS p=0.70); exact 0.5-pt calls 1.6% |
| GEX peak / max pain / max OI pin | GEX peak within ±5 {e11p.w5*100:.0f}% vs spot {e11s.w5*100:.0f}%; max pain 8+ points worse |
| Last-10-minute spike from lows | bottom quintile up only {bot_rate*100:.0f}%; no reversion to 13:00 price/VWAP/POC |
| ML / regression / analog point forecasts | all negative or insignificant OOS at 13:00; best +2% at 14:00 with q≈0.9 |
| Gap fill law | up gaps 53%, down gaps 39%; bigger gaps fill *less* |
| Prior-day high/low as magnets | close inside prior range only 42% |

---

## Hypothesis scorecard (the user's claims)

| Claim | Verdict | Number |
|---|---|---|
| “Most days I can determine the close by 12:00–13:00 CT.” | **Partially true** | At 13:00 ET: ±20 **{g13.w20*100:.0f}%**, ±10 **{g13.w10*100:.0f}%**; at 14:00 ET: ±20 **{g14.w20*100:.0f}%**, ±10 **{g14.w10*100:.0f}%**.  Exact (±0.5) is 1.6%. |
| “Morning dip, then a last-10-minute spike to my predicted value.” | **Mostly false** | Bottom-quintile last-10m up rate **{bot_rate*100:.0f}%**; no reversion to 13:00/VWAP/POC.  The 2026-11-17 +15-pt last-10m move was large (~1.9σ), but not unprecedented. |
| “A butterfly at 7340 pinned the close.” | **One good day** | Close within ±0.5 of the 13:00 price: **1.6%**; within ±5: **26.8%**.  GEX peak within ±5: **6%**, spot **29%**. |
| “There is a certain period that tells precisely where it will close.” | **Yes, but late** | At 15:50, ±10 **{g1550.w10*100:.0f}%**; at 15:00, ±10 **{g15.w10*100:.0f}%**.  At 13:00 the useful statement is a ±20–26-point cone, not a level. |
| “I see areas on the chart that act as magnets.” | **Only the opening range** | Above 60m IB high at 13:00 → **{ib_above.p_close_above*100:.0f}%** close above; below → **{ib_below.p_close_below*100:.0f}%** below.  VWAP/POC/prior-day/round strikes do not attract the close. |
| “I want a small debit and an 80%+ win on a butterfly.” | **Only at a deep discount** | For a ±20-wing butterfly, an 80% historical win rate requires debit **<1.4 pts at 14:00** or **<5.6 at 15:00**; at fair value (~10.1) the win rate is only **54%**; at 13:00 the any-payoff rate is 69%, so 80% is impossible. |
| “A 0.35 butterfly that pays 13x can win often.” | **No — 14%** | `P(win) x multiple = F/D`. A fairly-priced 0.35 ticket at 14:00 is a W=5 butterfly ~15 pts OTM: **14% win**, **7.7x** average winner. High probability and high multiple cannot coexist at fair value (E19). |

---

## Applying the 80%+ numbers

The important distinction is **what you are paid on**.  A high probability of the close being
inside a band is not the same as a high probability of the path never touching it, and neither
is the same as a profitable directional trade after entry price and costs.

| 80%+ finding | Probability | Correct use | Wrong use |
|---|---:|---|---|
| 14:00 ET, close within ±20 | **{r17_14.close_in*100:.0f}%** | expiry-only butterfly / pin structure; choose strikes outside the band | short strangle with a stop: path never touches only **{r17_14.never_touched*100:.0f}%** |
| 15:00 ET, close within ±20 | **{r17_15.close_in*100:.0f}%** | late pin / expiry structure; never-touch **{r17_15.never_touched*100:.0f}%** | assuming 90% means “will not move 20 points” |
| Above 60m IB high at 13:00 | **71.8%** close above IB | regime filter / butterfly center selection | buying at 13:00: mean move **{ib17a.move.mean():+.1f} pts**, P(up) **{(ib17a.move>0).mean()*100:.0f}%** |
| Below 60m IB low at 13:00 | **82.1%** close below IB | regime filter / stay short-biased | shorting at 13:00: mean move **{ib17b.move.mean():+.1f} pts**, P(up) **{(ib17b.move>0).mean()*100:.0f}%** |
| Top 20% of range at 15:50 | **{top_rate*100:.0f}%** close down | small tactical fade, stop 10, target close | holding without a stop; bottom-quintile bounce has no edge |
| ±20 long butterfly at 14:00 | **{r18.p_any*100:.0f}%** any payoff | buy only below fair debit **{r18.fair_debit:.1f} pts** | paying more than fair and calling it an 82% win rate |

**Why the IB event is not a trade.**  Above the IB high, the close is above the high 71.8% of
the time, but the price is already **14.7 points above** the high on average; the mean move
from 13:00 to the close is **−4.0 points** and the chance of finishing above the 13:00 price
is only **48.7%**.  The event is real; the edge is already in the price.

**Long-butterfly math.**  A butterfly is a tent, not a binary bet: its expiration value is
`max(0, W − |close − K|)`, so its fair value is `F = E[payoff]`, not `W·(1−p)`.  At 14:00 a
±20 butterfly centered at the nearest 5 strike is worth **{r18.fair_debit:.1f} points**
(95% CI {r18.ci_lo:.1f}–{r18.ci_hi:.1f}); buy only below that, preferably with a margin.
At a **2-point debit**, the historical profit probability is **{r18p2.p_profit*100:.0f}%**
with EV **{r18p2.ev:+.1f} points**; at 5 points it is **{r18p5.p_profit*100:.0f}%** and EV
**{r18p5.ev:+.1f}**.  The 82% is not an edge by itself; the edge is the gap between the quoted
debit and `F`.

**The late-high fade, honestly.**  Using the official close, the top 20% rule is
**22/28 = {top_rate*100:.0f}%** with mean **+5.1 points**, median +4.3, worst **−7.9**, profit factor 7.5.
With the 15:55 bar proxy it looks like 24/28 (86%) — a useful reminder that the last five
minutes decide whether the trade worked.  The effect was negative in May and had a −7.9 loser
in July; it is a small, regime-dependent tactical rule, not a law.

**The one-sentence application:** use **P(close inside)** for expiry structures, **P(never
touched)** for anything with a stop, and treat the IB probability as a **classifier** because
the entry price has already moved past the level.  The late-high fade is the only 80%-ish
tactical rule that survives costs, and only with a stop and small size.

---

## If your goal is a long butterfly: the exact decision card

**Your trade:** buy a long SPX butterfly, hold to expiration, profit if the official close is
near the center.  **W is the distance from center to each wing**: `W=20` means strikes
`K−20 / K / K+20` (40-point total span); a broker’s “20-wide” butterfly is often
`K−10 / K / K+10` (W=10 here).  For European cash-settled SPX options, **path doesn’t matter** — only the
close.  The correct decision variable is the **fair debit** `F = E[max(0, W − |close − K|)]`.

**Step 1 — Center.**  At 14:00 ET, take the last completed 5m close `P`; set
`K = floor(P/5 + 0.5) × 5`.  This nearest-5 strike is the best center in the archive: fair
debit **10.1** for W=20, vs 9.9 for nearest-10, 8.7 for nearest-25, 7.4 for VWAP, 5.2 for
IB midpoint, 2.6 for prior close.

**Step 2 — Fair debit.**  For `K−W, K, K+W`, W=20:

| cutoff ET (CT) | fair debit F | P(any payoff) | P(profit at D=2) | EV at D=2 | max payoff at D=2 | P(close within ±5) | ±10 | ±20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 13:00 (12:00) | **{r13f.fair_debit:.1f}** | {r13f.p_any*100:.0f}% | {p13_2.p_profit*100:.0f}% | {p13_2.ev:+.1f} | 18 | {n13_5.rate*100:.0f}% | {n13_10.rate*100:.0f}% | {n13_20.rate*100:.0f}% |
| **14:00 (13:00)** | **{r14f.fair_debit:.1f}** | **{r14f.p_any*100:.0f}%** | **{r18p2.p_profit*100:.0f}%** | **{r18p2.ev:+.1f}** | **18** | **{n14_5.rate*100:.0f}%** | **{n14_10.rate*100:.0f}%** | **{n14_20.rate*100:.0f}%** |
| 15:00 (14:00) | **{r15f.fair_debit:.1f}** | {r15f.p_any*100:.0f}% | {p15_2.p_profit*100:.0f}% | {p15_2.ev:+.1f} | 18 | {n15_5.rate*100:.0f}% | {n15_10.rate*100:.0f}% | {n15_20.rate*100:.0f}% |

**Step 3 — Buy only if the debit is below F.**  Demand a margin, e.g. `D ≤ 0.7F`, because the
sample is small.  At 14:00 that means paying **≤ ~7 points** for a ±20 butterfly with a fair
value of 10.1.  The honest 80% constraint: to have an **80% historical win rate** the debit
must be below the 20th percentile of payoff — **0 pts at 13:00, 1.4 pts at 14:00, 5.6 pts at
15:00** for W=20.  At a 2-point debit the 14:00 win rate is **79%** and EV +8.1; at fair value
(~10.1) it is only ~54%.  **Do not assume a 2-point quote exists** — the option market usually
prices near F.  The edge is the gap, not the hit rate.

**Step 4 — Width.**  Default W=20.  W=10 is cheaper (fair 3.1 at 14:00) but has a narrower
tent; W=30 is worth 18.9 but costs more and needs a bigger move tolerance.  Match width to the
debit you can lose and to the day’s range.

**Step 5 — Filters.**  At 14:00, a wide-range day has fair debit **{c14_wide.fair_debit:.1f}**
(vs 10.1 average), and a below-IB-low day **{c14_below.fair_debit:.1f}** (vs 11.8 above).  On
those days demand a cheaper debit, use wider wings, or skip.  The average 10.1 is not the
right price on a wide trend day.

**Step 6 — No stop for a hold-to-expiration butterfly.**  The path can touch the wings and
still settle inside.  Max loss is the debit.  If you cannot hold to expiration, you are
trading the mark, which is a different (path/vol) trade from this analysis.

**Exactness reality:** at 14:00 the chance of closing within ±2.5 of the center strike is only
**{near18[(near18.cutoff=='14:00')&(near18.band==2.5)].rate.iloc[0]*100:.0f}%**; within ±5 it is
**{n14_5.rate*100:.0f}%**, within ±10 **{n14_10.rate*100:.0f}%**, within ±20 **{n14_20.rate*100:.0f}%**.  The
20-wide butterfly is a **band** trade, not an exact-pin trade.  If you need a perfect pin to
profit, the probability is too low; the fair-debit calculation is what makes the trade
investable.

---

## If your goal is a *cheap* ticket: the probability you are actually buying

This is the part that decides the whole strategy.  For any structure with historical fair
value `F` bought for debit `D`:

`P(win) × (average winner multiple) = F / D`

At fair value the product is **1** and the edge is **zero**.  Structure choice does not create
edge — it only chooses where you sit on the curve.  Buying below fair is the *only* edge.

**The single-shot menu at 14:00 ET, buying at 0.7 × fair:**

| structure | debit | P(win) | 95% CI | max payoff | max return | EV |
|---|---:|---:|---|---:|---:|---:|
| condor ±35/±40 (flat top 5) | {p14.loc["condor 35/40 M=5"].D:.2f} | **{p14.loc["condor 35/40 M=5"].P_win*100:.0f}%** | {p14.loc["condor 35/40 M=5"].ci_lo*100:.0f}–{p14.loc["condor 35/40 M=5"].ci_hi*100:.0f}% | 5 | +{p14.loc["condor 35/40 M=5"].max_return*100:.0f}% | +{p14.loc["condor 35/40 M=5"].ev_pct*100:.0f}% |
| condor ±20/±25 (flat top 5) | {p14.loc["condor 20/25 M=5"].D:.2f} | **{p14.loc["condor 20/25 M=5"].P_win*100:.0f}%** | {p14.loc["condor 20/25 M=5"].ci_lo*100:.0f}–{p14.loc["condor 20/25 M=5"].ci_hi*100:.0f}% | 5 | +{p14.loc["condor 20/25 M=5"].max_return*100:.0f}% | +{p14.loc["condor 20/25 M=5"].ev_pct*100:.0f}% |
| butterfly W=30 | {p14.loc["butterfly W=30"].D:.2f} | **{p14.loc["butterfly W=30"].P_win*100:.0f}%** | {p14.loc["butterfly W=30"].ci_lo*100:.0f}–{p14.loc["butterfly W=30"].ci_hi*100:.0f}% | 30 | +{p14.loc["butterfly W=30"].max_return*100:.0f}% | +{p14.loc["butterfly W=30"].ev_pct*100:.0f}% |
| butterfly W=20 | {p14.loc["butterfly W=20"].D:.2f} | **{p14.loc["butterfly W=20"].P_win*100:.0f}%** | {p14.loc["butterfly W=20"].ci_lo*100:.0f}–{p14.loc["butterfly W=20"].ci_hi*100:.0f}% | 20 | +{p14.loc["butterfly W=20"].max_return*100:.0f}% | +{p14.loc["butterfly W=20"].ev_pct*100:.0f}% |
| butterfly W=10 | {p14.loc["butterfly W=10"].D:.2f} | **{p14.loc["butterfly W=10"].P_win*100:.0f}%** | {p14.loc["butterfly W=10"].ci_lo*100:.0f}–{p14.loc["butterfly W=10"].ci_hi*100:.0f}% | 10 | +{p14.loc["butterfly W=10"].max_return*100:.0f}% | +{p14.loc["butterfly W=10"].ev_pct*100:.0f}% |
| butterfly W=5 | {p14.loc["butterfly W=5"].D:.2f} | **{p14.loc["butterfly W=5"].P_win*100:.0f}%** | {p14.loc["butterfly W=5"].ci_lo*100:.0f}–{p14.loc["butterfly W=5"].ci_hi*100:.0f}% | 5 | +{p14.loc["butterfly W=5"].max_return*100:.0f}% | +{p14.loc["butterfly W=5"].ev_pct*100:.0f}% |

Every row has the **same expected value** because every row is bought at the same 30%
discount.  The row you pick is purely a probability/payoff preference:

* **90%+ win** → wide condor, ~1.5x max return.
* **~75% win** → W=30 butterfly, ~2.3x.
* **~65% win** → W=20 butterfly, ~2.9x.
* **~25% win** → W=5 butterfly, ~8x.  This is the “0.35 for 4.65” class.

**Your 2026-11-17 trade, audited.**  A fairly-priced 0.35 at 14:00 is a W=5 butterfly about 15
points from spot: **{tk14_035.P_win*100:.0f}%** win rate, {tk14_035.avg_win:.1f}x average
winner, {tk14_035.max_multiple:.0f}x maximum.  Yours was worth ~0.55, so 0.35 was a real 36%
discount and the 4.65 payoff was the ~18% branch — a good trade, not a repeatable 80% trade.

**How visible is the close?**  At 14:00 the median absolute error is **{v14.median_abs:.0f}
points** and the 80% half-width is **{v14.half80:.0f} points** ({v14.p20*100:.0f}% of closes
land within ±20).  By 15:00 that narrows to {e19vis[(e19vis.cutoff=="15:00")&(e19vis.group=="all")].median_abs.iloc[0]:.0f}
points median / {e19vis[(e19vis.cutoff=="15:00")&(e19vis.group=="all")].half80.iloc[0]:.0f}
points for 80%.  On narrow-range days it is roughly half that; on wide days roughly double.

**The procedure.**  At 14:00 ET take the last completed 5m close, center at the nearest 5
strike, price the candidate structures with `src/ticket.py`, and **trade only what quotes at
≤ 0.7 × fair**.  If nothing does, there is no trade — that is the discipline that turns a gut
feel into a positive-expectancy system.

---

## What to do tomorrow

* **At 13:00 ET (12:00 CT):** write down the current price, the 80% band (±≈26 points in
  this sample), and the IB state.  A useful call is “close = 7334 ± 26, 69% chance within
  ±20”, not “close = 7340.”
* **At 14:00 ET (13:00 CT):** the band is tighter (±≈19; ±20 hit rate 82%).  This is the
  best compromise between timing and precision.
* **At 15:00–15:30 ET:** the cone is ±≈15/±13; only now can a ±5–10 point call be taken
  seriously.
* **Direction:** use the 60-minute IB state at 13:00.  Above the IB high, the close is above
  it 72% of the time; below the IB low, 82% below.  Do not use VWAP/POC/round strikes.
* **Last 10 minutes:** do not expect a rescue.  If you are at 15:50 and the print is at the
  top 20% of the day’s range, history says it fades (79%, n=28), but that is a small,
  regime-dependent effect; if you are at the bottom, there is no reliable bounce.
* **If you trade butterflies/condors:** at 14:00 centre on the nearest 5 strike, price the
  candidate structures with `src/ticket.py`, and buy only what quotes at **≤ 0.7 × fair**.
  Choose the row by desired probability: wide condor ≈ 90% win / 1.5x, W=20 butterfly ≈ 65% /
  2x, W=5 off-centre ≈ 25% / 8x.  A cheap ticket that pays 10x cannot also win 80% of the time.
* **Keep a prediction log.**  Record timestamp, price, your point call, your interval, and
  the IB state.  After 20–30 days, compare your Brier score and interval coverage with the
  E14 system.  That is the only way to test whether your gut adds information beyond the
  cone.

---

## The system (E14)

At any cutoff:

1. **Point estimate = the current price.**  Not a model output.  This is the honest result of
   E02/E04/E09/E10.
2. **Cone = Student-t fit to `z = (close − price)/s`**, where
   `s = 0.25 · today's range + 0.75 · (5m realized vol × √bars remaining)`.
   The t-distribution is fit only on prior sessions (walk-forward).
3. **Probabilities** from the same t: P(|close−price| ≤ 5/10/20/30), P(inside the current
   range), and opening-range scenario probabilities from E12.

**Out-of-sample performance (67 sessions per cutoff):**

| cutoff ET (CT) | point | 80% half-width | 80% coverage | 90% coverage | P(±10) predicted → realised |
|---|---|---|---|---|---|
| 12:00 (11:00) | price | ±33 | {((pred14[pred14.cutoff=='12:00'].C>=pred14[pred14.cutoff=='12:00'].lo80)&(pred14[pred14.cutoff=='12:00'].C<=pred14[pred14.cutoff=='12:00'].hi80)).mean()*100:.0f}% | {((pred14[pred14.cutoff=='12:00'].C>=pred14[pred14.cutoff=='12:00'].lo90)&(pred14[pred14.cutoff=='12:00'].C<=pred14[pred14.cutoff=='12:00'].hi90)).mean()*100:.0f}% | {pred14[pred14.cutoff=='12:00'].p10.mean()*100:.0f}% → {(pred14[pred14.cutoff=='12:00'].y.abs()<=10).mean()*100:.0f}% |
| **13:00 (12:00)** | price | **±{w13/2:.0f}** | **{cov13*100:.0f}%** | **{((m13.C>=m13.lo90)&(m13.C<=m13.hi90)).mean()*100:.0f}%** | **{m13.p10.mean()*100:.0f}% → {(m13.y.abs()<=10).mean()*100:.0f}%** |
| 14:00 (13:00) | price | ±{w14/2:.0f} | {((pred14[pred14.cutoff=='14:00'].C>=pred14[pred14.cutoff=='14:00'].lo80)&(pred14[pred14.cutoff=='14:00'].C<=pred14[pred14.cutoff=='14:00'].hi80)).mean()*100:.0f}% | {((pred14[pred14.cutoff=='14:00'].C>=pred14[pred14.cutoff=='14:00'].lo90)&(pred14[pred14.cutoff=='14:00'].C<=pred14[pred14.cutoff=='14:00'].hi90)).mean()*100:.0f}% | {pred14[pred14.cutoff=='14:00'].p10.mean()*100:.0f}% → {(pred14[pred14.cutoff=='14:00'].y.abs()<=10).mean()*100:.0f}% |
| 15:00 (14:00) | price | ±{w15/2:.0f} | {cov15*100:.0f}% | {((m15.C>=m15.lo90)&(m15.C<=m15.hi90)).mean()*100:.0f}% | {m15.p10.mean()*100:.0f}% → {(m15.y.abs()<=10).mean()*100:.0f}% |
| 15:30 (14:30) | price | ±{w1530/2:.0f} | {cov1530*100:.0f}% | {((m1530.C>=m1530.lo90)&(m1530.C<=m1530.hi90)).mean()*100:.0f}% | {m1530.p10.mean()*100:.0f}% → {(m1530.y.abs()<=10).mean()*100:.0f}% |

**How to read a call:** “At 13:00 ET the close will be 7334 ± 26 points (80%), with about a
46% chance of being within ±10 and a 73% chance of being within ±20.”  If price is above the
60-minute IB high, add “and it is likely to stay above the IB high” (72%); below the IB low,
“likely to stay below” (82%).

---

## The experiments

| # | folder | question | verdict |
|---|---|---|---|
| E01 | `experiments/E01_information_clock` | how fast does the close become knowable? | accepted: strong information clock |
| E02 | `experiments/E02_level_magnets` | do VWAP/POC/midpoint/prior levels attract the close? | rejected as point forecasts |
| E03 | `experiments/E03_round_numbers` | do round strikes pin the close? | rejected |
| E04 | `experiments/E04_reversion_momentum` | reversion or momentum? | no economic edge |
| E05 | `experiments/E05_day_type` | does trend/range classification help? | not for the center; helps width |
| E06 | `experiments/E06_last_10_minutes` | last-10-minute spike / fade? | no bounce; late-high fade survives |
| E07 | `experiments/E07_last_hour` | last-hour reversion / closing auction? | no reversion; auction is small |
| E08 | `experiments/E08_volatility_cone` | can the cone be calibrated? | accepted with caveats |
| E09 | `experiments/E09_point_models` | can ML beat the current price? | rejected |
| E10 | `experiments/E10_analog` | do chart analogs help? | rejected |
| E11 | `experiments/E11_gamma_pinning` | does 0DTE gamma pin the close? | rejected |
| E12 | `experiments/E12_opening_range` | does the opening range persist? | accepted |
| E13 | `experiments/E13_gaps` | do gaps fill? | rejected as a law |
| E14 | `experiments/E14_system` | build the deployable system | accepted |
| E15 | `experiments/E15_robustness` | what survives multiple testing? | 5/17 claims survive |
| E16 | `experiments/E16_spike_timing` | when do spikes happen; how much of the day is printed by 13:00? | 96% of range, but not the direction |
| E17 | `experiments/E17_applied` | which 80%+ probabilities are actually usable? | close vs touch vs trade; butterfly breakeven |
| E18 | `experiments/E18_butterfly` | long butterfly: exact center, fair debit, P(profit) | nearest 5 strike; fair debit ~10 pts at 14:00 |
| E19 | `experiments/E19_cheap_structures` | cheap butterflies/condors: the win-rate vs multiple frontier | `P(win) x multiple = F / D`; wide condor for 90% win |

Each folder contains `run.py`, `report.md`, `results*.csv` (and some raw session files).
Figures are in `output/figures/`.

---

## Figures

**The information clock** — error of “close = current price” through the session.

![E01 information clock](output/figures/E01_information_clock_error_clock.png)

**Cone calibration** — nominal vs realised coverage, and the PIT histogram at 13:00.

![E14 calibration](output/figures/E14_system_calibration.png)

**Opening-range persistence** — where the close lands given the 13:00 IB state.

![E12 IB persistence](output/figures/E12_opening_range_ib_persistence.png)

**2026-11-17** — the 13:00 cone contained the close; the 15:00 cone missed by 0.16 points.

![E14 example](output/figures/E14_system_example_1117.png)

**Long-butterfly fair debit** — ±20-wing butterfly at the nearest 5 strike; the band is the
bootstrap CI.

![E18 fair debit](output/figures/E18_butterfly_fair_debit.png)

**The win-rate / multiple frontier (E19)** — every structure sits on the same hyperbola; the
discount to fair value moves the whole curve up.

![E19 frontier](output/figures/E19_cheap_structures_frontier.png)

---

## Methodology and caveats

* **No look-ahead.**  A 5m bar stamped 13:00 covers 13:00–13:05; the code only uses bars whose
  *end* ≤ the cutoff.  Daily ATR/VIX are shifted one session.  The target is the official
  daily close, not the last 5m bar.
* **Chronological split.**  Most model experiments fit on May–Aug and test on Sep–Nov; the
  final system is walk-forward (each session predicted from prior sessions only).  The
  full-sample 13:00 MAE is 17.4 points (E01); the walk-forward E14 MAE is 13.7 because the
  held-out period was calmer at 13:00.  Both are correct for their samples; do not mix them.
* **Multiple testing.**  Hundreds of variants were tested.  E15 applies Benjamini-Hochberg:
  only 5 of 17 headline claims survive at 5%.  Treat the rest as exploratory.
* **Sample.**  Seven months of one regime (a 2026 decline from ~7800 to ~7340).  The
  late-day fade and the negative drift are likely regime-dependent.  Re-run after a bull
  period before trusting them.
* **Index data.**  SPX is an index, not a tradeable quote; no volume, no fills, no costs.
  GEX quotes are delayed ~15 minutes and cover only ~57 sessions.
* **The 16:00 print.**  5m files before 2026-08-13 end at the 15:55 bar; the official close is
  taken from `features/daily.csv` so the target is consistent.

## Reproduce

```bash
cd /home/rganin/spx_analyze
python3 run_all.py            # runs E01…E19, writes every report
python3 build_master.py       # builds output/master_results.csv and REPORT.md
```

Requires `pandas`, `numpy`, `scipy`, `scikit-learn`, `matplotlib`.

---

## Bottom line

Your observation is **half right, and the right half is the useful one**.  The close is not
written on the chart at 12:00–13:00 CT, and no level, pattern, gamma strike or ML model will
tell you the exact print.  But the *probability distribution* of the close is highly
predictable: by 13:00 ET you know the 80% neighborhood to about ±26 points, by 15:00 to about
±15, and the opening-range state tells you which side of a known level the close will likely
finish.  The last 10 minutes can rescue or ruin a call, but they are variance, not signal.

For the **long butterfly**, the practical version is: at **14:00 ET**, center on the nearest
5-point strike to the current 5m close.  A ±20-wing butterfly is worth about **10.1 points**
($1,010 per contract); buy only below that, with a margin.  If you require an **80% historical
win rate**, the debit must be below **1.4 points at 14:00** or **5.6 points at 15:00** for
±20 wings; at 13:00 the any-payoff rate is only 69%, so an 80% win rate is not available
there.  The 80%+ number is the probability of being inside the tent, not a guarantee of the
center.
"""
(ROOT / "REPORT.md").write_text(report)
print(f"wrote {OUT/'master_results.csv'} ({len(master)} rows) and REPORT.md")
print(tbl.to_string(index=False))

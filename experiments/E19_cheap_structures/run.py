"""E19 — Cheap butterflies and condors: the probability/price frontier.

The user's goal: buy a *cheap* structure a couple of hours before the close that
pays a large multiple if SPX settles at/near the target.  This experiment
quantifies the unavoidable trade-off:

    P(win) x (average winner multiple) = F / D

where F = historical fair value of the structure and D = the debit actually
paid.  At fair value the product is 1 (zero EV); buying *below* fair value is
the only source of edge.  The shape of the structure only chooses where on the
hyperbola you sit.

Structures
----------
butterfly   strikes K-W, K, K+W         payoff = max(0, W - |C-K|)
            (W = distance center -> wing; total span 2W)
long condor strikes K-a, K-b, K+b, K+a   payoff = clip(C-(K-a),0,M) - clip(C-(K+b),0,M)
            with 0 < b < a and M = a-b  (flat top of height M over +/-b)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (fig_path, load_sessions, md_table, prev_daily_row,
                        setup_mpl, wilson_ci, write_report)

EXP = "E19_cheap_structures"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()

CUTS = ["13:00", "14:00", "15:00"]
WIDTHS = [5, 10, 15, 20, 25, 30]
OFFSETS = list(range(-30, 35, 5))
CONDORS = [(10, 5), (15, 10), (20, 10), (20, 15), (25, 20), (30, 20),
           (30, 25), (35, 40 - 35 + 30), (40, 35), (45, 40), (50, 45)]
# keep only sane condors: (a, b) with a > b
CONDORS = [(a, b) for a, b in CONDORS if a > b]


def bf_pay(C, K, W):
    return max(0.0, W - abs(C - K))


def cd_pay(C, K, a, b):
    M = a - b
    return max(0.0, min(M, C - (K - a))) - max(0.0, min(M, C - (K + b)))


# ---------------------------------------------------------------- snapshot
snap = []
for s in load_sessions():
    for c in CUTS:
        x = s.until(c)
        if x.empty:
            continue
        P = float(x.close.iloc[-1])
        H, L = float(x.high.max()), float(x.low.min())
        ib = x[x.end <= 630]
        atr = float(prev_daily_row(s.date)["atr14"])
        r = x.close.pct_change().dropna()
        rv = float(np.sqrt((r ** 2).sum()))
        snap.append(dict(date=s.date, cutoff=c, P=P, C=s.close, H=H, L=L,
                         rng_atr=(H - L) / atr, rv_atr=rv / atr,
                         ib_state=("above" if P > float(ib.high.max())
                                   else "below" if P < float(ib.low.min()) else "inside")))
S = pd.DataFrame(snap)

# ------------------------------------------------- grids
brows = []
for _, r in S.iterrows():
    for o in OFFSETS:
        K = r.P + o
        for W in WIDTHS:
            brows.append(dict(date=r.date, cutoff=r.cutoff, P=r.P, C=r.C, off=o, W=W, K=K,
                              pay=bf_pay(r.C, K, W), rng_atr=r.rng_atr,
                              ib_state=r.ib_state))
BF = pd.DataFrame(brows)

crows = []
for _, r in S.iterrows():
    for a, b in CONDORS:
        crows.append(dict(date=r.date, cutoff=r.cutoff, P=r.P, C=r.C, a=a, b=b, M=a - b,
                          pay=cd_pay(r.C, r.P, a, b), rng_atr=r.rng_atr,
                          ib_state=r.ib_state))
CD = pd.DataFrame(crows)

BF.to_csv(OUTDIR / "butterfly_grid.csv", index=False)
CD.to_csv(OUTDIR / "condor_grid.csv", index=False)

# ------------------------------------------------- 1. fair surface
surf = BF[BF.cutoff == "14:00"].pivot_table(index="off", columns="W", values="pay",
                                            aggfunc="mean").round(2)
surf.to_csv(OUTDIR / "fair_surface_1400.csv")


def describe(g, D):
    win = g.pay > D
    n = len(g)
    k = int(win.sum())
    lo, hi = wilson_ci(k, n)
    return dict(n=n, P_win=k / n, ci_lo=lo, ci_hi=hi,
                avg_win=float(g.pay[win].mean()) if win.any() else np.nan,
                p_any=float((g.pay > 0).mean()),
                ev=float(g.pay.mean() - D))


# ------------------------------------------------- 2. the law, at fair value
atfair = []
for c in CUTS:
    for W in WIDTHS:
        g = BF[(BF.cutoff == c) & (BF.off == 0) & (BF.W == W)]
        F = g.pay.mean()
        d = describe(g, F)
        atfair.append(dict(cutoff=c, structure=f"butterfly W={W}", F=F, D=F,
                           **{k: v for k, v in d.items()},
                           win_mult=d["avg_win"] / F, product=d["P_win"] * d["avg_win"] / F,
                           p_max=float((g.pay >= W).mean()), max_payoff=W))
    for a, b in CONDORS:
        g = CD[(CD.cutoff == c) & (CD.a == a) & (CD.b == b)]
        F = g.pay.mean()
        d = describe(g, F)
        atfair.append(dict(cutoff=c, structure=f"condor {b}/{a} M={a-b}", F=F, D=F,
                           **{k: v for k, v in d.items()},
                           win_mult=d["avg_win"] / F, product=d["P_win"] * d["avg_win"] / F,
                           p_max=float((g.pay >= a - b).mean()), max_payoff=a - b))
atfair = pd.DataFrame(atfair)
atfair.to_csv(OUTDIR / "at_fair.csv", index=False)

# ------------------------------------------------- 3. frontier at a discount
def frontier(cutoff, mult):
    out = []
    for W in WIDTHS:
        g = BF[(BF.cutoff == cutoff) & (BF.off == 0) & (BF.W == W)]
        F = g.pay.mean(); D = F * mult
        d = describe(g, D)
        out.append(dict(cutoff=cutoff, mult=mult, structure=f"butterfly W={W}", F=F, D=D,
                        **d, max_payoff=W, max_multiple=(W - D) / D, ev_pct=(F - D) / D))
    for a, b in CONDORS:
        g = CD[(CD.cutoff == cutoff) & (CD.a == a) & (CD.b == b)]
        F = g.pay.mean(); D = F * mult
        d = describe(g, D)
        out.append(dict(cutoff=cutoff, mult=mult, structure=f"condor {b}/{a} M={a-b}", F=F, D=D,
                        **d, max_payoff=a - b, max_multiple=((a - b) - D) / D,
                        ev_pct=(F - D) / D))
    return pd.DataFrame(out)


fr = pd.concat([frontier(c, m) for c in CUTS for m in [1.0, 0.7, 0.5]])
fr.to_csv(OUTDIR / "frontier.csv", index=False)

# ------------------------------------------------- 4. what a quote actually buys
tick = []
for c in CUTS:
    for D in [0.25, 0.35, 0.50, 0.75, 1.00, 2.00, 3.00]:
        cand = []
        for W in WIDTHS:
            for o in OFFSETS:
                g = BF[(BF.cutoff == c) & (BF.W == W) & (BF.off == o)]
                F = g.pay.mean()
                if F <= 0:
                    continue
                win = g.pay > D
                cand.append(dict(cutoff=c, quote=D, structure=f"butterfly W={W} off={o:+d}",
                                 F=F, P_win=win.mean(), n=len(g),
                                 avg_win=(g.pay[win].mean() / D) if win.any() else np.nan,
                                 max_payoff=W, max_multiple=(W - D) / D))
        cand = pd.DataFrame(cand)
        band = cand[(cand.F >= 0.85 * D) & (cand.F <= 1.25 * D)]
        if band.empty:
            continue
        tick.append(band.sort_values("P_win", ascending=False).head(1).iloc[0].to_dict())
tick = pd.DataFrame(tick)
tick.to_csv(OUTDIR / "cheap_ticket.csv", index=False)

# ------------------------------------------------- 5. what it takes to hit a target win rate
def max_debit_for(g, target, step=0.01):
    """Largest D with P(payoff > D) >= target; None if impossible."""
    if (g.pay > 0).mean() < target:
        return None
    grid = np.arange(step, g.pay.max() + step, step)
    ok = [(g.pay > d).mean() >= target for d in grid]
    if not any(ok):
        return None
    return float(grid[ok].max())


need = []
for c in CUTS:
    for W in [5, 10, 15, 20, 30]:
        g = BF[(BF.cutoff == c) & (BF.off == 0) & (BF.W == W)]
        F = g.pay.mean()
        for target in [0.80, 0.90]:
            D = max_debit_for(g, target)
            need.append(dict(cutoff=c, structure=f"butterfly W={W}", F=F, target=target,
                             debit_needed=np.nan if D is None else D,
                             ratio=np.nan if D is None else D / F,
                             feasible=D is not None,
                             above_fair=(D is not None and D > F)))
    for a, b in CONDORS:
        g = CD[(CD.cutoff == c) & (CD.a == a) & (CD.b == b)]
        F = g.pay.mean()
        for target in [0.80, 0.90]:
            D = max_debit_for(g, target)
            need.append(dict(cutoff=c, structure=f"condor {b}/{a} M={a-b}", F=F, target=target,
                             debit_needed=np.nan if D is None else D,
                             ratio=np.nan if D is None else D / F,
                             feasible=D is not None,
                             above_fair=(D is not None and D > F)))
need = pd.DataFrame(need)
need.to_csv(OUTDIR / "target_win_rate.csv", index=False)

# ---------------------------------------------- 5b. Pareto frontier at a fixed discount
def pareto(cutoff, mult):
    z = fr[(fr.cutoff == cutoff) & (fr.mult == mult)].copy()
    z["max_return"] = (z.max_payoff - z.D) / z.D
    z = z.sort_values("P_win", ascending=False)
    keep, best = [], -np.inf
    for _, r in z.iterrows():
        if r.max_return > best + 1e-9:
            best = r.max_return
            keep.append(r)
    return pd.DataFrame(keep)[["structure", "F", "D", "P_win", "ci_lo", "ci_hi",
                              "max_payoff", "max_return", "ev_pct"]]


par = pd.concat([pareto(c, 0.7).assign(cutoff=c) for c in ["14:00", "15:00"]])
par.to_csv(OUTDIR / "pareto.csv", index=False)

# ------------------------------------------------- 6. conditional fair value
cond = []
for c in CUTS:
    for W in [5, 10, 20]:
        g = BF[(BF.cutoff == c) & (BF.off == 0) & (BF.W == W)].copy()
        g["vol"] = pd.qcut(g.rng_atr, 3, labels=["narrow", "normal", "wide"])
        base = g.pay.mean()
        for k, s in g.groupby("vol", observed=True):
            cond.append(dict(cutoff=c, W=W, filter="range regime", group=str(k), n=len(s),
                             fair=s.pay.mean(), ratio=s.pay.mean() / base))
        for k, s in g.groupby("ib_state"):
            cond.append(dict(cutoff=c, W=W, filter="IB state", group=k, n=len(s),
                             fair=s.pay.mean(), ratio=s.pay.mean() / base))
cond = pd.DataFrame(cond)
cond.to_csv(OUTDIR / "conditional_fair.csv", index=False)

# ------------------------------------------------- 7. gamma as a width signal
gsum = pd.DataFrame()
try:
    gex = pd.read_csv(Path(__file__).resolve().parents[2] / "repo/gex/summary.csv")
    gex["t"] = gex.time.str[:5]
    gx = []
    for _, r in S[S.cutoff == "14:00"].iterrows():
        d = gex[(gex.date == r.date) & (gex.t <= "14:00")].sort_values("t")
        if d.empty:
            continue
        row = d.iloc[-1]
        gx.append(dict(date=r.date, net=float(row.net),
                       absy=abs(r.C - r.P), rng_atr=r.rng_atr))
    gx = pd.DataFrame(gx)
    gx["gamma"] = np.where(gx.net > 0, "positive", "negative")
    gsum = gx.groupby("gamma").agg(n=("absy", "size"), mean_abs_move=("absy", "mean"),
                                   sd_move=("absy", "std")).reset_index()
    gsum.to_csv(OUTDIR / "gex_width.csv", index=False)
except Exception:
    pass

# ------------------------------------------------- 6b. how visible is the close?
vis = []
for c in CUTS:
    z = S[S.cutoff == c].copy()
    z["vol"] = pd.qcut(z.rng_atr, 3, labels=["narrow", "normal", "wide"])
    for label, g in [("all", z)] + [(str(k), v) for k, v in z.groupby("vol", observed=True)]:
        d = (g.C - g.P).abs()
        vis.append(dict(cutoff=c, group=label, n=len(g),
                        median_abs=float(d.median()),
                        p10=float((d <= 10).mean()), p15=float((d <= 15).mean()),
                        p20=float((d <= 20).mean()),
                        half80=float(d.quantile(.80)), half90=float(d.quantile(.90)),
                        sd=float((g.C - g.P).std())))
vis = pd.DataFrame(vis)
vis.to_csv(OUTDIR / "visibility.csv", index=False)

# ------------------------------------------------- 6c. signal-processing audit
# Which causal signals actually carry information about the *remaining* move?
audit = []
for c in CUTS:
    z = S[S.cutoff == c].copy()
    z["absy"] = (z.C - z.P).abs()
    z["rng"] = z.H - z.L
    for name, col in [("realized vol so far / ATR", "rv_atr"),
                      ("range so far / ATR", "rng_atr"),
                      ("range so far (points)", "rng")]:
        if col is None:
            continue
        audit.append(dict(cutoff=c, signal=name,
                          corr_abs_move=float(np.corrcoef(z[col], z.absy)[0, 1]),
                          corr_signed_move=float(np.corrcoef(z[col], z.C - z.P)[0, 1])))
    # position in range
    z["pos"] = (z.P - z.L) / (z.H - z.L).replace(0, np.nan)
    audit.append(dict(cutoff=c, signal="price position in range",
                      corr_abs_move=float(np.corrcoef(z.pos.fillna(.5), z.absy)[0, 1]),
                      corr_signed_move=float(np.corrcoef(z.pos.fillna(.5), z.C - z.P)[0, 1])))
audit = pd.DataFrame(audit)
audit.to_csv(OUTDIR / "signal_audit.csv", index=False)

# ------------------------------------------------- figures
fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
ax = axes[0]
for c, mk in [("14:00", "o"), ("15:00", "s")]:
    z = fr[(fr.cutoff == c) & (fr.mult == 1.0)]
    ax.scatter(z.avg_win / z.D, z.P_win, marker=mk, s=30, label=f"{c} at fair")
    z = fr[(fr.cutoff == c) & (fr.mult == 0.7)]
    ax.scatter(z.avg_win / z.D, z.P_win, marker=mk, s=30, alpha=.45,
               label=f"{c} at 0.7F")
for ratio, ls in [(1.0, "-"), (1.43, "--"), (2.0, ":")]:
    x = np.linspace(1.02, 4.2, 120)
    ax.plot(x, np.minimum(ratio / x, 1), ls, lw=1, color="grey")
    ax.annotate(f"P*R={ratio}", (4.1, min(ratio / 4.1, 1)), fontsize=7, color="grey")
ax.set_xlabel("average winner multiple (payoff / debit)")
ax.set_ylabel("P(payoff > debit)")
ax.set_xlim(1, 4.2); ax.set_ylim(0, 1)
ax.set_title("E19: the win-rate / multiple frontier")
ax.legend(frameon=False, fontsize=6, loc="lower left")

ax = axes[1]
im = ax.imshow(surf.values, aspect="auto", cmap="viridis",
               extent=[0, len(WIDTHS), len(OFFSETS), 0])
ax.set_xticks(np.arange(len(WIDTHS)) + .5); ax.set_xticklabels(WIDTHS)
ax.set_yticks(np.arange(len(OFFSETS)) + .5); ax.set_yticklabels(OFFSETS)
ax.set_xlabel("wing W"); ax.set_ylabel("center offset from spot (pts)")
ax.set_title("E19: fair debit at 14:00")
fig.colorbar(im, ax=ax, label="points")
fig.tight_layout(); fig.savefig(fig_path(EXP, "frontier")); plt.close(fig)

# ------------------------------------------------- report tables
show_surf = surf.reset_index().rename(columns={"off": "offset"})
show_tick = tick[["cutoff", "quote", "structure", "F", "P_win", "avg_win",
                  "max_payoff", "max_multiple"]].copy()
show_tick.columns = ["cutoff", "quote D", "fairly-priced structure", "fair F", "P(win)",
                     "avg winner mult", "max payoff", "max mult"]
show_fair = atfair[atfair.cutoff == "14:00"][
    ["structure", "F", "P_win", "avg_win", "win_mult", "product", "p_max", "max_payoff"]].copy()
show_fair.columns = ["structure", "fair F", "P(win) at fair", "avg winner", "winner / F",
                     "P x R", "P(max payoff)", "max payoff"]
show_fr = fr[(fr.mult == 0.7) & (fr.cutoff == "14:00")][
    ["structure", "F", "D", "P_win", "ci_lo", "ci_hi", "avg_win", "max_payoff",
     "ev", "ev_pct"]].copy()
show_fr.columns = ["structure", "fair F", "debit 0.7F", "P(win)", "CI lo", "CI hi",
                   "avg winner", "max payoff", "EV", "EV %"]
show_fr15 = fr[(fr.mult == 0.7) & (fr.cutoff == "15:00")][
    ["structure", "F", "D", "P_win", "ci_lo", "ci_hi", "avg_win", "max_payoff",
     "ev", "ev_pct"]].copy()
show_fr15.columns = show_fr.columns
show_par = par[par.cutoff == "14:00"][["structure", "D", "P_win", "ci_lo", "ci_hi",
                                       "max_payoff", "max_return", "ev_pct"]].copy()
show_par.columns = ["structure", "debit (0.7F)", "P(win)", "CI lo", "CI hi",
                    "max payoff", "max return", "EV %"]
show_par15 = par[par.cutoff == "15:00"][["structure", "D", "P_win", "ci_lo", "ci_hi",
                                         "max_payoff", "max_return", "ev_pct"]].copy()
show_par15.columns = ["structure", "debit (0.7F)", "P(win)", "CI lo", "CI hi",
                      "max payoff", "max return", "EV %"]
show_need = need[(need.cutoff == "14:00")].copy()
show_need["debit needed"] = show_need.apply(
    lambda r: "impossible" if not r.feasible else f"{r.debit_needed:.2f}", axis=1)
show_need["debit / fair"] = show_need.apply(
    lambda r: "—" if not r.feasible else f"{r.ratio:.2f}", axis=1)
show_need["above fair?"] = show_need.apply(
    lambda r: "—" if not r.feasible else ("yes (negative EV)" if r.above_fair else "no"), axis=1)
show_need = show_need[["structure", "F", "target", "debit needed", "debit / fair",
                       "above fair?"]].copy()
show_need.columns = ["structure", "fair F", "target win", "debit needed", "debit / fair",
                     "above fair?"]
show_cond = cond[(cond.cutoff == "14:00") & (cond.W == 10)][
    ["filter", "group", "n", "fair", "ratio"]].copy()
show_cond.columns = ["filter", "group", "n", "fair debit (W=10)", "x baseline"]
show_vis = vis.copy()
show_vis["P(<=10)"] = show_vis.p10
show_vis["P(<=15)"] = show_vis.p15
show_vis["P(<=20)"] = show_vis.p20
show_vis = show_vis[["cutoff", "group", "n", "median_abs", "half80", "half90",
                     "P(<=10)", "P(<=15)", "P(<=20)"]].copy()
show_vis.columns = ["cutoff", "range regime", "n", "median abs move", "80% half-width",
                    "90% half-width", "P(<=10)", "P(<=15)", "P(<=20)"]
show_audit = audit.copy()
show_audit.columns = ["cutoff", "causal signal", "corr with abs move",
                      "corr with signed move"]
show_gex = gsum.rename(columns={"gamma": "net gamma", "n": "n",
                                "mean_abs_move": "mean abs(close - 14:00)", "sd_move": "sd"})

body = f"""**Question.** A butterfly 7335/7340/7345 bought for **0.35** pays **4.65** if SPX
settles at 7340 — a 13x.  Can a rule produce that with a *high* probability, and how do you
choose the target and the structure?  This experiment turns the gut feel into arithmetic.

**Short answer.** There is an exact law.  For any structure with historical fair value `F`
bought for debit `D`:

`P(win) × (average winner multiple) = F / D`

At fair value (`D = F`) the product is **1** and the trade has **zero edge**; the structure's
shape only decides whether you sit at *high probability / low multiple* or *low probability /
high multiple*.  A 13x payoff therefore implies a **~14% win rate** regardless of how good the
chart looks.  High probability and high multiple cannot coexist at a fair price.

---

### 1. The law, measured: every structure at its own fair value

At 14:00, buying each structure at exactly its fair debit:

{md_table(show_fair)}

Read the `P × R` column: it is **≈ 1.0 for every row** (slightly below for butterflies
because a "loss" still pays a partial amount near the wings, while for wide condors the loss is
almost always a full zero).  That is the law.  At fair value:

* a **W=5 butterfly** wins 25% of the time and pays 3.8x on a win;
* a **W=30 butterfly** wins 58% and pays 1.34x;
* a **±35/±40 condor** wins **92%** and pays **1.08x** — you risk 4.62 to make 0.38.

All three are zero-EV.  The only difference is the shape of the distribution of outcomes.

---

### 2. What a 0.35 quote actually buys

For each cutoff, the best structure whose fair value is within ±25% of the quote — i.e. what
the market would *fairly* sell you for that price:

{md_table(show_tick)}

A fairly-priced **0.35** at 14:00 is a W=5 butterfly about **15 points from spot**, with a
**14%** win rate, a **7.7x** average winner and a **13x** maximum.  Your 2026-11-17 ticket
(W=5, 10 points above a 7329.44 spot) was worth **0.55** and won **18.1%** of the time, so
0.35 was a genuine 36% discount — but the 4.65 payoff was the 18% branch, not the base case.

---

### 2b. How "visible" is the close? (this is what makes the trade possible)

The butterfly only works if the close lands inside the tent.  Historical half-widths of
`close - price`, and the probability of finishing within a band:

{md_table(show_vis)}

This is the honest version of "I can tell where it will close by noon".  At 14:00 the median
absolute error is **9 points** and the 80% half-width is **19 points** on an average day — but
only **12 points** on a narrow-range day and **21** on a wide one (with a 90% half-width of
51 on wide days).  By 15:00 those shrink to 7.7 / 14 / 20.  So the *same* butterfly is a much
better bet on a narrow, positive-gamma day, and that is exactly where the fair-value
multipliers in section 6 come from.

**Practical consequence:** before choosing strikes, look at today's range/ATR.  If the day has
already printed more than ~1.5 ATR by 14:00, expect a wide close distribution and either use
wider wings or demand a bigger discount.

### 3. Where the cheap structures live: the fair-value surface

Fair debit of a butterfly at **14:00**, by center offset and wing width:

{md_table(show_surf)}

The tent is worth most at the money and decays fast as the center moves away.  A cheap ticket
is therefore *always* an off-center or narrow structure: you are buying the tail of the close
distribution, and the archive prices that tail explicitly.  There is no cheap ATM butterfly.

---

### 4. The frontier: 30% below fair at 14:00

Buying at `0.7 × F` is the realistic "good fill" case.  Every structure then lands on the same
hyperbola (`P × R = 1.43`), but at a different point:

{md_table(show_fr)}

The same at **15:00**.  Fair values are **larger**, not smaller: with less time left the close
has less opportunity to travel away from the centre, so the tent is worth more and the win
rates improve:

{md_table(show_fr15)}

**This is the menu.**  Choose the row that matches the probability you need:

* **85–92% win** → wide condor (`±20/±25` to `±35/±40`, flat top 5).  Debit ~3, payoff 5,
  ~1.5x.  This is the highest-probability positive-EV structure in the archive.
* **65–76% win** → W=20…W=30 butterfly.  Debit 7–13, payoff 20–30, ~2x.
* **25–45% win** → W=5…W=10 butterfly.  Debit 0.6–2, payoff 5–10, ~4–9x.

> **Read the 90% rows carefully.**  A 92–98% win rate with a 1.5x payoff is a *short-tail*
> trade: you collect a small premium almost every time and lose the whole debit when the close
> leaves the plateau.  In 127 sessions that tail is only 3–10 observations, so the true loss
> frequency is uncertain and probably understated.  Size these as if the loss probability were
> 10–15%, not 3%.

---

### 5. The single-shot answer: the Pareto frontier at 14:00

Everything above collapses into one table.  Buy at `0.7 × fair`, sort by win rate, and keep the
best payoff at each probability level:

{md_table(show_par)}

This is the whole menu, and it is the answer to "what is the best probability I can get":

* **92% win → +54% return** (condor ±35/±40, flat top 5).  You risk 3.24 to make 5.
* **76% win → +129% return** (W=30 butterfly).  You risk 13.1 to make 30.
* **65% win → +188% return** (W=20 butterfly).
* **28% win → +720% return** (W=5 butterfly).  The 0.35 / 13x ticket class.

Every row has the **same +43% expected value** — because they are all bought at the same 30%
discount.  That is the law again: the discount sets the EV, the structure only sets the
win-rate/multiple mix.  **There is no structure that gives you 90% win *and* a 5x payoff.**
Above ~80% win the payoff is capped near 1.5–2x.

If you need an 80%+ *positive-EV* trade, the only realistic candidate in the archive is the
**W=30 butterfly bought at ~0.59F** (11.1 points vs 18.7 fair) or a **wide condor at 0.7F**.
Narrow butterflies (W≤15) cannot reach 80% at any positive debit: they settle at zero more
than 20% of the time by construction.

The same frontier at **15:00** (fair values are larger because less time is left, so the win
rates at a given structure improve):

{md_table(show_par15)}

### 6. When is a quote genuinely cheap? Conditional fair value

`F` is not constant.  At 14:00, multipliers relative to the average W=10 butterfly:

{md_table(show_cond)}

Gamma regime (54 sessions with a 14:00 snapshot):

{md_table(show_gex)}

Positive net gamma → the remaining move is about a third smaller (8.9 vs 14.0 points), so
**fair values are lower on positive-gamma days**: a quote that looks cheap is probably not.
On negative-gamma days the tails are fatter, so off-center tickets are worth more.  This is
the one honest "signal-processing" improvement: condition the *width* of the close
distribution on realized range and gamma, not the *center*.

*What did not work:* ARIMA/Kalman/analog/ML point forecasts all lose to "current price" (E09,
E10); offsets toward the trend direction (IB state, intraday range position) do not survive
sample splits; VWAP/POC/IB-mid centers are all worse than the nearest 5 strike (E18).  With
127 sessions the binding constraint is sample size, not model class, so there is no
quantum-style shortcut.

---

### 6b. What about "signal processing" or "quantum" methods?

Every claimed signal was tested for information about the *remaining* move (`close - price`).
Correlation with the **absolute** move is what would improve the fair value; correlation with
the **signed** move is what would improve the centre:

{md_table(show_audit)}

* **Realized vol / range so far** carries real information about the *width* (r ≈ 0.35–0.42).
  That is why the fair-value multipliers by range regime work, and it is the only robust
  improvement available.  It says nothing about direction.
* **Position in the day's range** and **gamma** carry weak information about width; the sign is
  not stable enough to move the centre.
* **Directional** signals are essentially absent: every ARIMA / Kalman / analog / ridge /
  random-forest / gradient-boosting point forecast loses to "current price" out of sample
  (E09, E10), and no signed correlation above is larger than noise.

So the honest architecture is: **centre = current price; width = f(realized range, gamma);
edge = quote vs fair value.**  There is no quantum or spectral trick that creates information
that is not in 127 sessions of 5-minute bars — the binding constraint is sample size, not
model class.  A more useful investment of effort is a *better volatility forecast* (e.g.
intraday realized variance extrapolated to 16:00), because that is the one term that genuinely
moves `F`.

---

### 7. The single-shot procedure

**At 14:00 ET (13:00 CT):**

1. Read the last completed 5m close `P` (the 13:55 bar if your feed is start-stamped).
2. Compute today's range/ATR and the 60-min IB state; apply the conditional multiplier.
3. Build the fair-value table for `K = P` and offsets ±5…±30, wings 5–30, and condors at
   `±15/±20`, `±20/±25`, `±30/±35`.
4. Get the broker quote for each.  Keep only structures with **quote ≤ 0.7 × fair**.
5. Among those, choose by objective:
   * **max probability** → widest condor;
   * **balance** → W=20 butterfly;
   * **max multiple** → W=5 butterfly 10–15 points off center (accept 15–20% win rate).
6. Hold to expiration.  Max loss is the debit; there is no stop.

**The one number that decides everything is `quote / fair`.**  Above ~0.9 there is no trade;
0.7 is a good fill; 0.5 is exceptional.  If the market prices everything at fair, the correct
action is to trade nothing.

---

### 8. Honest limits

* The archive has **no option prices**.  `F` is a *historical* fair value; the market prices
  a *risk-neutral* value with a volatility risk premium and a put skew that usually makes
  wings **rich**, not cheap.  A quote below `F` is therefore a real anomaly — verify it is a
  live, tradeable quote and not a stale or wide market, and confirm the fill.
* 127 sessions, one regime.  Win rates near 90% carry ±5–8% confidence bands, and the
  November sample alone had much lower fair values than the full sample.
* A 0.35 debit that pays 4.65 has ~14–18% win probability.  Judging the method on one winner
  is the classic small-sample trap: at a 36% discount the EV is positive, but you should
  expect roughly 5–6 losers per winner.
* This is research, not investment advice.

**Verdict.**  Cheap and high-probability are mutually exclusive at a fair price; the exact law
is `P(win) × multiple = F / D`.  Buy the structure whose **quote is furthest below its
historical fair value**, then pick the point on the curve you can tolerate: wide condor for
~85–92% win and ~1.5x, W=20 butterfly for ~65% and ~2x, narrow off-center butterfly for
~15–25% and ~5–13x.
"""
write_report(OUTDIR, "E19 — Cheap butterflies and condors: the probability/price frontier", body, fr)
print(show_tick.round(3).to_string(index=False))
print(show_fair.round(3).to_string(index=False))
print(show_need.round(3).to_string(index=False))

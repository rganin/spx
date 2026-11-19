"""E02 — Level magnets: VWAP, POC, midpoint, open, prior day, round numbers.

Does any pre-computable intraday level forecast the close better than the current price?
All levels are causal at the cutoff.  The ex-post full-day POC is included only as an
oracle benchmark, never as a rule.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (bh_qvalues, fig_path, load_sessions, md_table, paired_boot_diff,
                        poc, setup_mpl, wilson_ci, write_report)

EXP = "E02_level_magnets"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
CUTS = ["11:00", "12:00", "13:00", "14:00", "15:00"]

rows = []
for s in load_sessions():
    for c in CUTS:
        x = s.until(c)
        if x.empty:
            continue
        p = float(x.close.iloc[-1]); o = float(x.open.iloc[0])
        h, l = float(x.high.max()), float(x.low.min())
        tp = (x.high + x.low + x.close) / 3
        ib = x[x.minute <= 10 * 60 + 30]
        am = x[x.minute <= 12 * 60]
        last60 = x.iloc[-12:] if len(x) >= 12 else x
        last30 = x.iloc[-6:] if len(x) >= 6 else x
        ema20 = float(x.close.ewm(span=20, adjust=False).mean().iloc[-1])
        ema50 = float(x.close.ewm(span=50, adjust=False).mean().iloc[-1])
        prev = s.date
        d = pd.read_csv  # noqa: F841  (keep linters quiet)
        from src.spxlib import prev_daily_row
        pr = prev_daily_row(s.date)
        anchors = {
            "current price": p,
            "day open": o,
            "prior close": float(pr.get("close", np.nan)),
            "prior high": float(pr.get("high", np.nan)),
            "prior low": float(pr.get("low", np.nan)),
            "prior midpoint": (float(pr.get("high", np.nan)) + float(pr.get("low", np.nan))) / 2,
            "day midpoint": (h + l) / 2,
            "VWAP (open→T)": float(tp.mean()),
            "VWAP last 60m": float(((last60.high + last60.low + last60.close) / 3).mean()),
            "VWAP last 30m": float(((last30.high + last30.low + last30.close) / 3).mean()),
            "POC (open→T)": poc(x),
            "POC last 60m": poc(last60),
            "POC last 30m": poc(last30),
            "IB midpoint": float((ib.high.max() + ib.low.min()) / 2),
            "IB high": float(ib.high.max()),
            "IB low": float(ib.low.min()),
            "morning midpoint": float((am.high.max() + am.low.min()) / 2),
            "EMA20 5m": ema20,
            "EMA50 5m": ema50,
            "nearest 5": round(p / 5) * 5,
            "nearest 10": round(p / 10) * 10,
            "nearest 25": round(p / 25) * 25,
            "nearest 50": round(p / 50) * 50,
            "nearest 100": round(p / 100) * 100,
        }
        for name, a in anchors.items():
            rows.append(dict(date=s.date, cutoff=c, anchor=name, P=p, A=a, C=s.close,
                             ae=abs(s.close - a), e=s.close - a))
raw = pd.DataFrame(rows)

# ex-post oracle: full-day POC
oracle = []
for s in load_sessions():
    a = poc(s.bars)
    oracle.append(dict(date=s.date, cutoff="15:55 (oracle)", anchor="full-day POC (ex post)",
                       P=float(s.bars.close.iloc[-1]), A=a, C=s.close, ae=abs(s.close - a), e=s.close - a))
oracle = pd.DataFrame(oracle)

res = []
for (c, a), g in raw.groupby(["cutoff", "anchor"]):
    k10 = int((g.ae <= 10).sum()); lo, hi = wilson_ci(k10, len(g))
    res.append(dict(cutoff=c, anchor=a, n=len(g), mae=g.ae.mean(), medae=g.ae.median(),
                    w5=(g.ae <= 5).mean(), w10=k10 / len(g), w10_lo=lo, w10_hi=hi,
                    w20=(g.ae <= 20).mean(), bias=g.e.mean()))
res = pd.DataFrame(res)

# paired comparison against current price at same cutoff
cmp_rows = []
for (c, a), g in raw.groupby(["cutoff", "anchor"]):
    if a == "current price":
        continue
    base = raw[(raw.cutoff == c) & (raw.anchor == "current price")].set_index("date")
    gg = g.set_index("date").reindex(base.index)
    diff = gg.ae.to_numpy() - base.ae.to_numpy()
    lo, hi, p = paired_boot_diff(gg.ae.to_numpy(), base.ae.to_numpy())
    cmp_rows.append(dict(cutoff=c, anchor=a, delta_mae=diff.mean(), d_lo=lo, d_hi=hi, p=p,
                         closer=(diff < 0).mean(), n=len(diff)))
cmp = pd.DataFrame(cmp_rows)
cmp["q"] = bh_qvalues(cmp.p)
res = res.merge(cmp[["cutoff", "anchor", "delta_mae", "d_lo", "d_hi", "p", "q", "closer"]],
                on=["cutoff", "anchor"], how="left")

# oracle row
orow = dict(cutoff="15:55 (oracle)", anchor="full-day POC (ex post)", n=len(oracle),
            mae=oracle.ae.mean(), medae=oracle.ae.median(), w5=(oracle.ae <= 5).mean(),
            w10=(oracle.ae <= 10).mean(), w20=(oracle.ae <= 20).mean(), bias=oracle.e.mean())
res = pd.concat([res, pd.DataFrame([orow])], ignore_index=True)
res.to_csv(OUTDIR / "results.csv", index=False)

show = res[res.cutoff.isin(["13:00", "14:00"])].copy()
show["vs price (MAE)"] = show.delta_mae
show = show[["cutoff", "anchor", "mae", "medae", "w10", "w20", "vs price (MAE)", "closer", "q"]]
show.columns = ["cutoff", "anchor / forecast", "MAE", "median AE", "±10", "±20", "ΔMAE vs price", "P(closer than price)", "BH q"]
show = show.sort_values(["cutoff", "MAE"])

# figure: MAE at 13:00
z = res[(res.cutoff == "13:00") & (res.anchor != "full-day POC (ex post)")].sort_values("mae")
fig, ax = plt.subplots(figsize=(7.4, 5.4))
ax.barh(z.anchor, z.mae, color=["#2b8cbe" if a == "current price" else "#bdbdbd" for a in z.anchor])
ax.axvline(z[z.anchor == "current price"].mae.iloc[0], color="k", ls="--", lw=.9)
ax.invert_yaxis(); ax.set_xlabel("MAE vs official close (points)")
ax.set_title("E02: single-level forecasts at 13:00 ET (dashed = current price)")
fig.tight_layout(); fig.savefig(fig_path(EXP, "mae_1300")); plt.close(fig)

# figure: hit rate at 13:00
z = res[(res.cutoff == "13:00") & (res.anchor != "full-day POC (ex post)")].sort_values("w10", ascending=False)
fig, ax = plt.subplots(figsize=(7.4, 5.4))
ax.barh(z.anchor, z.w10, color=["#2b8cbe" if a == "current price" else "#bdbdbd" for a in z.anchor])
ax.invert_yaxis(); ax.set_xlabel("P(|close − level| ≤ 10 pts)")
ax.set_title("E02: ±10 hit rate of single-level forecasts at 13:00 ET")
fig.tight_layout(); fig.savefig(fig_path(EXP, "hit_1300")); plt.close(fig)

best = res[(res.cutoff == "13:00") & (~res.anchor.isin(["current price", "full-day POC (ex post)", "nearest 5", "nearest 10"]))].sort_values("mae").iloc[0]
naive = res[(res.cutoff == "13:00") & (res.anchor == "current price")].iloc[0]
orow = res[res.anchor == "full-day POC (ex post)"].iloc[0]

body = f"""**Question.** The user's method is to "line up certain areas" on the 5-minute chart.
Does any computable level — VWAP, market-profile POC, day midpoint, opening range, prior
day, a round strike — beat the current price as a forecast of the close?

**Method.** At each cutoff we compute 24 causal levels and score them against the official
close.  ΔMAE < 0 means the level beats the current price.  Paired bootstrap over sessions,
BH-adjusted q across all level×cutoff tests.

{md_table(show)}

**At 13:00 ET the best independent level is {best.anchor}**: MAE {best.mae:.1f} vs
{naive.mae:.1f} for the current price; ΔMAE {best.delta_mae:+.1f} points
(95% CI {best.d_lo:+.1f} to {best.d_hi:+.1f}, q={best.q:.2f}).  Every independent level is
worse; the only rows that match the current price are round-number proxies (nearest 5/10)
that are, by construction, within a few points of it.  The recent 60-minute VWAP and POC
come closest, which is consistent with the chart "feeling" meaningful, but the current price
still wins.

**The oracle is sobering.**  Even the *full-day* POC — computed with the afternoon data
that did not exist at 13:00 — has MAE {orow.mae:.1f}, only {naive.mae-orow.mae:.1f} points better than the
13:00 price.  There is no single level on the chart that encodes the close.

**What is true.**  The close remains inside the range that has already printed at 13:00
73.2% of the time (E01).  That is a *range* statement, not a point forecast, and it is the useful
part of the "levels" intuition.

**Verdict.** Rejected as a point-forecast mechanism.  VWAP/POC/midpoint are not magnets that
pull the close to them; they are lagging descriptions of where price has already been.
"""
write_report(OUTDIR, "E02 — Level magnets", body, res)
print(show.to_string(index=False))

"""E11 — 0DTE gamma / open-interest pinning.

Does the close gravitate to the highest-gamma strike, the call/put wall, max OI, or max pain?
This is the quantitative test of the "7340 butterfly" story.  Only snapshots at or before the
cutoff are used; quotes are delayed by ~15 minutes and coverage starts in August.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (bh_qvalues, boot_ci, daily_row, fig_path, md_table, paired_boot_diff,
                        setup_mpl, wilson_ci, write_report)

EXP = "E11_gamma_pinning"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
PROF = Path(__file__).resolve().parents[2] / "repo" / "gex" / "profile"
SUM = pd.read_csv(Path(__file__).resolve().parents[2] / "repo" / "gex" / "summary.csv",
                  parse_dates=["date"])


def maxpain(pr):
    K = pr.strike.to_numpy(); coi = pr.coi.to_numpy(); poi = pr.poi.to_numpy()
    vals = [((np.maximum(0, s - K) * coi).sum() + (np.maximum(0, K - s) * poi).sum()) for s in K]
    return float(K[int(np.argmin(vals))])


def load_profile(date, t):
    p = PROF / f"{date}_{t.replace(':', '')}.csv"
    if not p.exists():
        return None
    return pd.read_csv(p, comment="#")


rows = []
for d, gg in SUM.groupby("date"):
    ds = str(d.date())
    gg = gg.copy()
    mins = gg.time.str[:2].astype(int) * 60 + gg.time.str[3:5].astype(int)
    for cutoff in ["13:00", "14:00", "15:00"]:
        cm = int(cutoff[:2]) * 60 + int(cutoff[3:])
        past = gg[mins <= cm]
        if past.empty:
            continue
        i = (mins[past.index] - cm).abs().idxmin()
        if cm - mins.loc[i] > 90:
            continue
        r = gg.loc[i]
        pr = load_profile(ds, r.time)
        if pr is None:
            continue
        spot = float(r.spot)
        near = pr[(pr.strike - spot).abs() <= spot * .005]
        near1 = pr[(pr.strike - spot).abs() <= spot * .01]
        gc = np.nan
        posg = near1.total.clip(lower=0)
        if posg.sum() > 0:
            gc = float((near1.strike * posg).sum() / posg.sum())
        rows.append(dict(
            date=ds, cutoff=cutoff, snap=r.time, C=float(daily_row(ds)["close"]), spot=spot,
            peak=float(r.peak_strike), call=float(r.call_wall), put=float(r.put_wall),
            flip=float(r.gamma_flip),
            maxoi_all=float(pr.loc[pr.coi + pr.poi == (pr.coi + pr.poi).max(), "strike"].iloc[0]),
            maxoi_near=float(near.loc[near.coi + near.poi == (near.coi + near.poi).max(), "strike"].iloc[0]) if len(near) else np.nan,
            maxcoi=float(pr.loc[pr.coi == pr.coi.max(), "strike"].iloc[0]),
            maxpoi=float(pr.loc[pr.poi == pr.poi.max(), "strike"].iloc[0]),
            maxpain_all=maxpain(pr),
            maxpain_near=maxpain(near) if len(near) >= 3 else np.nan,
            gcenter=gc, dist_peak=(spot - float(r.peak_strike)) / spot,
        ))
df = pd.DataFrame(rows)
df.to_csv(OUTDIR / "snapshots.csv", index=False)

ANCHORS = ["spot", "peak", "call", "put", "maxoi_all", "maxoi_near", "maxcoi", "maxpoi",
           "maxpain_all", "maxpain_near", "gcenter"]

res = []
cmp = []
for cutoff in ["13:00", "14:00", "15:00"]:
    g = df[df.cutoff == cutoff].copy()
    for a in ANCHORS:
        e = (g.C - g[a]).abs()
        k5 = int((e <= 5).sum()); lo5, hi5 = wilson_ci(k5, len(e))
        k10 = int((e <= 10).sum()); lo10, hi10 = wilson_ci(k10, len(e))
        es = (g.C - g.spot).abs()
        res.append(dict(cutoff=cutoff, anchor=a, n=len(g), mae=e.mean(), medae=e.median(),
                        w5=k5 / len(e), w10=k10 / len(e), w10_lo=lo10, w10_hi=hi10,
                        closer=(e < es - 1e-9).mean()))
        if a != "spot":
            lo, hi, p = paired_boot_diff(e.to_numpy(), es.to_numpy())
            cmp.append(dict(cutoff=cutoff, anchor=a, delta_mae=e.mean() - es.mean(),
                            d_lo=lo, d_hi=hi, p=p))
res = pd.DataFrame(res)
cmp = pd.DataFrame(cmp)
cmp["q"] = bh_qvalues(cmp.p)
res = res.merge(cmp, on=["cutoff", "anchor"], how="left")
res.to_csv(OUTDIR / "results.csv", index=False)

# attraction slope: (close - spot) ~ (anchor - spot)
def slope_ci(x, y, n_boot=2000, seed=7):
    rng = np.random.default_rng(seed)
    bs = []
    for _ in range(n_boot):
        k = rng.integers(0, len(x), len(x))
        bs.append(np.polyfit(x[k], y[k], 1)[0])
    return float(np.quantile(bs, .025)), float(np.quantile(bs, .975))

att = []
for cutoff in ["13:00", "14:00", "15:00"]:
    g = df[df.cutoff == cutoff]
    for a in ["peak", "maxoi_near", "maxpain_near", "gcenter", "put", "call"]:
        x = (g[a] - g.spot).to_numpy(); y = (g.C - g.spot).to_numpy()
        ok = np.isfinite(x) & np.isfinite(y)
        if ok.sum() > 10:
            b = np.polyfit(x[ok], y[ok], 1)[0]
            lo, hi = slope_ci(x[ok], y[ok])
            att.append(dict(cutoff=cutoff, anchor=a, beta=b, ci_lo=lo, ci_hi=hi, n=int(ok.sum())))
att = pd.DataFrame(att)

# conditional: when spot is already close to the peak
cond = []
for cutoff in ["13:00", "14:00", "15:00"]:
    g = df[df.cutoff == cutoff].copy()
    g["dist_bin"] = pd.cut(g.dist_peak.abs(), [0, .0025, .005, 1], labels=["<0.25%", "0.25-0.5%", ">0.5%"])
    z = g.groupby("dist_bin", observed=True, dropna=False).apply(lambda s: pd.Series({
        "n": len(s), "peak MAE": (s.C - s.peak).abs().mean(),
        "spot MAE": (s.C - s.spot).abs().mean(),
        "peak within5": ((s.C - s.peak).abs() <= 5).mean()}), include_groups=False).reset_index()
    z["cutoff"] = cutoff
    cond.append(z)
cond = pd.concat(cond, ignore_index=True)

show = res[res.cutoff == "13:00"].copy()
show = show[["anchor", "n", "mae", "medae", "w5", "w10", "w10_lo", "w10_hi", "closer", "delta_mae", "q"]]
show.columns = ["anchor", "n", "MAE", "median AE", "±5", "±10", "±10 lo", "±10 hi", "closer than spot", "ΔMAE", "BH q"]

# figure
z = res[res.cutoff == "13:00"].set_index("anchor").loc[ANCHORS]
fig, ax = plt.subplots(figsize=(7.2, 3.9))
ax.bar(z.index, z.mae, color=["#2b8cbe" if a == "spot" else "#bdbdbd" for a in z.index])
ax.set_ylabel("MAE vs close (points)"); ax.set_title("E11: 0DTE anchors at 13:00 ET")
plt.xticks(rotation=35, ha="right")
fig.tight_layout(); fig.savefig(fig_path(EXP, "anchors_1300")); plt.close(fig)

this = df[(df.date == "2026-11-17")]
this = this[["date", "cutoff", "snap", "C", "spot", "peak", "call", "put", "maxpain_near", "gcenter"]]
this.columns = ["date", "cutoff", "snapshot", "close", "spot", "peak γ strike", "call wall", "put wall", "max pain (near)", "γ center"]

# 2026-11-17 gamma profile near the 7340 strike
prof = load_profile("2026-11-17", "15:00")
prof = prof.assign(absg=prof.total.abs()).sort_values("absg", ascending=False).head(8)
prof = prof[["strike", "cg", "pg", "total", "coi", "poi"]]
prof.columns = ["strike", "call γ", "put γ", "net γ", "call OI", "put OI"]

body = f"""**Question.** The user's "7340 butterfly" suggests the close is pinned by option
positioning.  Does the highest-gamma strike, the call/put wall, max OI, max pain, or the
gamma-weighted center beat spot as a forecast of the close?

**Data.** 0DTE GEX snapshots from CBOE delayed quotes, 2026-08-13 to 2026-11-17.  For each
cutoff, use the latest snapshot at or before it (≤90 minutes old).  Profile strikes are
5-point increments within ±2% of spot.  "Near" means within ±0.5% of spot.

**At 13:00 ET** (n={len(df[df.cutoff=='13:00'])})

{md_table(show)}

**Attraction slope** — regress `close − spot` on `anchor − spot` at the cutoff.  A slope of
1 means the close moves all the way to the anchor; 0 means no attraction.

{md_table(att)}

**Conditional on how close spot already is to the peak-gamma strike**

{md_table(cond)}

**2026-11-17 (the "7340" day)**

{md_table(this)}

Top gamma strikes in the 15:00 profile (the close was 7340.53):

{md_table(prof)}

### What this says

* **Spot is the best anchor.**  At 13:00 it has MAE
  {res[(res.cutoff=='13:00')&(res.anchor=='spot')].mae.iloc[0]:.1f}; the peak-gamma strike has
  {res[(res.cutoff=='13:00')&(res.anchor=='peak')].mae.iloc[0]:.1f}, and it is closer than spot on only
  {res[(res.cutoff=='13:00')&(res.anchor=='peak')].closer.iloc[0]*100:.0f}% of days.  Max pain and max OI are far
  worse — their strikes sit far from spot because open interest is concentrated in far
  wings, not at the money.
* The attraction slopes are small (peak {att[(att.cutoff=='13:00')&(att.anchor=='peak')].beta.iloc[0]:+.2f} at 13:00,
  95% CI {att[(att.cutoff=='13:00')&(att.anchor=='peak')].ci_lo.iloc[0]:+.2f} to {att[(att.cutoff=='13:00')&(att.anchor=='peak')].ci_hi.iloc[0]:+.2f}) and
  the confidence intervals include zero.  There is no reliable pull to the gamma strike.
* On 2026-11-17 the 15:00 snapshot had spot 7325, peak 7350, close 7340.5.  The close landed
  between them; the peak was 9.5 points away, spot 15.2.  That is one day, not a law.
* A 5-point pin rate of {res[(res.cutoff=='13:00')&(res.anchor=='peak')].w5.iloc[0]*100:.0f}% for the peak strike is not
  better than the base rate of being within 5 points of the current price
  ({res[(res.cutoff=='13:00')&(res.anchor=='spot')].w5.iloc[0]*100:.0f}%).

**Verdict.** Rejected as a point-forecast mechanism.  Gamma positioning may affect *intraday*
path and volatility, but this archive does not show a reliable close-pinning edge.  The
butterfly story is better explained by the current price being close to a round strike that
the user selected with judgment.
"""
write_report(OUTDIR, "E11 — 0DTE gamma / OI pinning", body, res)
print(show.to_string(index=False)); print(att.round(3).to_string(index=False)); print(cond.round(3).to_string(index=False)); print(this.to_string(index=False))

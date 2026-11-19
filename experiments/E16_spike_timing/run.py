"""E16 — When do the spikes happen, and how much of the day is already on the chart?

Descriptive experiment behind the user's phrase "fluctuations between a relatively big spike
or drop ... and 12:00–13:00 CST": the intraday volatility curve, how much of the day's range
is complete by each cutoff, and when the daily high/low are actually printed.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import fig_path, load_sessions, md_table, setup_mpl, write_report

EXP = "E16_spike_timing"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
sessions = load_sessions()

# --- average absolute 5m move by 30-minute bucket
buckets = {}
for s in sessions:
    b = s.bars.copy()
    b["ret"] = b.close.pct_change().abs() * 100
    b["bucket"] = (b.end // 30) * 30
    for k, v in b.groupby("bucket").ret.mean().items():
        buckets.setdefault(k, []).append(v)
vol = pd.DataFrame([dict(bucket=int(k), mean_abs_move=float(np.mean(v)), n=len(v))
                    for k, v in sorted(buckets.items())])
vol["time"] = vol.bucket.map(lambda m: f"{m//60:02d}:{m%60:02d}")
vol.to_csv(OUTDIR / "vol_curve.csv", index=False)

# --- range completion and extreme timing
rows = []
for s in sessions:
    b = s.bars
    full_h, full_l = float(b.high.max()), float(b.low.min())
    full_rng = full_h - full_l
    hi_time = float(b.loc[b.high.idxmax(), "end"])
    lo_time = float(b.loc[b.low.idxmin(), "end"])
    first_big = None
    ret = b.close.pct_change().abs()
    big = b[ret > ret.quantile(.95)]
    if len(big):
        first_big = float(big.end.iloc[0])
    for c in ["10:30", "12:00", "13:00", "14:00", "15:00"]:
        m = int(c[:2]) * 60 + int(c[3:])
        x = b[b.end <= m]
        h, l = float(x.high.max()), float(x.low.min())
        rows.append(dict(date=s.date, cutoff=c, C=s.close, P=float(x.close.iloc[-1]),
                         range_so_far=h - l, full_range=full_rng,
                         completion=(h - l) / full_rng if full_rng else np.nan,
                         high_set=h >= full_h - 1e-9, low_set=l <= full_l + 1e-9,
                         both_set=(h >= full_h - 1e-9) and (l <= full_l + 1e-9),
                         hi_time=hi_time, lo_time=lo_time, first_big=first_big,
                         abs_move_to_close=abs(s.close - float(x.close.iloc[-1]))))
df = pd.DataFrame(rows)
df.to_csv(OUTDIR / "range_completion.csv", index=False)

comp = df.groupby("cutoff").apply(lambda s: pd.Series({
    "n": len(s), "median completion": s.completion.median(),
    "P(high already set)": s.high_set.mean(), "P(low already set)": s.low_set.mean(),
    "P(both set)": s.both_set.mean(), "median |move to close|": s.abs_move_to_close.median(),
    "mean |move to close|": s.abs_move_to_close.mean()}), include_groups=False).reset_index()

# time-of-day of daily extremes
ext = []
for s in sessions:
    b = s.bars
    ext.append(dict(date=s.date, hi=float(b.loc[b.high.idxmax(), "end"]),
                    lo=float(b.loc[b.low.idxmin(), "end"])))
ext = pd.DataFrame(ext)
for col, lab in [("hi", "daily high"), ("lo", "daily low")]:
    ext[f"{col}_bin"] = pd.cut(ext[col], [570, 630, 720, 780, 840, 900, 960],
                               labels=["09:30–10:30", "10:30–12:00", "12:00–13:00",
                                       "13:00–14:00", "14:00–15:00", "15:00–16:00"])
extab = pd.DataFrame({
    "window": ["09:30–10:30", "10:30–12:00", "12:00–13:00", "13:00–14:00", "14:00–15:00", "15:00–16:00"],
    "daily high": ext.hi_bin.value_counts(normalize=True).reindex(
        ["09:30–10:30", "10:30–12:00", "12:00–13:00", "13:00–14:00", "14:00–15:00", "15:00–16:00"]).values,
    "daily low": ext.lo_bin.value_counts(normalize=True).reindex(
        ["09:30–10:30", "10:30–12:00", "12:00–13:00", "13:00–14:00", "14:00–15:00", "15:00–16:00"]).values,
})

# first big move timing
big_t = ext.copy()
big_t["first_big"] = df[df.cutoff == "10:30"].set_index("date").first_big.reindex(big_t.date).values
big_bin = pd.cut(big_t.first_big, [570, 630, 720, 780, 840, 900, 960],
                 labels=["09:30–10:30", "10:30–12:00", "12:00–13:00", "13:00–14:00", "14:00–15:00", "15:00–16:00"])
bigtab = big_bin.value_counts(normalize=True).reindex(
    ["09:30–10:30", "10:30–12:00", "12:00–13:00", "13:00–14:00", "14:00–15:00", "15:00–16:00"]).rename("share").reset_index()
bigtab.columns = ["window of first >95th-pct 5m move", "share"]

# after a first big move before 13:00, is the close above or below the pre-move price?
post = []
for s in sessions:
    b = s.bars
    ret = b.close.pct_change().abs()
    big = b[(ret > ret.quantile(.95)) & (b.end <= 780)]
    if len(big):
        first = big.iloc[0]
        prior = float(b[b.end < first.end].close.iloc[-1]) if (b.end < first.end).any() else float(first.open)
        post.append(dict(date=s.date, t=float(first.end), prior=prior, C=s.close,
                         move_after=s.close - prior))
post = pd.DataFrame(post)
post["up_after"] = post.move_after > 0

# figure: volatility curve + range completion
fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.7))
axes[0].plot([int(t[:2]) + int(t[3:]) / 60 for t in vol.time], vol.mean_abs_move, marker="o", ms=3)
axes[0].axvline(13, color="k", ls=":", lw=.8)
axes[0].set_xlabel("bar end (ET)"); axes[0].set_ylabel("mean |5m return| (%)")
axes[0].set_title("E16: intraday volatility curve")
axes[1].plot([int(c[:2]) + int(c[3:]) / 60 for c in comp.cutoff], comp["median completion"] * 100, marker="o")
axes[1].axhline(100, color="k", ls="--", lw=.8)
axes[1].set_xlabel("cutoff (ET)"); axes[1].set_ylabel("% of full-day range complete")
axes[1].set_title("E16: how much of the day is already printed")
fig.tight_layout(); fig.savefig(fig_path(EXP, "spikes")); plt.close(fig)

vt = vol[["time", "mean_abs_move", "n"]].rename(columns={"mean_abs_move": "mean |5m move| (%)", "n": "sessions"})

body = f"""**Question.** The user's picture is a day with a big morning spike/drop, a quiet
12:00–13:00 CT window, and a late move.  Where does the volatility actually sit, and how much
of the day's range is already on the chart by 13:00?

**Intraday volatility curve**

{md_table(vt)}

**Range completion by cutoff**

{md_table(comp)}

**When is the daily high/low printed?**

{md_table(extab)}

**When is the first >95th-percentile 5m move?**

{md_table(bigtab)}

**After a big morning move (first >95th-pct move before 13:00, n={len(post)})**

* close above the pre-move price: {post.up_after.mean()*100:.0f}%
* mean close − pre-move price: {post.move_after.mean():+.1f} pts
* median absolute continuation: {post.move_after.abs().median():.1f} pts

### What this says

* Volatility is **U-shaped**, as expected: the open and the last hour carry the largest 5m
  moves, the lunchtime window is the quietest.
* By 13:00 ET the market has already printed a median of
  **{comp[comp.cutoff=='13:00']['median completion'].iloc[0]*100:.0f}% of the full-day range**.  The morning really does
  contain most of the day's shape.  That is why the 13:00 chart "feels" informative.
* But the high and low are not both fixed: the high is already set
  {comp[comp.cutoff=='13:00']['P(high already set)'].iloc[0]*100:.0f}% of the time and the low
  {comp[comp.cutoff=='13:00']['P(low already set)'].iloc[0]*100:.0f}%; only
  {comp[comp.cutoff=='13:00']['P(both set)'].iloc[0]*100:.0f}% of days have both.  The remaining range is
  the afternoon's job.
* Big 5m moves are concentrated early, but they do not determine the close: after the first
  big move before 13:00, the close is above the pre-move price only
  {post.up_after.mean()*100:.0f}% of the time, with a median continuation of
  {post.move_after.abs().median():.1f} points.  A spike is a volatility event, not a directional
  forecast.

**Verdict.** Descriptive support for the "morning tells you the shape" intuition, but not for
an exact close.  The afternoon is a smaller-range continuation/randomization of the morning,
not a repeat of it.
"""
write_report(OUTDIR, "E16 — Spike timing and range completion", body, comp)
print(vol.to_string(index=False)); print(comp.round(3).to_string(index=False)); print(extab.round(3).to_string(index=False)); print(bigtab.round(3).to_string(index=False)); print(post.describe().round(2).to_string())

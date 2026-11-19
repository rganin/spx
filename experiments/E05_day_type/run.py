"""E05 — Day-type conditioning.

Can we classify the morning as trend vs range and switch the forecast accordingly?
Rules tested: always price, always midpoint/VWAP/POC, and a train-fitted switch:
    trend (high efficiency) -> current price
    range (low efficiency)  -> day midpoint (or VWAP)
The switch threshold is chosen on May–Aug and evaluated on Sep–Nov.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (fig_path, md_table, paired_boot_diff, setup_mpl, snapshot_frame,
                        split, wilson_ci, write_report)

EXP = "E05_day_type"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()

CUTS = ["13:00", "14:00"]
df = snapshot_frame(CUTS)
df["y"] = df["move"]
df = df.dropna(subset=["y", "eff", "rng_atr"])

res = []
for c in CUTS:
    g = df[df.cutoff == c].copy()
    g["eff_q"] = pd.qcut(g.eff, 4, labels=["Q1 choppy", "Q2", "Q3", "Q4 trending"])
    g["rng_q"] = pd.qcut(g.rng_atr, 3, labels=["narrow", "normal", "wide"])
    for col, lab in [("eff_q", "efficiency quartile"), ("rng_q", "range/ATR tercile")]:
        for k, s in g.groupby(col, observed=True):
            res.append(dict(cutoff=c, dimension=lab, group=str(k), n=len(s),
                            naive=(s.C - s.P).abs().mean(), midpoint=(s.C - s.M).abs().mean(),
                            vwap=(s.C - s.V).abs().mean(), poc=(s.C - s.POC).abs().mean(),
                            ib_mid=(s.C - (s.ib_hi + s.ib_lo) / 2).abs().mean(),
                            mean_move=s.y.mean(), p_up=(s.y > 0).mean()))
res = pd.DataFrame(res)
res.to_csv(OUTDIR / "results_groups.csv", index=False)

# Train-fitted switch: threshold on efficiency, direction of switch chosen on train
tr, te = split(df[df.cutoff == "13:00"])
switch_rows = []
for anchor in ["M", "V", "POC"]:
    for q in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7]:
        thr = tr.eff.quantile(q)
        # on train: range half uses anchor, trend half uses price
        for direction in ["range->anchor", "trend->anchor"]:
            def pred(frame):
                use_anchor = (frame.eff <= thr) if direction == "range->anchor" else (frame.eff > thr)
                return np.where(use_anchor, frame[anchor] - frame.P, 0.0)
            ptr = pred(tr); pte = pred(te)
            mae_tr = np.abs(tr.y - ptr).mean(); mae_te = np.abs(te.y - pte).mean()
            base_te = np.abs(te.y).mean()
            switch_rows.append(dict(anchor=anchor, q=q, direction=direction, thr=thr,
                                    mae_train=mae_tr, mae_test=mae_te, base_test=base_te,
                                    skill=1 - mae_te / base_te))
sw = pd.DataFrame(switch_rows)
best = sw.sort_values("mae_train").iloc[0]
# evaluate chosen rule on test with CI
anchor = best.anchor; thr = best.thr; direction = best.direction
use_anchor = (te.eff <= thr) if direction == "range->anchor" else (te.eff > thr)
pte = np.where(use_anchor, te[anchor] - te.P, 0.0)
diff = np.abs(te.y - pte) - np.abs(te.y)
lo, hi, p = paired_boot_diff(np.abs(te.y - pte), np.abs(te.y))
sw.to_csv(OUTDIR / "results_switch.csv", index=False)

# figure: MAE by efficiency quartile at 13:00
z = res[(res.cutoff == "13:00") & (res.dimension == "efficiency quartile")]
fig, ax = plt.subplots(figsize=(7.0, 3.9))
x = np.arange(len(z)); w = .2
for i, (col, lab) in enumerate([("naive", "current price"), ("midpoint", "day midpoint"),
                                ("vwap", "VWAP"), ("poc", "POC")]):
    ax.bar(x + (i - 1.5) * w, z[col], w, label=lab)
ax.set_xticks(x); ax.set_xticklabels(z.group)
ax.set_ylabel("MAE (points)"); ax.set_title("E05: no day-type switch beats the current price at 13:00 ET")
ax.legend(frameon=False, ncol=4, fontsize=8)
fig.tight_layout(); fig.savefig(fig_path(EXP, "mae_by_eff")); plt.close(fig)

show = res[res.cutoff == "13:00"].copy()
show = show[["dimension", "group", "n", "naive", "midpoint", "vwap", "poc", "ib_mid", "mean_move", "p_up"]]
show.columns = ["dimension", "group", "n", "price", "midpoint", "VWAP", "POC", "IB mid", "mean move", "P(up)"]

body = f"""**Question.** The user's intuition is regime-dependent: on a trending morning the close
should stay near the current price; on a choppy morning it should revert to the middle.  Is
there a day-type switch that improves the point forecast?

**Definition.** *Efficiency* = |price − open| / path length from 09:30 to the cutoff.  High
efficiency = directional morning; low = choppy.  Range/ATR uses the prior session's ATR.
Both are causal.  Groups are formed on the full sample for description; the switch threshold
is fitted on May–Aug only.

{md_table(show)}

**Fitted switch rules (13:00 ET).**  For each anchor and efficiency quantile, use the anchor
on one side and the current price on the other.  Ranked by *train* MAE, then evaluated once
on the untouched Sep–Nov sample.

Best train rule: **{anchor} when efficiency {'≤' if direction=='range->anchor' else '>'} {thr:.3f}, else price**
(train MAE {best.mae_train:.2f}).  Test MAE {best.mae_test:.2f} vs {best.base_test:.2f} for always-price;
skill {best.skill:+.3f}.  Paired bootstrap ΔMAE = {np.abs(te.y-pte).mean()-np.abs(te.y).mean():+.2f}
(95% CI {lo:+.2f} to {hi:+.2f}, p={p:.2f}).

### What this says

* The groups behave exactly as volatility theory predicts: **trending mornings have wider
  afternoon dispersion**, so midpoint/VWAP/POC forecasts are terrible there.  Choppy
  mornings are calmer, but the midpoint still does not beat the current price.
* No train-selected switch survives out of sample.  The best in-sample rule has negative
  test skill, and its confidence interval includes zero.
* Day type is useful for the **width** of the cone (E08), not for the **center**.

**Verdict.** Rejected as a point-forecast switch.  Keep "trend vs range" as a conditioning
variable for interval width and for scenario probabilities, not as a signal to move the
point estimate.
"""
write_report(OUTDIR, "E05 — Day-type conditioning", body, res)
print(show.to_string(index=False)); print(sw.sort_values("mae_train").head(8).to_string(index=False))

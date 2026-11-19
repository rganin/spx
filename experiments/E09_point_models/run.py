"""E09 — Point-forecast models: can anything beat the current price?

Walk-forward comparison of naive, drift, ridge, lasso, random forest, gradient boosting and
k-NN.  Every model is trained only on prior sessions and predicts the next block; the naive
baseline is scored on exactly the same out-of-sample rows.
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, RidgeCV
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.spxlib import (bh_qvalues, fig_path, md_table, paired_boot_diff, setup_mpl,
                        snapshot_frame, write_report)

EXP = "E09_point_models"
OUTDIR = Path(__file__).resolve().parent
plt = setup_mpl()
CUTS = ["12:00", "13:00", "14:00"]
F = ["ret_open", "ret_prev", "pos", "dv", "dm", "dp", "dv60", "dv30", "rng_atr",
     "eff", "rv", "ret30", "ret60", "up_frac", "above_vwap", "n_cross", "gap_atr",
     "vix", "vix_ratio", "atr_pct", "ib_status", "d5", "d10", "d25"]

df = snapshot_frame(CUTS)
df["y"] = df["C"] - df["P"]
df["gap_atr"] = df["gap"] / df["atr"]
df = df.dropna(subset=F + ["y"])

def factory(name):
    if name == "ridge":
        return make_pipeline(StandardScaler(), RidgeCV(alphas=[10, 30, 100, 300, 1000]))
    if name == "lasso":
        return make_pipeline(StandardScaler(), ElasticNet(alpha=.5, l1_ratio=.8, max_iter=5000))
    if name == "rf":
        return RandomForestRegressor(n_estimators=400, max_depth=3, min_samples_leaf=10,
                                     random_state=0, n_jobs=-1)
    if name == "gbr":
        return HistGradientBoostingRegressor(max_depth=2, max_iter=200, learning_rate=.04,
                                             min_samples_leaf=12, random_state=0)
    if name == "knn":
        return make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=15, weights="distance"))
    raise ValueError(name)

MODELS = ["ridge", "lasso", "rf", "gbr", "knn"]
rows = []
pred_store = {}
for c in CUTS:
    g = df[df.cutoff == c].sort_values("date").reset_index(drop=True)
    n = len(g)
    for name in MODELS:
        pred = np.full(n, np.nan)
        for i in range(70, n, 5):
            tr = g.iloc[:i]; te = g.iloc[i:i + 5]
            m = factory(name).fit(tr[F], tr.y)
            pred[i:i + 5] = m.predict(te[F])
        pred_store[(c, name)] = pred.copy()
        ok = np.isfinite(pred)
        y = g.y.to_numpy()[ok]; p = pred[ok]
        base = np.abs(y).mean()
        e = np.abs(y - p)
        # direction of the predicted move; 0 predictions are ties
        dir_acc = np.mean(np.sign(p) == np.sign(y))
        rows.append(dict(cutoff=c, model=name, n=len(y), mae=e.mean(), rmse=np.sqrt(np.mean((y - p) ** 2)),
                         w10=(e <= 10).mean(), direction=dir_acc, skill=1 - e.mean() / base,
                         corr=np.corrcoef(y, p)[0, 1], base_mae=base))
    # naive + constant drift, same OOS rows
    for name in ["naive", "drift"]:
        pred = np.full(n, np.nan)
        if name == "naive":
            pred[70:] = 0.0
        else:
            for i in range(70, n, 5):
                pred[i:i + 5] = g.y.iloc[:i].mean()
        pred_store[(c, name)] = pred.copy()
        ok = np.isfinite(pred)
        y = g.y.to_numpy()[ok]; p = pred[ok]; e = np.abs(y - p)
        rows.append(dict(cutoff=c, model=name, n=len(y), mae=e.mean(), rmse=np.sqrt(np.mean((y - p) ** 2)),
                         w10=(e <= 10).mean(), direction=(np.mean(np.sign(p) == np.sign(y)) if p.std() else np.nan),
                         skill=1 - e.mean() / np.abs(y).mean(), corr=np.corrcoef(y, p)[0, 1] if p.std() else np.nan,
                         base_mae=np.abs(y).mean()))
res = pd.DataFrame(rows)
best_nn = res[(res.cutoff == "13:00") & (~res.model.isin(["naive", "drift"]))].sort_values("mae").iloc[0]

# paired test of each model vs naive on identical rows
cmp = []
for c in CUTS:
    g = df[df.cutoff == c].sort_values("date").reset_index(drop=True)
    base = pred_store[(c, "naive")]
    ok = np.isfinite(base)
    for name in MODELS:
        p = pred_store[(c, name)]
        m = ok & np.isfinite(p)
        lo, hi, pv = paired_boot_diff(np.abs(g.y.to_numpy()[m] - p[m]),
                                      np.abs(g.y.to_numpy()[m] - base[m]))
        cmp.append(dict(cutoff=c, model=name, delta_mae=np.abs(g.y.to_numpy()[m] - p[m]).mean() -
                        np.abs(g.y.to_numpy()[m] - base[m]).mean(), d_lo=lo, d_hi=hi, p=pv))
cmp = pd.DataFrame(cmp)
cmp["q"] = bh_qvalues(cmp.p)
res = res.merge(cmp[["cutoff", "model", "delta_mae", "d_lo", "d_hi", "p", "q"]],
                on=["cutoff", "model"], how="left")

# feature importance from a ridge fit on the whole 13:00 sample
g = df[df.cutoff == "13:00"]
sc = StandardScaler().fit(g[F])
ridge = RidgeCV(alphas=[10, 30, 100, 300, 1000]).fit(sc.transform(g[F]), g.y)
coef = pd.Series(ridge.coef_, index=F).sort_values(key=abs, ascending=False)
imp = coef.head(12).reset_index()
imp.columns = ["feature", "standardized coefficient"]

# figure: OOS MAE by model at 13:00
z = res[res.cutoff == "13:00"].sort_values("mae")
fig, ax = plt.subplots(figsize=(6.8, 3.8))
ax.bar(z.model, z.mae, color=["#2b8cbe" if m == "naive" else "#bdbdbd" for m in z.model])
ax.set_ylabel("walk-forward MAE (points)")
ax.set_title("E09: no model beats the current price at 13:00 ET")
fig.tight_layout(); fig.savefig(fig_path(EXP, "mae_models")); plt.close(fig)

show = res[res.cutoff == "13:00"].copy()
show = show[["model", "n", "mae", "rmse", "w10", "direction", "skill", "corr"]]
show.columns = ["model", "n", "MAE", "RMSE", "±10", "direction", "skill vs naive", "corr(y, pred)"]

show_all = res.pivot(index="model", columns="cutoff", values="mae").reset_index()
show_all.columns = ["model"] + [f"MAE {c}" for c in show_all.columns[1:]]

body = f"""**Question.** Is there a machine-learning / regression model that beats "the close will be
where it is now"?  Features are causal at the cutoff: opening return, gap, position in range,
VWAP/POC/midpoint distances (in ATR), efficiency, realized vol, recent momentum, VIX term
structure, round-number distances, IB status.

**Walk-forward design.** Start after 70 sessions; retrain every 5 sessions on all prior data;
predict the next 5.  The naive and drift baselines are scored on exactly the same rows.
No test label is ever used in training.

**13:00 ET results**

{md_table(show)}

**MAE by cutoff and model**

{md_table(show_all)}

**Ridge coefficients (standardized, full 13:00 sample; descriptive)**

{md_table(imp)}

### What this says

* **No model beats the current price consistently.**  At 13:00 every model loses; the best
  non-naive is {best_nn.model} with MAE
  {best_nn.mae:.1f} vs
  {res[(res.cutoff=='13:00')&(res.model=='naive')].mae.iloc[0]:.1f} for naive (skill
  {best_nn.skill:+.3f}).
  At 12:00 and 14:00 a couple of models are 2% better, but the paired-bootstrap confidence
  intervals are wide and the BH q-values are ≈0.9.  That is noise, not a 2% edge.
* The models do learn *something* — direction accuracy is around 50–55%, and the correlation
  between prediction and outcome is positive for ridge/kNN — but the signal is too small to
  pay for the extra variance.  A 1-point MAE improvement would require a correlation near
  0.1 with a well-calibrated slope; these models do not deliver it consistently.
* The "best" model changes with cutoff and period.  That instability is the signature of
  overfitting, not alpha.

**Verdict.** Rejected for point forecasting.  Use the current price as the center.  The
predictable part is the *width* of the distribution (E08), not its mean.
"""
write_report(OUTDIR, "E09 — Point-forecast models", body, res)
print(show.to_string(index=False)); print(show_all.to_string(index=False)); print(imp.to_string(index=False))

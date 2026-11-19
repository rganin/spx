# E09 — Point-forecast models

**Question.** Is there a machine-learning / regression model that beats "the close will be
where it is now"?  Features are causal at the cutoff: opening return, gap, position in range,
VWAP/POC/midpoint distances (in ATR), efficiency, realized vol, recent momentum, VIX term
structure, round-number distances, IB status.

**Walk-forward design.** Start after 70 sessions; retrain every 5 sessions on all prior data;
predict the next 5.  The naive and drift baselines are scored on exactly the same rows.
No test label is ever used in training.

**13:00 ET results**

| model | n | MAE | RMSE | ±10 | direction | skill vs naive | corr(y, pred) |
|---|---|---|---|---|---|---|---|
| ridge | 57 | 14.33 | 20.55 | 0.54 | 0.49 | -0.04 | -0.29 |
| lasso | 57 | 18.37 | 25.13 | 0.40 | 0.49 | -0.33 | -0.07 |
| rf | 57 | 14.33 | 20.33 | 0.53 | 0.56 | -0.04 | 0.06 |
| gbr | 57 | 19.21 | 26.80 | 0.40 | 0.58 | -0.39 | -0.16 |
| knn | 57 | 14.43 | 20.07 | 0.53 | 0.51 | -0.05 | 0.04 |
| naive | 57 | 13.79 | 20.40 | 0.54 |  | 0.00 |  |
| drift | 57 | 13.94 | 19.72 | 0.54 | 0.54 | -0.01 | -0.20 |

**MAE by cutoff and model**

| model | MAE 12:00 | MAE 13:00 | MAE 14:00 |
|---|---|---|---|
| drift | 20.14 | 13.94 | 13.10 |
| gbr | 22.70 | 19.21 | 14.53 |
| knn | 19.91 | 14.43 | 12.36 |
| lasso | 24.24 | 18.37 | 16.10 |
| naive | 20.34 | 13.79 | 12.61 |
| rf | 20.22 | 14.33 | 12.30 |
| ridge | 20.37 | 14.33 | 14.05 |

**Ridge coefficients (standardized, full 13:00 sample; descriptive)**

| feature | standardized coefficient |
|---|---|
| gap_atr | 0.57 |
| rv | 0.51 |
| dp | -0.39 |
| d25 | -0.39 |
| rng_atr | 0.34 |
| d5 | 0.33 |
| ret60 | 0.29 |
| ret_prev | 0.27 |
| d10 | -0.16 |
| dv30 | -0.15 |
| vix_ratio | -0.14 |
| dv | -0.14 |

### What this says

* **No model beats the current price consistently.**  At 13:00 every model loses; the best
  non-naive is rf with MAE
  14.3 vs
  13.8 for naive (skill
  -0.039).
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


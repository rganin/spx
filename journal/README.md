# Prediction journal

Record every gut call *before* the close, then score it against the E14 system.  The point is
to test whether your judgment adds information beyond the cone.

CSV columns:

| column | meaning |
|---|---|
| `date` | session, YYYY-MM-DD |
| `time_et` | time of the call, e.g. 13:00 |
| `price` | SPX at the call |
| `predicted_close` | your point call |
| `interval_low`, `interval_high` | your own 80% interval (optional) |
| `confidence` | 1–5, subjective |
| `ib_state` | above / inside / below the 60-minute opening range |
| `notes` | what you saw on the chart |
| `actual_close` | fill after the session |
| `error` | actual_close − predicted_close |

Suggested scoring after 20–30 sessions:

* MAE and median absolute error of your point call vs the E14 point (current price).
* Your interval coverage vs the E14 80% coverage.
* Brier score for “will close within ±10 / ±20”.
* Split your calls by `ib_state`; the E12 result says the IB state should carry most of the
  directional information.

## Butterfly log

Use `butterfly_template.csv` for the long-butterfly version.  Record the center strike, wing
width, debit paid and the fair debit from `src/butterfly.py` *before* the trade.  After
expiration, fill `actual_close`, `payoff = max(0, width − |actual_close − center|)` and
`pnl = payoff − debit`.  The key question is not “did it pin?” but “did I consistently pay
less than fair value?”

## Ticket log (butterflies and condors)

Use `ticket_template.csv`.  The one column that matters is **`quote_to_fair`**.  If it is not
below ~0.7, the trade has no edge regardless of how good the chart looks.  Record `fair` from
`python3 -m src.ticket ...` *before* the trade, and fill `payoff` / `pnl` after the close.

After 20–30 tickets, plot `pnl` against `quote_to_fair`.  If the discount is real, P&L should
improve as `quote_to_fair` falls; if it does not, the "cheap" quotes were not actually cheap.

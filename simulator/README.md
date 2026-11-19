# SPX butterfly / condor replay simulator

A local, browser-based sandbox for the E18/E19 strategy.  You pick an archived session,
replay the 5-minute chart bar by bar, price a butterfly or condor against the historical
close distribution, buy it, and advance to the close to see the settlement.

The point is to test *your* assumptions manually: where you would have placed the strikes,
whether the quote looked cheap, and what actually happened.

## Run

```bash
cd /home/rganin/spx_analyze
python3 simulator/server.py                # http://127.0.0.1:8787
python3 simulator/server.py --open         # also opens a browser
python3 simulator/server.py --port 9000    # another port
```

No external dependencies: the server is Python standard library only, the front end is
plain HTML/CSS/JS with a hand-drawn canvas chart.

## What it does

| area | behaviour |
|---|---|
| **left column** | all 127 archived sessions; only prior-day info is shown (no leakage) |
| **chart** | 5-minute candles revealed up to the replay cursor, with the current price, prior close, and your tent drawn on it |
| **playback** | play / pause / step / speed, plus presets for 13:00, 14:00, 15:00, 15:30 and the close (space = play, → = step) |
| **structure** | butterfly (wing `W`) or long condor (plateau `b`, outer wing `a`); the center tracks the price or can be pinned |
| **quote** | synthetic ask that updates as the replay advances |
| **trade** | buy at the ask (or type any debit), then advance to the close to settle |
| **review** | payoff, P&L, and (always, after the fact) the historical fair value and `ask / fair` |
| **log** | every simulated trade persists in `simulator/trades.db` with win rate, total P&L and average `ask / fair` |

## How prices are simulated

The archive has **no option prices**, so the simulator has to generate them.  Two numbers
drive every quote:

1. **Fair value** — the mean expiration payoff of the *same relative structure* (same offset
   from spot, same width) across the other 126 sessions, evaluated at the same clock time.
   Leave-one-out, so the day you are trading never contributes to its own fair value.
   This is exactly the E19 calculation, which is why the numbers match the research.
2. **Quote** — `fair × richness + half-spread`, rounded up to the 0.05 tick.

`richness` is how rich the market is:

| market mode | richness |
|---|---|
| `realistic` (default) | one draw per day/structure from N(1, 0.18), clipped to [0.45, 1.9], plus a slow intraday wobble |
| `fair` | 1.0 — no edge available |
| `cheap` | 0.75 |
| `rich` | 1.15 |

`realistic` is the honest test: some days the market sells you the tent at 0.7× fair, some
days at 1.4×, and you do not know which until the day is over.  `fair` is the control
condition — it should produce a coin flip.

The quote is deterministic for a given (day, structure, minute), so refreshing or replaying
never re-rolls a fill.

## The workflow this is built for

1. Pick a recent day.
2. Hit **14:00**, then **play** (or step) and watch the quote move.
3. Set the structure: center follows price unless you pin it; try `W=20` at the money, and a
   `W=5` ten or fifteen points away.
4. Buy at the ask, then hit **close**.
5. Read the position card: payoff, P&L, and the fair value you were charged against.
6. Repeat.  The log's `avg ask/fair` and P&L are the test of the E19 thesis: if the discount
   is real, P&L should improve as `ask/fair` falls.

## Leakage rules

* `/api/day` only returns bars up to `cursor`; the rest of the day is never sent.
* The official close is only released by `/api/trade/<id>/settle` once the client reports it
  has reached the last bar.  (This is honour-system on the client side; do not call it from
  the console if you want an honest test.)
* Fair value is leave-one-out.

## Files

```
simulator/
  server.py        HTTP server, pricing, market model, SQLite log
  test_sim.py      functional tests (python3 simulator/test_sim.py)
  trades.db        created on first run
  static/
    index.html     layout
    style.css      dark theme
    app.js         canvas chart, replay, ticket, log
```

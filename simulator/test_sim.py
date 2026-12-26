#!/usr/bin/env python3
"""Functional tests for the simulator backend (no sockets needed)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server as S  # noqa: E402


def test_payoff_butterfly():
    assert S.payoff("bf", 7340, 7340, 10) == 10
    assert S.payoff("bf", 7345, 7340, 10) == 5
    assert S.payoff("bf", 7350, 7340, 10) == 0
    assert S.payoff("bf", 7330, 7340, 10) == 0
    assert abs(S.payoff("bf", 7333, 7340, 10) - 3) < 1e-9


def test_payoff_condor():
    # strikes c-a, c-b, c+b, c+a with a=25, b=20 -> plateau +/-20, max payoff 5
    assert S.payoff("cd", 7340, 7340, 25, 20) == 5
    assert S.payoff("cd", 7360, 7340, 25, 20) == 5
    assert abs(S.payoff("cd", 7362.5, 7340, 25, 20) - 2.5) < 1e-9
    assert S.payoff("cd", 7365, 7340, 25, 20) == 0
    assert S.payoff("cd", 7315, 7340, 25, 20) == 0
    assert S.payoff("cd", 7320, 7340, 25, 20) == 5


def test_day_is_truncated():
    d = S.api_day({"date": ["2026-11-17"], "cursor": ["5"]})
    assert d["cursor"] == 5 and len(d["bars"]) == 6 and d["done"] is False
    end = S.api_day({"date": ["2026-11-17"], "cursor": ["999"]})
    assert end["done"] is True and len(end["bars"]) == end["total"]


def test_quote_is_deterministic():
    a = S.api_quote({"date": ["2026-11-17"], "minute": ["840"], "kind": ["bf"],
                     "center": ["7330"], "w": ["10"], "mode": ["random"]})
    b = S.api_quote({"date": ["2026-11-17"], "minute": ["840"], "kind": ["bf"],
                     "center": ["7330"], "w": ["10"], "mode": ["random"]})
    assert a == b
    assert a["fair"] > 0 and a["quote"] > 0


def test_fair_degrades_with_distance():
    near = S.api_quote({"date": ["2026-11-17"], "minute": ["840"], "kind": ["bf"],
                        "center": ["7330"], "w": ["10"], "mode": ["fair"]})["fair"]
    far = S.api_quote({"date": ["2026-11-17"], "minute": ["840"], "kind": ["bf"],
                       "center": ["7400"], "w": ["10"], "mode": ["fair"]})["fair"]
    assert near > far


def test_trade_lifecycle():
    q = S.api_quote({"date": ["2026-11-17"], "minute": ["840"], "kind": ["bf"],
                     "center": ["7340"], "w": ["5"], "mode": ["fair"]})
    t = S.api_open({"date": "2026-11-17", "minute": 840, "kind": "bf", "center": 7340,
                    "w": 5, "b": 0, "debit": q["quote"], "fair": q["fair"],
                    "quote": q["quote"]})["trade"]
    assert t["status"] == "open"
    early = S.api_settle(t["id"], {"date": "2026-11-17", "cursor": 10})
    assert "error" in early
    done = S.api_settle(t["id"], {"date": "2026-11-17", "cursor": 78})["trade"]
    assert done["status"] == "settled"
    close = S.BOOK.official["2026-11-17"]
    assert abs(done["payoff"] - max(0, 5 - abs(close - 7340))) < 1e-3
    assert abs(done["pnl"] - (done["payoff"] - t["debit"])) < 1e-3


def test_leave_one_out_excludes_today():
    _, n = S.fair_value("2026-11-17", 840, "bf", 7330, 10, 0)
    assert n == len(S.BOOK.dates) - 1


def test_settle_open_sweeps():
    S.api_open({"date": "2026-06-10", "minute": 840, "kind": "bf", "center": 6000,
                "w": 20, "b": 0, "debit": 3.0, "fair": 5.0, "quote": 3.0})
    settled = S.api_settle_open()["settled"]
    assert len(settled) >= 1
    assert all(t["status"] == "settled" for t in settled)


def _end_index(day, minute):
    bars = S.BOOK.bars[day]
    return next(i for i, b in enumerate(bars) if b["end"] >= minute)


def test_zone_starts_after_noon():
    day = "2026-11-17"
    assert S.api_day({"date": [day], "cursor": ["20"]})["zone"]["active"] is False
    idx = _end_index(day, 725)                     # the 12:00 bar
    z = S.api_day({"date": [day], "cursor": [str(idx)]})["zone"]
    assert z["active"] is True
    assert z["target"] == S.BOOK.bars[day][idx]["c"]
    lo, hi = z["now"]["p80"]
    assert lo < z["target"] < hi
    assert z["now"]["p50"][0] >= lo and z["now"]["p50"][1] <= hi


def test_zone_narrows_into_the_close():
    day = "2026-11-17"
    early = S.api_day({"date": [day], "cursor": [str(_end_index(day, 725))]})["zone"]["now"]["p80"]
    late = S.api_day({"date": [day], "cursor": [str(_end_index(day, 960))]})["zone"]["now"]["p80"]
    assert (late[1] - late[0]) < (early[1] - early[0])


def test_zone_is_causal():
    day = "2026-11-17"
    idx = _end_index(day, 840)
    end = S.BOOK.bars[day][idx]["end"]
    z = S.api_day({"date": [day], "cursor": [str(idx)]})["zone"]
    assert z["history"][-1]["m"] == end
    assert all(q["m"] <= end for q in z["history"])
    assert z["target"] == S.BOOK.bars[day][idx]["c"]     # last price, not the close


def test_zone_has_no_lookahead():
    day = "2026-11-17"
    zone = S.BOOK.zone
    a = zone.curve(day, 870)
    sess = S.BOOK.sessions[day]
    old = sess.close
    sess.close = old + 500          # a leak of today's outcome would move the zone
    zone.reset()
    b = zone.curve(day, 870)
    sess.close = old
    zone.reset()
    assert a == b


def test_zone_locks_at_1430_and_never_moves():
    day = "2026-11-17"
    pre = S.BOOK.zone.curve(day, 865)
    assert pre["locked"] is False and "lock" not in pre

    at = S.BOOK.zone.curve(day, 870)
    end = S.BOOK.zone.curve(day, 960)
    assert at["locked"] is True and end["locked"] is True
    assert at["lock"] == end["lock"]            # frozen, never re-anchored
    assert at["lock"]["m"] == 870
    assert end["history"][-1]["m"] == 870       # forming band stops at the lock


def test_zone_one_bucket_strike_range():
    lk = S.BOOK.zone.lock("2026-10-15")
    assert lk["m"] == 870
    assert lk["strike"] % 5 == 0
    assert lk["lo"] % 5 == 0 and lk["hi"] % 5 == 0
    assert lk["lo"] <= lk["strike"] <= lk["hi"]
    assert lk["strikes"] == int((lk["hi"] - lk["lo"]) / 5 + 1)
    assert 0.90 <= lk["hit"] <= 0.96
    assert lk["n"] == 127
    assert lk["p90"][0] <= lk["target"] <= lk["p90"][1]
    assert lk["strikes"] == 11                    # the high/low-vol band is tight


def test_zone_band_coverage():
    cov = S.BOOK.zone.coverage()
    assert cov["n"] == 127
    assert 0.93 <= cov["hit"] <= 0.96
    assert cov["median_strikes"] <= 12
    lk = S.BOOK.zone.lock("2026-11-17")            # volatile breakdown day
    assert lk["strikes"] == 21


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print(f"ok  {name}")
    S.STORE.clear()
    print("all simulator tests passed")

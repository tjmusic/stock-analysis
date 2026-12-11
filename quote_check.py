"""One-shot, read-only Tiger OpenAPI checks; no trading client."""
import argparse
from datetime import date, datetime, timezone
import json
import os
from pathlib import Path
from time import monotonic
from zoneinfo import ZoneInfo

HK = ZoneInfo("Asia/Hong_Kong")
SYMBOLS = ("00700", "00981", "00100", "02513")
MINUTE = 60_000

def ms(t):
    return int(t.timestamp() * 1000)

def hk_iso(value):
    return datetime.fromtimestamp(value / 1000, HK).isoformat()

def expected_minutes(now):
    """Full-day regular session, left-labelled, completed bars only."""
    if now.weekday() >= 5:
        return set()
    cutoff = ms(now.replace(second=0, microsecond=0))
    starts = [(9, 30, 12, 0), (13, 0, 16, 0)]
    return {v for sh, sm, eh, em in starts
            for v in range(ms(now.replace(hour=sh, minute=sm, second=0, microsecond=0)),
                           min(cutoff, ms(now.replace(hour=eh, minute=em, second=0, microsecond=0))),
                           MINUTE)}

def audit_bars(rows, expected):
    times = [int(r["time"]) for r in rows]
    missing = sorted(expected - set(times))
    return {"rows": len(rows), "expected_completed_minutes": len(expected),
            "missing_minutes": len(missing), "first_missing_hkt": [hk_iso(t) for t in missing[:10]],
            "duplicate_rows": len(times) - len(set(times)),
            "outside_expected_window": len(set(times) - expected)}

def audit_ticks(rows, received_ms, session_date):
    todays = [r for r in rows if datetime.fromtimestamp(int(r["time"]) / 1000, HK).date() == session_date]
    ids = [int(r["index"]) for r in todays]
    unique = sorted(set(ids))
    latest = max((int(r["time"]) for r in todays), default=None)
    return {"sample_rows": len(rows), "current_date_rows": len(todays),
            "first_index": unique[0] if unique else None,
            "last_index": unique[-1] if unique else None,
            "missing_indices_between_first_and_last": (unique[-1] - unique[0] + 1 - len(unique)) if unique else None,
            "duplicate_indices": len(ids) - len(unique),
            "latest_exchange_time_hkt": hk_iso(latest) if latest is not None else None,
            "latest_trade_age_ms": received_ms - latest if latest is not None else None}

def audit_depth(depth):
    bids = [row for row in depth.get("bids", []) if row[0] > 0 and row[1] > 0]
    asks = [row for row in depth.get("asks", []) if row[0] > 0 and row[1] > 0]
    best_bid = max((row[0] for row in bids), default=None)
    best_ask = min((row[0] for row in asks), default=None)
    return {"live_bid_levels": len(bids), "live_ask_levels": len(asks),
            "best_bid_hkd": best_bid, "best_ask_hkd": best_ask,
            "spread_hkd": round(best_ask - best_bid, 6) if best_bid is not None and best_ask is not None else None,
            "exchange_timestamp_ms": None}

def timed(call, summary):
    start = monotonic()
    try:
        value = call()
        now = datetime.now(timezone.utc)
        return {"received_at": now.isoformat(), "request_ms": round((monotonic() - start) * 1000),
                "data": summary(value, now)}
    except Exception as err:
        return {"error_type": type(err).__name__,
                "request_ms": round((monotonic() - start) * 1000)}

def records(frame, symbol, names):
    if not set(names).issubset(frame.columns):
        if frame.empty:
            return []
        raise ValueError("unexpected response columns")
    return frame.loc[frame["symbol"].astype(str).str.zfill(5) == symbol, list(names)].to_dict("records")

def build_client(factory, config):
    return factory(config, is_grab_permission=False)

def dated_bar_parameters(day, adjustment):
    return {"period": "1min", "date": day.strftime("%Y%m%d"), "right": adjustment}

def is_nonempty_history(result):
    return result.get("data", {}).get("rows", 0) > 0

def run(client, symbols, session, bar_label, bar_right):
    session_end = datetime(session.year, session.month, session.day, 16, tzinfo=HK)
    expected = expected_minutes(session_end)
    output = {"market": "HK", "session_date": session.isoformat(),
              "mode": "historical_only_no_device_claim",
              "bar_label_input": bar_label,
              "session_assumption": "full regular weekday; holidays/half-days not inferred",
              "historical_quota_probe": timed(lambda: client.get_kline_quota(with_details=False),
                                              lambda value, _: {"response_present": value is not None}),
              "symbols": {}}
    for sym in symbols:
        def bars_summary(frame, _):
            rows = records(frame, sym, ("time",))
            if bar_label == "end":
                rows = [{"time": int(row["time"]) - MINUTE} for row in rows]
            return audit_bars(rows, expected)

        bars = timed(lambda: client.get_bars([sym], **dated_bar_parameters(session, bar_right)), bars_summary)
        output["symbols"][sym] = {"bars": bars, "nonempty_result": is_nonempty_history(bars)}
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config-dir", default=os.environ.get("TIGER_CONFIG_DIR", "~/.tigeropen"))
    p.add_argument("--symbols", nargs="+", default=SYMBOLS)
    p.add_argument("--date", type=date.fromisoformat, required=True, metavar="YYYY-MM-DD",
                   help="completed Hong Kong trading day")
    p.add_argument("--bar-label", choices=["start", "end"], default="start")
    args = p.parse_args()
    if any(len(sym) != 5 or not sym.isascii() or not sym.isdigit() for sym in args.symbols):
        p.error("use five-digit Hong Kong symbols, e.g. 00700")
    now = datetime.now(HK)
    if args.date.weekday() >= 5 or args.date > now.date() or (args.date == now.date() and now.hour * 60 + now.minute < 16 * 60 + 12):
        p.error("provide a completed Hong Kong weekday session, after 16:12 HKT for today")
    config = Path(args.config_dir).expanduser()
    if not (config / "tiger_openapi_config.properties").is_file():
        p.error("Tiger configuration missing; use a private directory outside the repository")
    try:
        from tigeropen.common.consts import QuoteRight
        from tigeropen.quote.quote_client import QuoteClient
        from tigeropen.tiger_open_config import TigerOpenClientConfig
        client = build_client(QuoteClient, TigerOpenClientConfig(props_path=str(config)))
        out = run(client, args.symbols, args.date, args.bar_label, QuoteRight.NR)
    except Exception as err:
        print(json.dumps({"setup_error_type": type(err).__name__}))
        return 2
    print(json.dumps(out, indent=2, ensure_ascii=False))
    calls_ok = "error_type" not in out["historical_quota_probe"] and all(
        group["nonempty_result"] for group in out["symbols"].values())
    return 0 if calls_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
StonksV2 Pipeline — NSE/BSE stock screener & indicator analysis.

Usage:
    python run.py               # Full pipeline (all steps)
    python run.py --fetch-only  # Only fetch & cache data
    python run.py --analyze     # Analyze from cache (screen + indicators + opportunities + export)
    python run.py --clear-cache # Clear all cached data
"""

import sys
import json
from datetime import datetime, timezone

from config import get_symbols, get_data_path
from fetcher import DataFetcher
from indices import get_index
from scanner import MoveScanner
from drawdown import DrawdownFilter
from multi_tf import MultiTimeframeBuilder
from snapshot import IndicatorSnapshot
from opportunity import OpportunityScorer


def save_json(filename, data):
    path = get_data_path(filename)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2, default=str)
    print(f"  Saved {path.name}")
    return path


def load_json(filename):
    path = get_data_path(filename)
    if not path.exists():
        return None
    with open(path) as f:
        return json.load(f)


def fetch():
    print("\n=== STEP 1: Fetch Data ===")
    fetcher = DataFetcher()
    all_data = fetcher.fetch_universe(interval="1d", period="1y", max_workers=15)
    print(f"  Fetched daily data for {len(all_data)} stocks")

    save_json("_metadata.json", {
        "stocks_available": len(all_data),
        "fetch_timestamp": datetime.now(timezone.utc).isoformat(),
    })
    return all_data


def analyze(all_data=None):
    print("\n=== STEP 2: Screen for Moves ===")
    fetcher = DataFetcher()

    if all_data is None:
        all_data = {}
        symbols = get_symbols()
        for sym in symbols[:200]:
            df = fetcher.fetch_single(sym, "1d", "1y")
            if df is not None and not df.empty:
                all_data[sym] = df
        print(f"  Loaded {len(all_data)} stocks from cache")

    scanner = MoveScanner()
    screened = scanner.scan_universe(all_data)
    print(f"  Found 20-50% moves in {len(screened)} stocks")

    drawdown_filter = DrawdownFilter()
    dd_results = {}
    for sym, df in all_data.items():
        dd_info = drawdown_filter.compute_drawdown(df)
        if dd_info:
            dd_results[sym] = dd_info

    print(f"  Stocks with drawdown data: {len(dd_results)}")

    combo = {sym: screened[sym] for sym in screened}
    print(f"  Stocks with moves: {len(combo)}")

    save_json("moves.json", combo)
    save_json("drawdown.json", dd_results)

    print("\n=== STEP 3: Compute Indicators ===")
    all_tf_data = {}
    for sym in combo:
        df_1d = fetcher.fetch_single(sym, "1d", "2y")
        if df_1d is not None and not df_1d.empty:
            all_tf_data[sym] = MultiTimeframeBuilder.build_all_timeframes(df_1d)

    snapshotter = IndicatorSnapshot()
    snapshots = snapshotter.snapshot_universe(all_tf_data, combo)
    print(f"  Computed indicators for {len(snapshots)} move events")

    save_json("indicators.json", snapshots)

    print("\n=== STEP 4: Score Opportunities ===")
    scorer = OpportunityScorer(top_n=20)
    opportunities = scorer.score_opportunities(snapshots, dd_results)
    print(f"  Found {len(opportunities)} high-potential opportunities")

    save_json("opportunities.json", opportunities)

    if opportunities:
        print("\n  Top Opportunities:")
        for i, opp in enumerate(opportunities[:5], 1):
            print(f"    {i}. {opp['symbol']}: {opp['drawdown_pct']}% below ATH, "
                  f"target +{opp['target_return_estimate']}% → ₹{opp['estimated_target_price']}")

    print("\n=== STEP 5: Export Dashboard Data ===")
    stocks_combined = {}
    all_syms = set(combo.keys()) | set(dd_results.keys()) | set(
        k.split("_move_")[0] for k in snapshots
    )

    for sym in all_syms:
        stocks_combined[sym] = {
            "symbol": sym,
            "exchange": "NSE" if ".NS" in sym else "BSE",
            "index": get_index(sym),
            "moves": combo.get(sym, []),
            "drawdown": dd_results.get(sym),
            "indicator_keys": [k for k in snapshots if k.startswith(sym)],
        }

    meta = load_json("_metadata.json") or {}
    dashboard = {
        "metadata": {
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "total_stocks": len(stocks_combined),
            "stocks_with_moves": len(combo),
            "stocks_in_drawdown_range": len(dd_results),
            "total_indicator_snapshots": len(snapshots),
            "opportunities_count": len(opportunities),
        },
        "stocks": stocks_combined,
        "opportunities": opportunities,
        "indicators": snapshots,
    }

    save_json("dashboard.json", dashboard)
    print(f"\n  Dashboard: {len(stocks_combined)} stocks, {len(snapshots)} indicator snapshots")


def main():
    args = set(sys.argv[1:])

    if "--clear-cache" in args:
        DataFetcher().clear_cache()
        for f in get_data_path("").glob("*.json"):
            f.unlink()
        print("Cache cleared.")
        return

    if "--fetch-only" in args:
        fetch()
        return

    if "--analyze" in args:
        analyze()
        return

    all_data = fetch()
    analyze(all_data)


if __name__ == "__main__":
    main()

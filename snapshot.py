import pandas as pd
import numpy as np

from indicators import (
    PriceActionIndicators,
    CandlestickPatterns,
    SMCIndicators,
    VCPIndicators,
    GannIndicators,
    StandardIndicators,
    SupplyDemandIndicators,
)

class IndicatorSnapshot:
    def __init__(self):
        self.indicators = {
            "price_action": PriceActionIndicators(),
            "candlestick": CandlestickPatterns(),
            "smc": SMCIndicators(),
            "vcp": VCPIndicators(),
            "gann": GannIndicators(),
            "standard": StandardIndicators(),
            "supply_demand": SupplyDemandIndicators(),
        }

    def compute_single(self, df, lookback=30):
        if df is None or df.empty or len(df) < lookback:
            return None

        df_slice = df.iloc[-lookback:].copy()
        result = {}

        for name, indicator in self.indicators.items():
            try:
                indicator_result = indicator.compute(df_slice)
                if indicator_result:
                    result[name] = indicator_result
            except Exception:
                result[name] = {}

        return result

    def compute_at_index(self, df, entry_index, lookback=60):
        if df is None or df.empty or entry_index < lookback:
            entry_index = min(lookback, len(df) - 1)

        df_slice = df.iloc[max(0, entry_index - lookback):entry_index + 3].copy()
        if len(df_slice) < 20:
            return None

        result = {}
        for name, indicator in self.indicators.items():
            try:
                indicator_result = indicator.compute(df_slice)
                if indicator_result:
                    result[name] = indicator_result
            except Exception:
                result[name] = {}

        return result

    def snapshot_universe(self, data_dict, screened_moves):
        snapshots = {}
        for symbol, moves in screened_moves.items():
            df_dict = data_dict.get(symbol, {})
            hist_1d = df_dict.get("1d")
            if hist_1d is None:
                hist_1d = data_dict.get(symbol, {}).get("1d")

            if hist_1d is None or hist_1d.empty:
                continue

            from multi_tf import MultiTimeframeBuilder
            tfs = MultiTimeframeBuilder.build_all_timeframes(hist_1d)

            for move_idx, move in enumerate(moves):
                entry_idx = move.get("entry_index", 0)
                tf_snapshots = {}
                for tf_name, tf_df in tfs.items():
                    bar_series = tf_df.iloc[-min(60, len(tf_df)):]
                    indicator_data = self.compute_single(bar_series, lookback=min(60, len(bar_series)))
                    if indicator_data:
                        tf_snapshots[tf_name] = indicator_data

                if tf_snapshots:
                    key = f"{symbol}_move_{move_idx}"
                    snapshots[key] = {
                        "symbol": symbol,
                        "move": move,
                        "timeframes": tf_snapshots,
                    }

        return snapshots

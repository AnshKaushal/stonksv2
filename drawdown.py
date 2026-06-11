import pandas as pd
import numpy as np
from config import DRAWDOWN_MIN, DRAWDOWN_MAX

class DrawdownFilter:
    def __init__(self, min_drawdown=DRAWDOWN_MIN, max_drawdown=DRAWDOWN_MAX):
        self.min_dd = min_drawdown / 100
        self.max_dd = max_drawdown / 100

    def compute_drawdown(self, df):
        if df is None or df.empty or 'Close' not in df.columns or 'High' not in df.columns:
            return None
        current_price = df['Close'].iloc[-1]
        all_time_high = df['High'].max()
        if all_time_high == 0:
            return None
        dd = (all_time_high - current_price) / all_time_high
        ath_idx = df['High'].idxmax()
        ath_date = str(ath_idx.date()) if isinstance(ath_idx, pd.Timestamp) else None
        return {
            "current_price": round(float(current_price), 2),
            "all_time_high": round(float(all_time_high), 2),
            "drawdown_pct": round(float(dd * 100), 2),
            "ath_date": ath_date,
        }

    def is_in_range(self, dd_info):
        if dd_info is None:
            return False
        dd = dd_info["drawdown_pct"] / 100
        return self.min_dd <= dd <= self.max_dd

    def filter_universe(self, data_dict):
        results = {}
        for symbol, df in data_dict.items():
            dd_info = self.compute_drawdown(df)
            if dd_info and self.is_in_range(dd_info):
                results[symbol] = dd_info
        return results

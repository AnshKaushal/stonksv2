import pandas as pd
import numpy as np
from config import RETURN_MIN, RETURN_MAX, HOLDING_MIN, HOLDING_MAX, LOOKBACK_MONTHS

class MoveScanner:
    def __init__(self, min_return=RETURN_MIN, max_return=RETURN_MAX,
                 min_days=HOLDING_MIN, max_days=HOLDING_MAX,
                 lookback_months=LOOKBACK_MONTHS):
        self.min_return = min_return / 100
        self.max_return = max_return / 100
        self.min_days = min_days
        self.max_days = max_days
        self.lookback_months = lookback_months

    def scan(self, df):
        if df is None or df.empty:
            return []
        if 'Close' not in df.columns:
            return []

        df = df.copy()
        if isinstance(df.index, pd.DatetimeIndex):
            df = df.reset_index()
            if 'index' in df.columns:
                df = df.rename(columns={'index': 'Date'})
        elif 'Date' not in df.columns:
            df['Date'] = pd.Timestamp.now()

        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date').reset_index(drop=True)

        cutoff = df['Date'].max() - pd.DateOffset(months=self.lookback_months)
        df = df[df['Date'] >= cutoff].reset_index(drop=True)

        if len(df) < self.max_days + 5:
            return []

        prices = df['Close'].values
        dates = df['Date'].values
        moves = []

        for i in range(len(df) - self.min_days):
            for j in range(i + self.min_days, min(i + self.max_days + 1, len(df))):
                entry = prices[i]
                exit_p = prices[j]
                if entry == 0:
                    continue
                ret = (exit_p - entry) / entry
                if self.min_return <= ret <= self.max_return:
                    delta = pd.Timestamp(dates[j]) - pd.Timestamp(dates[i])
                    holding_days = delta.days
                    if holding_days < 1:
                        holding_days = j - i
                    moves.append({
                        "entry_date": str(pd.Timestamp(dates[i]).date()),
                        "exit_date": str(pd.Timestamp(dates[j]).date()),
                        "entry_price": round(float(entry), 2),
                        "exit_price": round(float(exit_p), 2),
                        "return_pct": round(float(ret * 100), 2),
                        "holding_days": holding_days,
                        "entry_index": int(i),
                        "exit_index": int(j),
                    })

        if not moves:
            return []

        best_moves = {}
        grouped = {}
        for m in moves:
            key = m["entry_date"]
            if key not in grouped or m["return_pct"] > grouped[key]["return_pct"]:
                grouped[key] = m

        for m in grouped.values():
            best_moves[m["entry_date"]] = m

        return list(best_moves.values())

    def scan_universe(self, data_dict):
        results = {}
        for symbol, df in data_dict.items():
            moves = self.scan(df)
            if moves:
                results[symbol] = moves
        return results

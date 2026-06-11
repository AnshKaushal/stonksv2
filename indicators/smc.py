import numpy as np
import pandas as pd

class SMCIndicators:
    @staticmethod
    def find_order_blocks(df, lookback=30):
        if df is None or df.empty or len(df) < 10:
            return {}

        closes = df['Close'].values
        highs = df['High'].values
        lows = df['Low'].values
        opens = df['Open'].values
        volumes = df['Volume'].values if 'Volume' in df.columns else np.ones_like(closes)

        result = {}
        order_blocks = []

        for i in range(max(2, len(df) - lookback), len(df) - 1):
            if i < 1 or i >= len(df) - 1:
                continue
            if closes[i] < opens[i]:
                if closes[i + 1] > opens[i + 1] and highs[i + 1] > highs[i]:
                    ob = {
                        "type": "bullish_ob",
                        "zone_high": float(np.round(highs[i], 2)),
                        "zone_low": float(np.round(lows[i], 2)),
                        "strength": "strong" if volumes[i] > np.mean(volumes[max(0, i-10):i+1]) * 1.5 else "moderate",
                        "index": i,
                    }
                    order_blocks.append(ob)
            elif closes[i] > opens[i]:
                if closes[i + 1] < opens[i + 1] and lows[i + 1] < lows[i]:
                    ob = {
                        "type": "bearish_ob",
                        "zone_high": float(np.round(highs[i], 2)),
                        "zone_low": float(np.round(lows[i], 2)),
                        "strength": "strong" if volumes[i] > np.mean(volumes[max(0, i-10):i+1]) * 1.5 else "moderate",
                        "index": i,
                    }
                    order_blocks.append(ob)

        result["order_blocks"] = order_blocks[-5:] if order_blocks else []

        fvgs = []
        for i in range(max(2, len(df) - lookback), len(df) - 2):
            if i + 2 >= len(df):
                break
            if lows[i + 1] > highs[i + 2]:
                fvgs.append({
                    "type": "bullish_fvg",
                    "gap_high": float(np.round(lows[i + 1], 2)),
                    "gap_low": float(np.round(highs[i + 2], 2)),
                    "gap_size": float(np.round(lows[i + 1] - highs[i + 2], 2)),
                })
            elif highs[i + 1] < lows[i + 2]:
                fvgs.append({
                    "type": "bearish_fvg",
                    "gap_high": float(np.round(lows[i + 2], 2)),
                    "gap_low": float(np.round(highs[i + 1], 2)),
                    "gap_size": float(np.round(lows[i + 2] - highs[i + 1], 2)),
                })

        result["fair_value_gaps"] = fvgs[-3:] if fvgs else []

        recent_20_high = max(highs[-20:]) if len(highs) >= 20 else max(highs)
        recent_20_low = min(lows[-20:]) if len(lows) >= 20 else min(lows)
        current_close = closes[-1]
        result["liquidity_sweep_high"] = float(np.round(recent_20_high - current_close, 2)) if current_close < recent_20_high else 0
        result["liquidity_sweep_low"] = float(np.round(current_close - recent_20_low, 2)) if current_close > recent_20_low else 0
        result["swept_high"] = bool(closes[-1] > recent_20_high)
        result["swept_low"] = bool(closes[-1] < recent_20_low)

        breaker_blocks = []
        for i in range(max(2, len(df) - lookback), len(df) - 2):
            if i + 1 >= len(df):
                break
            for ob in order_blocks:
                if ob["index"] == i:
                    if ob["type"] == "bullish_ob" and closes[i + 1] < ob["zone_low"]:
                        breaker_blocks.append({
                            "type": "bullish_breaker",
                            "broken_level": ob["zone_low"],
                            "index": i,
                        })
                    elif ob["type"] == "bearish_ob" and closes[i + 1] > ob["zone_high"]:
                        breaker_blocks.append({
                            "type": "bearish_breaker",
                            "broken_level": ob["zone_high"],
                            "index": i,
                        })

        result["breaker_blocks"] = breaker_blocks[-3:] if breaker_blocks else []

        return result

    @staticmethod
    def compute(df):
        return SMCIndicators.find_order_blocks(df)

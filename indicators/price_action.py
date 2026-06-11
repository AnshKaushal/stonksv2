import pandas as pd
import numpy as np

class PriceActionIndicators:
    @staticmethod
    def compute(df):
        if df is None or df.empty or len(df) < 30:
            return {}

        result = {}
        closes = df['Close'].values
        highs = df['High'].values
        lows = df['Low'].values
        volumes = df['Volume'].values if 'Volume' in df.columns else np.ones_like(closes)

        result['trend_slope_20'] = float(np.round(np.polyfit(range(20), closes[-20:], 1)[0], 6)) if len(closes) >= 20 else None
        result['trend_slope_50'] = float(np.round(np.polyfit(range(min(50, len(closes))), closes[-min(50, len(closes)):], 1)[0], 6)) if len(closes) >= 50 else None

        recent_high = np.max(highs[-20:])
        recent_low = np.min(lows[-20:])
        result['range_20d'] = float(np.round(recent_high - recent_low, 2))
        result['range_expansion'] = float(np.round(
            (np.max(highs[-5:]) - np.min(lows[-5:])) / (np.max(highs[-10:-5]) - np.min(lows[-10:-5]) + 1e-10) - 1, 4))

        current = closes[-1]
        supports = []
        resistances = []
        for i in range(len(closes) - 30, len(closes)):
            if i < 2 or i >= len(closes) - 2:
                continue
            if highs[i] == max(highs[i-2:i+3]):
                resistances.append(highs[i])
            if lows[i] == min(lows[i-2:i+3]):
                supports.append(lows[i])

        result['nearest_support'] = float(np.round(max([s for s in supports if s < current] + [current * 0.9]), 2)) if supports else float(np.round(current * 0.95, 2))
        result['nearest_resistance'] = float(np.round(min([r for r in resistances if r > current] + [current * 1.1]), 2)) if resistances else float(np.round(current * 1.05, 2))
        result['distance_to_support_pct'] = float(np.round((current - result['nearest_support']) / current * 100, 2))
        result['distance_to_resistance_pct'] = float(np.round((result['nearest_resistance'] - current) / current * 100, 2))

        ema_20 = pd.Series(closes).ewm(span=20).mean().values
        ema_50 = pd.Series(closes).ewm(span=50).mean().values if len(closes) >= 50 else None
        result['above_ema_20'] = bool(closes[-1] > ema_20[-1])
        result['ema_20_slope'] = float(np.round((ema_20[-1] - ema_20[-5]) / ema_20[-5] * 100, 4)) if len(ema_20) >= 5 else None
        if ema_50 is not None:
            result['above_ema_50'] = bool(closes[-1] > ema_50[-1])
            result['ema_cross'] = "bullish" if ema_20[-1] > ema_50[-1] and ema_20[-2] <= ema_50[-2] else ("bearish" if ema_20[-1] < ema_50[-1] and ema_20[-2] >= ema_50[-2] else "none")

        result['breakout_20d_high'] = bool(closes[-1] > np.max(closes[-21:-1]))
        result['breakdown_20d_low'] = bool(closes[-1] < np.min(closes[-21:-1]))

        avg_vol = np.mean(volumes[-20:]) if len(volumes) >= 20 else np.mean(volumes)
        result['volume_spike'] = float(np.round(volumes[-1] / (avg_vol + 1e-10), 2)) if len(volumes) >= 1 else None

        return result

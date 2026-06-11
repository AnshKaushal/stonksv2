import numpy as np
import pandas as pd

class GannIndicators:
    @staticmethod
    def compute(df):
        if df is None or df.empty or len(df) < 20:
            return {}

        result = {}
        closes = df['Close'].values
        highs = df['High'].values
        lows = df['Low'].values

        n = len(closes)
        start_price = closes[0] if closes[0] > 0 else 1
        end_price = closes[-1]
        total_change = end_price - start_price

        if total_change != 0:
            angle_deg = float(np.degrees(np.arctan(total_change / n)))
            result["gann_angle_deg"] = float(np.round(angle_deg, 2))

            angle_1x1 = 45.0
            angle_2x1 = 63.43
            angle_1x2 = 26.57

            if angle_deg > angle_1x1 * 0.9:
                result["gann_angle_type"] = "2x1_or_stronger"
            elif angle_deg > angle_1x2 * 0.9:
                result["gann_angle_type"] = "1x1"
            elif angle_deg > 0:
                result["gann_angle_type"] = "1x2_or_weaker"
            elif angle_deg < 0:
                result["gann_angle_type"] = "declining"
            else:
                result["gann_angle_type"] = "flat"
        else:
            result["gann_angle_deg"] = 0
            result["gann_angle_type"] = "flat"

        pivots = []
        for i in range(2, n - 2):
            if highs[i] == max(highs[i-2:i+3]):
                pivots.append({"type": "high", "price": float(highs[i]), "index": i})
            if lows[i] == min(lows[i-2:i+3]):
                pivots.append({"type": "low", "price": float(lows[i]), "index": i})

        result["pivot_count"] = len(pivots)

        if len(pivots) >= 4:
            pivot_dates = [p["index"] for p in pivots]
            intervals = np.diff(pivot_dates)
            result["time_cycle"] = int(np.round(np.mean(intervals))) if len(intervals) > 0 else None
            result["time_cycle_std"] = float(np.round(np.std(intervals), 1)) if len(intervals) > 0 else None
        else:
            result["time_cycle"] = None
            result["time_cycle_std"] = None

        if result["time_cycle"] and result["time_cycle"] > 0:
            bars_since_last_pivot = n - pivots[-1]["index"] if pivots else 0
            bars_to_next_cycle = result["time_cycle"] - bars_since_last_pivot
            result["bars_to_next_cycle"] = bars_to_next_cycle
        else:
            result["bars_to_next_cycle"] = None

        price_levels = []
        base = closes[0]
        if base > 0:
            for angle in [45, 63.43, 26.57, 71.57, 18.43]:
                step = base * np.tan(np.radians(angle)) * 0.01
                for mult in range(1, 5):
                    price_levels.append(base + step * mult)
                    price_levels.append(base - step * mult)

        current = closes[-1]
        nearby = [p for p in price_levels if abs(p - current) / current < 0.05]
        result["nearby_gann_levels"] = [float(np.round(p, 2)) for p in sorted(set(nearby))[:5]] if nearby else []

        return result

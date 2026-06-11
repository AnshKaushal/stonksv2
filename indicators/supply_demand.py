import numpy as np
import pandas as pd

class SupplyDemandIndicators:
    @staticmethod
    def compute(df):
        if df is None or df.empty or len(df) < 20:
            return {}

        result = {}
        closes = df['Close'].values
        highs = df['High'].values
        lows = df['Low'].values
        volumes = df['Volume'].values if 'Volume' in df.columns else np.ones_like(closes)

        zones = []
        window = 5
        for i in range(0, len(df) - window, window):
            seg_high = np.max(highs[i:i + window])
            seg_low = np.min(lows[i:i + window])
            seg_vol = np.mean(volumes[i:i + window])
            seg_close = closes[i + window - 1]
            zones.append({
                "high": float(seg_high),
                "low": float(seg_low),
                "avg_volume": float(seg_vol),
                "close": float(seg_close),
                "is_up": bool(seg_close > closes[i] if i > 0 else True),
            })

        vol_profile = sorted(zones, key=lambda z: z["avg_volume"], reverse=True)
        high_vol_zones = vol_profile[:min(5, len(vol_profile))]

        current_price = closes[-1]
        demand_zones = []
        supply_zones = []

        for z in high_vol_zones:
            if z["is_up"]:
                supply_zones.append({
                    "zone_high": z["high"],
                    "zone_low": z["low"],
                    "strength": "high_volume",
                    "volume": z["avg_volume"],
                })
            else:
                demand_zones.append({
                    "zone_high": z["high"],
                    "zone_low": z["low"],
                    "strength": "high_volume",
                    "volume": z["avg_volume"],
                })

        result["demand_zones"] = demand_zones[:3]
        result["supply_zones"] = supply_zones[:3]

        nearest_demand = None
        nearest_supply = None
        for z in demand_zones:
            if z["zone_low"] < current_price:
                if nearest_demand is None or z["zone_low"] > nearest_demand["zone_low"]:
                    nearest_demand = z
        for z in supply_zones:
            if z["zone_high"] > current_price:
                if nearest_supply is None or z["zone_high"] < nearest_supply["zone_high"]:
                    nearest_supply = z

        result["nearest_demand_zone"] = nearest_demand
        result["nearest_supply_zone"] = nearest_supply

        if len(closes) >= 14:
            diff = np.diff(closes)
            volume_direction = np.where(diff > 0, volumes[1:], np.where(diff < 0, -volumes[1:], 0))
            cvd = np.cumsum(volume_direction)
            result["cvd"] = float(np.round(cvd[-1], 2))
            result["cvd_trend"] = "rising" if len(cvd) >= 5 and cvd[-1] > cvd[-5] else ("falling" if len(cvd) >= 5 and cvd[-1] < cvd[-5] else "flat")

            buy_vol = np.sum(volumes[-5:][diff[-5:] > 0]) if len(diff) >= 5 else 0
            sell_vol = np.sum(volumes[-5:][diff[-5:] < 0]) if len(diff) >= 5 else 0
            result["buy_sell_ratio_5d"] = float(np.round((buy_vol + 1) / (sell_vol + 1), 2))
            result["absorption_ratio"] = float(np.round(
                np.sum(volumes[-5:]) / (np.sum(volumes[-20:]) + 1e-10), 4)) if len(volumes) >= 20 else 1.0

        return result

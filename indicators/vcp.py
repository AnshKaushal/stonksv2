import numpy as np
import pandas as pd

class VCPIndicators:
    @staticmethod
    def compute(df):
        if df is None or df.empty or len(df) < 30:
            return {}

        result = {}
        highs = df['High'].values
        lows = df['Low'].values
        closes = df['Close'].values
        volumes = df['Volume'].values if 'Volume' in df.columns else np.ones_like(closes)

        contractions = []
        window = 5
        for i in range(window, len(df), window):
            if i >= len(highs):
                break
            segment_high = np.max(highs[i - window:i])
            segment_low = np.min(lows[i - window:i])
            width = segment_high - segment_low
            avg_vol = np.mean(volumes[i - window:i]) if len(volumes) >= window else np.mean(volumes)
            contractions.append({
                "width": float(width),
                "avg_volume": float(avg_vol),
                "end_index": i,
            })

        result["contraction_count"] = len(contractions)

        if len(contractions) >= 2:
            widths = [c["width"] for c in contractions[-5:]]
            result["width_reduction_pct"] = float(np.round(
                (widths[-1] - widths[0]) / (widths[0] + 1e-10) * 100, 2))

            vols = [c["avg_volume"] for c in contractions[-5:]]
            result["volume_contraction_pct"] = float(np.round(
                (vols[-1] - vols[0]) / (vols[0] + 1e-10) * 100, 2)) if vols[0] > 0 else 0
        else:
            result["width_reduction_pct"] = 0
            result["volume_contraction_pct"] = 0

        widths = np.array([c["width"] for c in contractions]) if contractions else np.array([1])
        result["volatility_compression_ratio"] = float(np.round(
            np.std(widths[-3:]) / (np.std(widths) + 1e-10), 4)) if len(widths) >= 3 else 1.0

        last_5 = closes[-5:] if len(closes) >= 5 else closes
        last_20 = closes[-20:] if len(closes) >= 20 else closes
        result["tightness_ratio"] = float(np.round(
            (np.std(last_5) / np.mean(last_5)) / (np.std(last_20) / np.mean(last_20) + 1e-10), 4))

        if len(contractions) >= 2:
            last_width = contractions[-1]["width"]
            first_width = contractions[-min(3, len(contractions))]["width"]
            result["vcp_stage"] = "late" if last_width < first_width * 0.5 else ("mid" if last_width < first_width * 0.8 else "early")
        else:
            result["vcp_stage"] = "none"

        recent_high = np.max(highs[-10:]) if len(highs) >= 10 else np.max(highs)
        result["pivot_distance_pct"] = float(np.round(
            (recent_high - closes[-1]) / recent_high * 100, 2))

        return result

import pandas as pd
import numpy as np

class StandardIndicators:
    @staticmethod
    def compute(df):
        if df is None or df.empty or len(df) < 50:
            return {}

        result = {}
        closes = df['Close'].values
        highs = df['High'].values
        lows = df['Low'].values
        volumes = df['Volume'].values if 'Volume' in df.columns else np.ones_like(closes)
        opens = df['Open'].values

        series = pd.Series(closes, name='close')

        diff = np.diff(closes)
        gains = np.where(diff > 0, diff, 0)
        losses = np.where(diff < 0, -diff, 0)
        avg_gain = np.mean(gains[-14:]) if len(gains) >= 14 else np.mean(gains)
        avg_loss = np.mean(losses[-14:]) if len(losses) >= 14 else np.mean(losses)
        if avg_loss == 0:
            rsi = 100.0
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        result["rsi_14"] = float(np.round(rsi, 2))

        ema_12 = pd.Series(closes).ewm(span=12).mean().values
        ema_26 = pd.Series(closes).ewm(span=26).mean().values if len(closes) >= 26 else None
        if ema_26 is not None:
            macd_line = ema_12 - ema_26
            signal_line = pd.Series(macd_line).ewm(span=9).mean().values
            histogram = macd_line - signal_line
            result["macd_line"] = float(np.round(macd_line[-1], 4))
            result["macd_signal"] = float(np.round(signal_line[-1], 4))
            result["macd_histogram"] = float(np.round(histogram[-1], 4))
            result["macd_cross"] = "bullish" if macd_line[-1] > signal_line[-1] and macd_line[-2] <= signal_line[-2] else ("bearish" if macd_line[-1] < signal_line[-1] and macd_line[-2] >= signal_line[-2] else "none")
            result["macd_histogram_turn"] = "bullish" if len(histogram) >= 2 and histogram[-1] > histogram[-2] and histogram[-2] <= histogram[-3] else ("bearish" if len(histogram) >= 2 and histogram[-1] < histogram[-2] and histogram[-2] >= histogram[-3] else "none")

        ema_9 = pd.Series(closes).ewm(span=9).mean().values
        ema_20 = pd.Series(closes).ewm(span=20).mean().values
        ema_50 = pd.Series(closes).ewm(span=50).mean().values if len(closes) >= 50 else None
        ema_200 = pd.Series(closes).ewm(span=200).mean().values if len(closes) >= 200 else None

        result["ema_9"] = float(np.round(ema_9[-1], 2))
        result["ema_20"] = float(np.round(ema_20[-1], 2))
        if ema_50 is not None:
            result["ema_50"] = float(np.round(ema_50[-1], 2))
        if ema_200 is not None:
            result["ema_200"] = float(np.round(ema_200[-1], 2))

        result["ema_9_20_cross"] = "bullish" if ema_9[-1] > ema_20[-1] and ema_9[-2] <= ema_20[-2] else ("bearish" if ema_9[-1] < ema_20[-1] and ema_9[-2] >= ema_20[-2] else "none")

        sma_20 = pd.Series(closes).rolling(20).mean().values
        sma_50 = pd.Series(closes).rolling(50).mean().values if len(closes) >= 50 else None
        sma_200 = pd.Series(closes).rolling(200).mean().values if len(closes) >= 200 else None

        result["sma_20"] = float(np.round(sma_20[-1], 2))
        if sma_50 is not None:
            result["sma_50"] = float(np.round(sma_50[-1], 2))
            result["above_sma_50"] = bool(closes[-1] > sma_50[-1])
        if sma_200 is not None:
            result["sma_200"] = float(np.round(sma_200[-1], 2))
            result["above_sma_200"] = bool(closes[-1] > sma_200[-1])

        bb_mid = sma_20
        bb_std = pd.Series(closes).rolling(20).std().values
        bb_upper = bb_mid + 2 * bb_std
        bb_lower = bb_mid - 2 * bb_std
        result["bb_upper"] = float(np.round(bb_upper[-1], 2))
        result["bb_middle"] = float(np.round(bb_mid[-1], 2))
        result["bb_lower"] = float(np.round(bb_lower[-1], 2))
        result["bb_width"] = float(np.round((bb_upper[-1] - bb_lower[-1]) / bb_mid[-1] * 100, 2))
        result["bb_position"] = float(np.round((closes[-1] - bb_lower[-1]) / (bb_upper[-1] - bb_lower[-1] + 1e-10) * 100, 2))

        obv = np.cumsum(np.where(diff > 0, volumes[1:], np.where(diff < 0, -volumes[1:], 0)))
        result["obv_trend"] = "rising" if len(obv) >= 5 and obv[-1] > obv[-5] else ("falling" if len(obv) >= 5 and obv[-1] < obv[-5] else "flat")
        result["obv_divergence"] = "bullish" if closes[-1] < closes[-5] and obv[-1] > obv[-5] else ("bearish" if closes[-1] > closes[-5] and obv[-1] < obv[-5] else "none")

        if len(closes) >= 10:
            tenkan_sen = (max(highs[-9:]) + min(lows[-9:])) / 2
            kijun_sen = (max(highs[-26:]) + min(lows[-26:])) / 2 if len(highs) >= 26 else (max(highs) + min(lows)) / 2
            senkou_a = (tenkan_sen + kijun_sen) / 2
            result["ichimoku_tenkan"] = float(np.round(tenkan_sen, 2))
            result["ichimoku_kijun"] = float(np.round(kijun_sen, 2))
            result["ichimoku_senkou_a"] = float(np.round(senkou_a, 2))
            result["ichimoku_signal"] = "bullish" if tenkan_sen > kijun_sen else "bearish"

        atr_period = 14
        tr = np.maximum(highs[1:] - lows[1:],
                        np.maximum(abs(highs[1:] - closes[:-1]),
                                   abs(lows[1:] - closes[:-1])))
        atr = np.mean(tr[-atr_period:]) if len(tr) >= atr_period else np.mean(tr)
        result["atr_14"] = float(np.round(atr, 2))

        return result

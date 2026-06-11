import numpy as np

class CandlestickPatterns:
    @staticmethod
    def detect_pattern(open_p, high, low, close, prev_open, prev_high, prev_low, prev_close):
        body = abs(close - open_p)
        prev_body = abs(prev_close - prev_open)
        total_range = high - low
        prev_total_range = prev_high - prev_low
        upper_wick = high - max(open_p, close)
        lower_wick = min(open_p, close) - low
        prev_upper_wick = prev_high - max(prev_open, prev_close)
        prev_lower_wick = min(prev_open, prev_close) - prev_low

        patterns = []

        if total_range == 0 or prev_total_range == 0:
            return []

        if body > total_range * 0.7 and upper_wick < body * 0.1 and lower_wick < body * 0.1:
            patterns.append({"pattern": "marubozu", "direction": "bullish" if close > open_p else "bearish", "strength": "strong"})

        if body < total_range * 0.3:
            patterns.append({"pattern": "doji", "direction": "neutral", "strength": "weak"})

        if upper_wick > total_range * 0.6 and body < total_range * 0.3:
            patterns.append({"pattern": "shooting_star", "direction": "bearish", "strength": "moderate"})

        if lower_wick > total_range * 0.6 and body < total_range * 0.3:
            patterns.append({"pattern": "hammer", "direction": "bullish", "strength": "moderate"})

        if prev_body > prev_total_range * 0.5 and body > total_range * 0.5:
            if close > prev_high and open_p < prev_low:
                patterns.append({"pattern": "engulfing", "direction": "bullish", "strength": "strong"})
            elif close < prev_low and open_p > prev_high:
                patterns.append({"pattern": "engulfing", "direction": "bearish", "strength": "strong"})

        if prev_close < prev_open and close > open_p:
            if close > (prev_high + prev_low) / 2 and open_p < (prev_high + prev_low) / 2:
                patterns.append({"pattern": "morning_star", "direction": "bullish", "strength": "strong"})

        if prev_close > prev_open and close < open_p:
            if close < (prev_high + prev_low) / 2 and open_p > (prev_high + prev_low) / 2:
                patterns.append({"pattern": "evening_star", "direction": "bearish", "strength": "strong"})

        if body < prev_body * 0.5 and total_range < prev_total_range * 0.7:
            patterns.append({"pattern": "inside_bar", "direction": "neutral", "strength": "moderate"})

        if prev_close > open_p and close > open_p and close > prev_high:
            patterns.append({"pattern": "bullish_breakaway", "direction": "bullish", "strength": "moderate"})

        if prev_close < open_p and close < open_p and close < prev_low:
            patterns.append({"pattern": "bearish_breakaway", "direction": "bearish", "strength": "moderate"})

        return patterns

    @staticmethod
    def compute(df):
        if df is None or df.empty or len(df) < 3:
            return {}

        result = {}
        patterns_found = []

        for i in range(2, len(df)):
            p = CandlestickPatterns.detect_pattern(
                df['Open'].iloc[i], df['High'].iloc[i], df['Low'].iloc[i], df['Close'].iloc[i],
                df['Open'].iloc[i-1], df['High'].iloc[i-1], df['Low'].iloc[i-1], df['Close'].iloc[i-1],
            )
            if p:
                patterns_found.append({
                    "date": str(df.index[i].date()) if hasattr(df.index[i], 'date') else str(df.index[i]),
                    "patterns": p,
                })

        last_5 = [p for p in patterns_found if p.get("date") and (
            len(patterns_found) < 5 or p == patterns_found[-1] or p == patterns_found[-2])]

        last_5 = patterns_found[-5:] if len(patterns_found) >= 5 else patterns_found

        result["patterns_found"] = last_5
        result["total_patterns"] = len(patterns_found)

        bullish_count = sum(1 for p in patterns_found for pat in p["patterns"] if pat["direction"] == "bullish")
        bearish_count = sum(1 for p in patterns_found for pat in p["patterns"] if pat["direction"] == "bearish")
        result["bullish_patterns"] = bullish_count
        result["bearish_patterns"] = bearish_count
        result["bias"] = "bullish" if bullish_count > bearish_count else ("bearish" if bearish_count > bullish_count else "neutral")

        current_idx = len(df) - 1
        if current_idx >= 1:
            last = CandlestickPatterns.detect_pattern(
                df['Open'].iloc[current_idx], df['High'].iloc[current_idx],
                df['Low'].iloc[current_idx], df['Close'].iloc[current_idx],
                df['Open'].iloc[current_idx - 1], df['High'].iloc[current_idx - 1],
                df['Low'].iloc[current_idx - 1], df['Close'].iloc[current_idx - 1],
            )
            result["last_candle_pattern"] = last

        return result

import numpy as np
from config import SCORE_TOP_N

class OpportunityScorer:
    def __init__(self, top_n=SCORE_TOP_N):
        self.top_n = top_n

    def _score_indicators(self, snapshot):
        tf1d = snapshot.get("timeframes", {}).get("1d", {})
        std = tf1d.get("standard", {})
        pa = tf1d.get("price_action", {})
        vcp = tf1d.get("vcp", {})
        cs = tf1d.get("candlestick", {})
        smc = tf1d.get("smc", {})
        sd = tf1d.get("supply_demand", {})

        score = 0.0
        details = []

        # RSI: oversold (<35) or recovering (35-45) is bullish for bounce
        rsi = std.get("rsi_14")
        if rsi is not None:
            if rsi < 30:
                score += 15; details.append("RSI deeply oversold")
            elif rsi < 35:
                score += 12; details.append("RSI oversold")
            elif rsi < 45:
                score += 8; details.append("RSI recovering")
            elif 45 <= rsi <= 55:
                score += 5; details.append("RSI neutral")
            elif rsi > 70:
                score -= 5; details.append("RSI overbought")
            else:
                score += 2

        # MACD cross
        macd = std.get("macd_cross", "none")
        if macd == "bullish":
            score += 12; details.append("MACD bullish cross")
        elif macd == "bearish":
            score -= 8; details.append("MACD bearish cross")

        # MACD histogram turn
        hist_turn = std.get("macd_histogram_turn", "none")
        if hist_turn == "bullish":
            score += 6; details.append("MACD histogram turning up")
        elif hist_turn == "bearish":
            score -= 4

        # EMA position
        above_20 = pa.get("above_ema_20", False)
        above_50 = pa.get("above_ema_50", False)
        if above_20 and above_50:
            score += 10; details.append("Above both EMAs")
        elif above_20:
            score += 5; details.append("Above EMA20, below EMA50")
        elif above_50:
            score += 3
        else:
            score -= 3; details.append("Below both EMAs")

        # EMA cross
        ema_cross = pa.get("ema_cross", "none")
        if ema_cross == "golden_cross":
            score += 10; details.append("Golden cross (EMA20 > EMA50)")
        elif ema_cross == "death_cross":
            score -= 6

        # Trend slopes
        slope20 = pa.get("trend_slope_20", 0)
        slope50 = pa.get("trend_slope_50", 0)
        if slope20 > 0 and slope50 > 0:
            score += 8; details.append("Both trend slopes positive")
        elif slope20 > 0:
            score += 3
        elif slope20 < -1:
            score -= 3

        # Volume spike
        vol = pa.get("volume_spike", 0)
        if vol > 1.5:
            score += 6; details.append("Volume spike")
        elif vol > 1:
            score += 3

        # Breakout/breakdown
        if pa.get("breakout_20d_high"):
            score += 8; details.append("20d high breakout")
        if pa.get("breakdown_20d_low"):
            score -= 6; details.append("20d low breakdown")

        # Support proximity (near support = good risk/reward)
        dist_support = pa.get("distance_to_support_pct", 100)
        dist_resist = pa.get("distance_to_resistance_pct", 100)
        if dist_support is not None and dist_support < 3:
            score += 7; details.append("Near support level")
        if dist_resist is not None and dist_resist > 5:
            score += 4; details.append("Room to resistance")
        elif dist_resist is not None and dist_resist < 2:
            score -= 4

        # VCP stage
        vcp_stage = vcp.get("vcp_stage", "")
        if vcp_stage == "late":
            score += 12; details.append("VCP late stage — tightening for breakout")
        elif vcp_stage == "early":
            score += 6; details.append("VCP early stage")
        elif vcp_stage == "failed":
            score -= 8

        # VCP metrics
        tightness = vcp.get("tightness_ratio", 1)
        if tightness is not None and tightness < 0.5:
            score += 5; details.append("Tight price action")

        # Candlestick bias
        cs_bias = cs.get("bias", "neutral")
        if cs_bias == "bullish":
            score += 8; details.append("Bullish candlestick bias")
        elif cs_bias == "bearish":
            score -= 5
        bullish_pats = cs.get("bullish_patterns", 0)
        bearish_pats = cs.get("bearish_patterns", 0)
        pat_diff = bullish_pats - bearish_pats
        if pat_diff > 3:
            score += 4

        # OBV trend
        obv = std.get("obv_trend", "")
        if obv == "rising":
            score += 7; details.append("OBV rising — accumulation")
        elif obv == "falling":
            score -= 4

        # SMC: liquidity sweep low = bullish reversal signal
        if smc.get("swept_low"):
            score += 7; details.append("Liquidity sweep low")
        if smc.get("swept_high"):
            score -= 3
        order_blocks = smc.get("order_blocks", [])
        if order_blocks:
            bullish_obs = sum(1 for ob in order_blocks if ob.get("type") == "bullish_ob")
            if bullish_obs >= 2:
                score += 5; details.append("Multiple bullish order blocks")

        # Supply & Demand
        bs_ratio = sd.get("buy_sell_ratio_5d", 1)
        if bs_ratio is not None and bs_ratio > 1.3:
            score += 5; details.append("Strong buying pressure")
        elif bs_ratio is not None and bs_ratio < 0.7:
            score -= 3

        cvd_trend = sd.get("cvd_trend", "")
        if cvd_trend == "rising":
            score += 4
        elif cvd_trend == "falling":
            score -= 3

        # Gann
        gann = tf1d.get("gann", {})
        gann_angle = gann.get("gann_angle_type", "")
        if gann_angle == "advancing":
            score += 4
        elif gann_angle == "declining":
            score -= 2

        return score, details

    def score_opportunities(self, indicators_data, current_drawdowns):
        scored = []

        for key, snapshot in indicators_data.items():
            symbol = snapshot["symbol"]
            move = snapshot.get("move", {})
            dd_info = current_drawdowns.get(symbol)

            indicator_score, details = self._score_indicators(snapshot)

            # Bonus for historical return
            hist_return = move.get("return_pct", 0)
            if hist_return > 25:
                indicator_score += 5
            elif hist_return > 20:
                indicator_score += 3

            # Penalize stocks that are too close to ATH (little upside)
            dd_pct = dd_info["drawdown_pct"] if dd_info else 0
            if dd_pct < 5:
                indicator_score -= 10
            elif dd_pct < 10:
                indicator_score -= 5

            upside = min(dd_pct, min(hist_return, 50)) if hist_return > 0 else dd_pct
            target_price = (dd_info["current_price"] * (1 + upside / 100)) if dd_info else 0

            scored.append({
                "symbol": symbol,
                "current_price": dd_info["current_price"] if dd_info else 0,
                "all_time_high": dd_info["all_time_high"] if dd_info else 0,
                "drawdown_pct": round(dd_pct, 2) if dd_info else 0,
                "indicator_score": round(indicator_score, 1),
                "indicator_details": details,
                "historical_return": round(hist_return, 2),
                "historical_holding_days": move.get("holding_days", 0),
                "historical_entry": move.get("entry_date", ""),
                "target_return_estimate": round(upside, 2),
                "estimated_target_price": round(target_price, 2),
                "historical_indicator_profile": snapshot,
            })

        scored.sort(key=lambda x: x["indicator_score"], reverse=True)

        seen = set()
        deduped = []
        for opp in scored:
            if opp["symbol"] not in seen:
                seen.add(opp["symbol"])
                deduped.append(opp)
                if len(deduped) >= self.top_n:
                    break

        return deduped

import pandas as pd

from indicators import (
    calculate_rsi,
    calculate_ema,
    calculate_macd,
    calculate_atr,
    detect_candle_pattern,
    detect_liquidity_sweep,
    detect_order_block,
    get_volume_profile_level,
)


def run_simple_backtest(daily_df: pd.DataFrame) -> dict:
    if daily_df is None or daily_df.empty or len(daily_df) < 60:
        return {
            "total_trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": 0.0,
            "gross_profit": 0.0,
            "gross_loss": 0.0,
            "net_profit": 0.0,
            "profit_factor": 0.0,
            "avg_win": 0.0,
            "avg_loss": 0.0,
            "expectancy": 0.0,
            "max_drawdown": 0.0,
            "long_trades": 0,
            "short_trades": 0,
            "trades": [],
        }

    df = daily_df.copy()
    df = calculate_rsi(df)
    df = calculate_ema(df, 9, "ema_9")
    df = calculate_ema(df, 21, "ema_21")
    df = calculate_ema(df, 50, "ema_50")
    df = calculate_macd(df)

    trades = []
    equity_curve = []
    cumulative_pnl = 0.0

    wins = 0
    losses = 0
    long_trades = 0
    short_trades = 0

    gross_profit = 0.0
    gross_loss = 0.0

    # keep enough history for ATR / pattern / volume profile checks
    for i in range(60, len(df) - 5):
        row = df.iloc[i]
        future_rows = df.iloc[i + 1 : i + 6]
        hist_df = df.iloc[: i + 1].copy()

        latest_close = float(row["close"])
        rsi = float(row["rsi"]) if pd.notna(row["rsi"]) else 50.0
        ema_9 = float(row["ema_9"]) if pd.notna(row["ema_9"]) else latest_close
        ema_21 = float(row["ema_21"]) if pd.notna(row["ema_21"]) else latest_close
        ema_50 = float(row["ema_50"]) if pd.notna(row["ema_50"]) else latest_close
        macd = float(row["macd"]) if pd.notna(row["macd"]) else 0.0
        macd_signal = float(row["macd_signal"]) if pd.notna(row["macd_signal"]) else 0.0

        atr_value = calculate_atr(hist_df, period=14)
        if atr_value <= 0:
            continue

        candle_pattern = detect_candle_pattern(hist_df)
        liquidity_sweep = detect_liquidity_sweep(hist_df)
        order_block = detect_order_block(hist_df)
        volume_profile_level = get_volume_profile_level(hist_df)

        # trend filter
        if ema_9 > ema_21 > ema_50:
            trend = "uptrend"
        elif ema_9 < ema_21 < ema_50:
            trend = "downtrend"
        else:
            trend = "sideways"

        # avoid sideways chop
        vwap_proxy = ema_21
        if latest_close > 0:
            distance_from_proxy = abs(latest_close - vwap_proxy) / latest_close
            if distance_from_proxy < 0.002:
                continue

        long_score = 0
        short_score = 0
        reasons = []

        if trend == "uptrend":
            long_score += 15
            reasons.append("Trend up")
        elif trend == "downtrend":
            short_score += 15
            reasons.append("Trend down")
        else:
            continue

        if latest_close > ema_21:
            long_score += 10
            reasons.append("Price above EMA21")
        elif latest_close < ema_21:
            short_score += 10
            reasons.append("Price below EMA21")

        if rsi >= 62:
            long_score += 10
            reasons.append("Strong RSI bullish")
        elif rsi <= 38:
            short_score += 10
            reasons.append("Strong RSI bearish")

        if macd > macd_signal:
            long_score += 8
            reasons.append("MACD bullish")
        elif macd < macd_signal:
            short_score += 8
            reasons.append("MACD bearish")

        if candle_pattern in ["bullish_engulfing", "hammer"]:
            long_score += 8
            reasons.append(f"Bullish candle: {candle_pattern}")
        elif candle_pattern in ["bearish_engulfing", "shooting_star"]:
            short_score += 8
            reasons.append(f"Bearish candle: {candle_pattern}")

        if liquidity_sweep == "bullish_liquidity_sweep":
            long_score += 10
            reasons.append("Bullish liquidity sweep")
        elif liquidity_sweep == "bearish_liquidity_sweep":
            short_score += 10
            reasons.append("Bearish liquidity sweep")

        if order_block == "bullish_order_block":
            long_score += 8
            reasons.append("Bullish order block")
        elif order_block == "bearish_order_block":
            short_score += 8
            reasons.append("Bearish order block")

        if volume_profile_level > 0:
            if latest_close > volume_profile_level:
                long_score += 6
                reasons.append("Above volume profile POC")
            elif latest_close < volume_profile_level:
                short_score += 6
                reasons.append("Below volume profile POC")

        action = None
        entry = latest_close
        stop_loss = None
        target = None
        risk_per_share = None

        if long_score >= short_score and long_score >= 65:
            action = "LONG"
            long_trades += 1
            stop_loss = entry - (atr_value * 0.7)
            risk_per_share = entry - stop_loss
            target = entry + (risk_per_share * 2.0)

        elif short_score > long_score and short_score >= 65:
            action = "SHORT"
            short_trades += 1
            stop_loss = entry + (atr_value * 0.7)
            risk_per_share = stop_loss - entry
            target = entry - (risk_per_share * 2.0)

        if not action or risk_per_share is None or risk_per_share <= 0:
            continue

        result = "OPEN"
        pnl = 0.0
        exit_price = None
        exit_reason = None

        for _, future_row in future_rows.iterrows():
            high = float(future_row["high"])
            low = float(future_row["low"])
            close = float(future_row["close"])

            if action == "LONG":
                if low <= stop_loss:
                    result = "LOSS"
                    pnl = -risk_per_share
                    exit_price = stop_loss
                    exit_reason = "stop_loss"
                    losses += 1
                    gross_loss += abs(pnl)
                    break
                if high >= target:
                    result = "WIN"
                    pnl = risk_per_share * 2.0
                    exit_price = target
                    exit_reason = "target_hit"
                    wins += 1
                    gross_profit += pnl
                    break

            elif action == "SHORT":
                if high >= stop_loss:
                    result = "LOSS"
                    pnl = -risk_per_share
                    exit_price = stop_loss
                    exit_reason = "stop_loss"
                    losses += 1
                    gross_loss += abs(pnl)
                    break
                if low <= target:
                    result = "WIN"
                    pnl = risk_per_share * 2.0
                    exit_price = target
                    exit_reason = "target_hit"
                    wins += 1
                    gross_profit += pnl
                    break

            # optional time exit on final candle if neither SL/TP hit
            if close == float(future_rows.iloc[-1]["close"]):
                if action == "LONG":
                    pnl = close - entry
                else:
                    pnl = entry - close

                exit_price = close
                exit_reason = "time_exit"

                if pnl > 0:
                    result = "WIN"
                    wins += 1
                    gross_profit += pnl
                elif pnl < 0:
                    result = "LOSS"
                    losses += 1
                    gross_loss += abs(pnl)
                else:
                    result = "BREAKEVEN"
                break

        if result in ["WIN", "LOSS", "BREAKEVEN"]:
            cumulative_pnl += pnl
            equity_curve.append(cumulative_pnl)

            trades.append(
                {
                    "date": (
                        str(df.index[i].date())
                        if hasattr(df.index[i], "date")
                        else str(df.index[i])
                    ),
                    "action": action,
                    "entry": round(entry, 2),
                    "stop_loss": round(stop_loss, 2),
                    "target": round(target, 2),
                    "exit_price": (
                        round(exit_price, 2) if exit_price is not None else None
                    ),
                    "pnl": round(pnl, 2),
                    "result": result,
                    "exit_reason": exit_reason,
                    "long_score": int(long_score),
                    "short_score": int(short_score),
                    "candle_pattern": candle_pattern,
                    "liquidity_sweep": liquidity_sweep,
                    "order_block": order_block,
                    "volume_profile_level": round(volume_profile_level, 2),
                    "reasons": ", ".join(reasons[:5]),
                }
            )

    total_trades = len(trades)
    win_rate = (wins / total_trades * 100) if total_trades > 0 else 0.0
    net_profit = gross_profit - gross_loss
    profit_factor = (
        (gross_profit / gross_loss)
        if gross_loss > 0
        else (gross_profit if gross_profit > 0 else 0.0)
    )
    avg_win = (gross_profit / wins) if wins > 0 else 0.0
    avg_loss = (gross_loss / losses) if losses > 0 else 0.0
    expectancy = (net_profit / total_trades) if total_trades > 0 else 0.0

    max_drawdown = 0.0
    if equity_curve:
        peak = equity_curve[0]
        for value in equity_curve:
            if value > peak:
                peak = value
            drawdown = peak - value
            if drawdown > max_drawdown:
                max_drawdown = drawdown

    return {
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "win_rate": round(win_rate, 2),
        "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2),
        "net_profit": round(net_profit, 2),
        "profit_factor": round(profit_factor, 2),
        "avg_win": round(avg_win, 2),
        "avg_loss": round(avg_loss, 2),
        "expectancy": round(expectancy, 2),
        "max_drawdown": round(max_drawdown, 2),
        "long_trades": long_trades,
        "short_trades": short_trades,
        "trades": trades[-20:],
    }

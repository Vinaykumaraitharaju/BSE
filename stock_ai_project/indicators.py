import pandas as pd


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    df = df.copy()
    delta = df["close"].diff()

    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)

    avg_gain = gain.rolling(window=period, min_periods=period).mean()
    avg_loss = loss.rolling(window=period, min_periods=period).mean()

    rs = avg_gain / avg_loss.replace(0, pd.NA)
    df["rsi"] = 100 - (100 / (1 + rs))
    df["rsi"] = df["rsi"].fillna(50)
    return df


def calculate_ema(df: pd.DataFrame, span: int, col_name: str) -> pd.DataFrame:
    df = df.copy()
    df[col_name] = df["close"].ewm(span=span, adjust=False).mean()
    return df


def calculate_macd(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    ema_12 = df["close"].ewm(span=12, adjust=False).mean()
    ema_26 = df["close"].ewm(span=26, adjust=False).mean()

    df["macd"] = ema_12 - ema_26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    df["macd_histogram"] = df["macd"] - df["macd_signal"]
    return df


def calculate_vwap(intraday_df: pd.DataFrame) -> pd.DataFrame:
    df = intraday_df.copy()

    if df.empty:
        df["vwap"] = pd.Series(dtype=float)
        return df

    typical_price = (df["high"] + df["low"] + df["close"]) / 3
    cumulative_tp_vol = (typical_price * df["volume"]).cumsum()
    cumulative_vol = df["volume"].cumsum().replace(0, pd.NA)

    df["vwap"] = cumulative_tp_vol / cumulative_vol
    df["vwap"] = df["vwap"].ffill().bfill()
    return df


def calculate_atr(daily_df: pd.DataFrame, period: int = 14) -> float:
    df = daily_df.copy()

    if len(df) < period:
        return 0.0

    df["high_low"] = df["high"] - df["low"]
    df["high_close"] = (df["high"] - df["close"].shift()).abs()
    df["low_close"] = (df["low"] - df["close"].shift()).abs()

    df["true_range"] = df[["high_low", "high_close", "low_close"]].max(axis=1)
    atr = df["true_range"].rolling(window=period, min_periods=period).mean().iloc[-1]

    if pd.isna(atr):
        return 0.0
    return float(atr)


def get_52_week_high_low(daily_df: pd.DataFrame) -> tuple:
    if daily_df.empty:
        return 0.0, 0.0

    df = daily_df.tail(252).copy()
    return float(df["high"].max()), float(df["low"].min())


def get_support_resistance(daily_df: pd.DataFrame, lookback: int = 20) -> tuple:
    if daily_df.empty:
        return 0.0, 0.0

    recent = daily_df.tail(lookback)
    return float(recent["low"].min()), float(recent["high"].max())


def get_today_high_low(intraday_df: pd.DataFrame) -> tuple:
    if intraday_df.empty:
        return 0.0, 0.0

    return float(intraday_df["high"].max()), float(intraday_df["low"].min())


def get_intraday_average_volume(intraday_df: pd.DataFrame) -> float:
    if intraday_df.empty or "volume" not in intraday_df.columns:
        return 0.0

    valid_intraday = intraday_df[intraday_df["volume"] > 0].copy()
    if valid_intraday.empty:
        return 0.0
    return float(valid_intraday["volume"].mean())


def get_relative_volume(current_volume: float, average_volume: float) -> float:
    if average_volume <= 0:
        return 0.0
    return float(current_volume / average_volume)


def detect_gap(daily_df: pd.DataFrame) -> tuple:
    if len(daily_df) < 2:
        return "no_gap", 0.0

    today_open = float(daily_df["open"].iloc[-1])
    yesterday_close = float(daily_df["close"].iloc[-2])

    if yesterday_close == 0:
        return "no_gap", 0.0

    gap_percent = ((today_open - yesterday_close) / yesterday_close) * 100

    if gap_percent > 1.5:
        return "gap_up", round(gap_percent, 2)
    if gap_percent < -1.5:
        return "gap_down", round(gap_percent, 2)
    return "no_gap", round(gap_percent, 2)


def get_opening_range(intraday_df: pd.DataFrame, candles: int = 6) -> tuple:
    if intraday_df.empty or len(intraday_df) < candles:
        return None, None

    opening_data = intraday_df.iloc[:candles]
    orb_high = float(opening_data["high"].max())
    orb_low = float(opening_data["low"].min())
    return orb_high, orb_low


def detect_breakout(
    latest_close: float,
    resistance: float,
    support: float,
    orb_high,
    orb_low,
) -> str:
    if orb_high is not None and latest_close >= orb_high:
        return "orb_breakout_up"
    if orb_low is not None and latest_close <= orb_low:
        return "orb_breakdown"

    if resistance > 0 and latest_close > resistance:
        return "daily_breakout_up"
    if support > 0 and latest_close < support:
        return "daily_breakdown"

    return "no_breakout"


def detect_candle_pattern(daily_df: pd.DataFrame) -> str:
    if len(daily_df) < 2:
        return "unknown"

    cur = daily_df.iloc[-1]
    prev = daily_df.iloc[-2]

    open_ = float(cur["open"])
    high = float(cur["high"])
    low = float(cur["low"])
    close = float(cur["close"])

    prev_open = float(prev["open"])
    prev_close = float(prev["close"])

    body = abs(close - open_)
    candle_range = high - low

    if candle_range == 0:
        return "unknown"

    upper_shadow = high - max(open_, close)
    lower_shadow = min(open_, close) - low

    if body / candle_range < 0.1:
        return "doji"

    if lower_shadow > body * 2 and upper_shadow < body:
        return "hammer"

    if upper_shadow > body * 2 and lower_shadow < body:
        return "shooting_star"

    bullish_engulfing = (
        close > open_
        and prev_close < prev_open
        and close > prev_open
        and open_ < prev_close
    )
    bearish_engulfing = (
        close < open_
        and prev_close > prev_open
        and close < prev_open
        and open_ > prev_close
    )

    if bullish_engulfing:
        return "bullish_engulfing"
    if bearish_engulfing:
        return "bearish_engulfing"

    return "none"


def detect_liquidity_sweep(daily_df: pd.DataFrame, lookback: int = 5) -> str:
    if len(daily_df) < lookback + 1:
        return "none"

    latest = daily_df.iloc[-1]
    recent = daily_df.iloc[-(lookback + 1) : -1]

    previous_high = float(recent["high"].max())
    previous_low = float(recent["low"].min())

    if float(latest["high"]) > previous_high and float(latest["close"]) < previous_high:
        return "bearish_liquidity_sweep"

    if float(latest["low"]) < previous_low and float(latest["close"]) > previous_low:
        return "bullish_liquidity_sweep"

    return "none"


def detect_order_block(daily_df: pd.DataFrame) -> str:
    if len(daily_df) < 3:
        return "none"

    last = daily_df.iloc[-1]
    prev = daily_df.iloc[-2]

    if float(prev["close"]) < float(prev["open"]) and float(last["close"]) > float(
        prev["high"]
    ):
        return "bullish_order_block"

    if float(prev["close"]) > float(prev["open"]) and float(last["close"]) < float(
        prev["low"]
    ):
        return "bearish_order_block"

    return "none"


def get_volume_profile_level(daily_df: pd.DataFrame) -> float:
    if daily_df.empty or "volume" not in daily_df.columns:
        return 0.0

    df = daily_df.tail(50).copy()
    if df.empty:
        return 0.0

    price_volume = {}

    for _, row in df.iterrows():
        price = round(float(row["close"]), 2)
        volume = float(row["volume"])
        price_volume[price] = price_volume.get(price, 0.0) + volume

    if not price_volume:
        return 0.0

    poc = max(price_volume, key=price_volume.get)
    return float(poc)


def get_short_trend(daily_df: pd.DataFrame) -> str:
    if daily_df.empty or len(daily_df) < 21:
        return "unknown"

    df = daily_df.copy()
    df["ema_9"] = df["close"].ewm(span=9, adjust=False).mean()
    df["ema_21"] = df["close"].ewm(span=21, adjust=False).mean()
    df["ema_50"] = df["close"].ewm(span=50, adjust=False).mean()

    latest = df.iloc[-1]

    if (
        pd.isna(latest["ema_9"])
        or pd.isna(latest["ema_21"])
        or pd.isna(latest["ema_50"])
    ):
        return "unknown"

    ema_9 = float(latest["ema_9"])
    ema_21 = float(latest["ema_21"])
    ema_50 = float(latest["ema_50"])

    if ema_9 > ema_21 > ema_50:
        return "uptrend"
    if ema_9 < ema_21 < ema_50:
        return "downtrend"
    return "sideways"


def get_delivery_percentage(symbol: str):
    return None


def build_risk_engine(
    latest_close: float,
    bias: str,
    day_high: float,
    day_low: float,
    atr_value: float,
    capital: float,
    risk_per_trade_pct: float,
) -> dict:
    no_trade = {
        "entry": None,
        "stop_loss": None,
        "target_1": None,
        "target_2": None,
        "risk_reward_ratio_t1": None,
        "risk_reward_ratio_t2": None,
        "position_size": 0,
        "max_capital_risk": 0,
    }

    if bias == "neutral":
        return no_trade

    entry = latest_close
    risk_amount = capital * (risk_per_trade_pct / 100.0)
    atr_buffer = atr_value * 0.7 if atr_value > 0 else latest_close * 0.005

    if bias == "bullish":
        reference_low = day_low if day_low > 0 else entry - atr_buffer
        stop_loss = max(reference_low, entry - atr_buffer)
        per_share_risk = entry - stop_loss
        if per_share_risk <= 0:
            return no_trade

        target_1 = entry + (per_share_risk * 1.5)
        target_2 = entry + (per_share_risk * 2.0)

    elif bias == "bearish":
        reference_high = day_high if day_high > 0 else entry + atr_buffer
        stop_loss = min(reference_high, entry + atr_buffer)
        per_share_risk = stop_loss - entry
        if per_share_risk <= 0:
            return no_trade

        target_1 = entry - (per_share_risk * 1.5)
        target_2 = entry - (per_share_risk * 2.0)

    else:
        return no_trade

    position_size = int(risk_amount // per_share_risk) if per_share_risk > 0 else 0

    return {
        "entry": round(entry, 2),
        "stop_loss": round(stop_loss, 2),
        "target_1": round(target_1, 2),
        "target_2": round(target_2, 2),
        "risk_reward_ratio_t1": "1:1.5",
        "risk_reward_ratio_t2": "1:2.0",
        "position_size": int(position_size),
        "max_capital_risk": round(risk_amount, 2),
    }


def score_trade_setup(
    latest_close: float,
    rsi: float,
    trend: str,
    latest_vwap: float,
    relative_volume: float,
    gap_type: str,
    breakout_type: str,
    candle_pattern: str,
    liquidity_sweep: str,
    order_block: str,
    volume_profile_level: float,
    macd: float,
    macd_signal: float,
    index_trend: str,
    sector_trend: str,
    breadth_label: str,
) -> dict:
    long_score = 0
    short_score = 0
    reasons = []
    warnings = []

    # -----------------------------
    # Hard filters: no compromise
    # -----------------------------
    if latest_close <= 0 or latest_vwap <= 0:
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": 0,
            "short_score": 0,
            "trade_reasons": [],
            "trade_warnings": ["Invalid price/VWAP data"],
        }

    vwap_distance_pct = abs(latest_close - latest_vwap) / latest_close
    if vwap_distance_pct < 0.003:
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": 0,
            "short_score": 0,
            "trade_reasons": [],
            "trade_warnings": ["Price too close to VWAP, sideways chop risk"],
        }

    if relative_volume < 1.5:
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": 0,
            "short_score": 0,
            "trade_reasons": [],
            "trade_warnings": ["Relative volume below 1.5"],
        }

    if trend == "sideways":
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": 0,
            "short_score": 0,
            "trade_reasons": [],
            "trade_warnings": ["Stock trend is sideways"],
        }

    if index_trend == "unknown" or sector_trend == "unknown":
        warnings.append("Index/sector trend unavailable")

    # -----------------------------
    # Trend alignment
    # -----------------------------
    if trend == "uptrend":
        long_score += 18
        reasons.append("Stock trend is up")
    elif trend == "downtrend":
        short_score += 18
        reasons.append("Stock trend is down")

    if latest_close > latest_vwap:
        long_score += 12
        reasons.append("Price is above VWAP")
    elif latest_close < latest_vwap:
        short_score += 12
        reasons.append("Price is below VWAP")

    # -----------------------------
    # RSI: tighter range for quality
    # -----------------------------
    if rsi is not None:
        if 58 <= rsi <= 68:
            long_score += 12
            reasons.append("RSI in bullish power zone")
        elif 32 <= rsi <= 42:
            short_score += 12
            reasons.append("RSI in bearish power zone")
        elif 45 <= rsi <= 55:
            warnings.append("RSI is neutral")
        else:
            warnings.append("RSI not in strong momentum zone")

    # -----------------------------
    # MACD confirmation
    # -----------------------------
    if macd > macd_signal:
        long_score += 10
        reasons.append("MACD is bullish")
    elif macd < macd_signal:
        short_score += 10
        reasons.append("MACD is bearish")

    # -----------------------------
    # Volume
    # -----------------------------
    if relative_volume >= 2.0:
        long_score += 12
        short_score += 12
        reasons.append("Strong volume expansion")
    elif relative_volume >= 1.5:
        long_score += 8
        short_score += 8
        reasons.append("Healthy breakout volume")

    # -----------------------------
    # Gap context
    # -----------------------------
    if gap_type == "gap_up":
        long_score += 6
        reasons.append("Gap up support")
    elif gap_type == "gap_down":
        short_score += 6
        reasons.append("Gap down support")

    # -----------------------------
    # Breakout / breakdown required
    # -----------------------------
    breakout_confirmed = False

    if breakout_type in ["orb_breakout_up", "daily_breakout_up"]:
        long_score += 16
        reasons.append("Breakout detected")
        breakout_confirmed = True
    elif breakout_type in ["orb_breakdown", "daily_breakdown"]:
        short_score += 16
        reasons.append("Breakdown detected")
        breakout_confirmed = True

    # -----------------------------
    # Candle confirmation
    # -----------------------------
    if candle_pattern in ["bullish_engulfing", "hammer"]:
        long_score += 8
        reasons.append(f"Bullish candle pattern: {candle_pattern}")
    elif candle_pattern in ["bearish_engulfing", "shooting_star"]:
        short_score += 8
        reasons.append(f"Bearish candle pattern: {candle_pattern}")

    # -----------------------------
    # Smart money signals
    # -----------------------------
    smart_money_long = False
    smart_money_short = False

    if liquidity_sweep == "bullish_liquidity_sweep":
        long_score += 10
        reasons.append("Bullish liquidity sweep detected")
        smart_money_long = True
    elif liquidity_sweep == "bearish_liquidity_sweep":
        short_score += 10
        reasons.append("Bearish liquidity sweep detected")
        smart_money_short = True

    if order_block == "bullish_order_block":
        long_score += 10
        reasons.append("Bullish order block detected")
        smart_money_long = True
    elif order_block == "bearish_order_block":
        short_score += 10
        reasons.append("Bearish order block detected")
        smart_money_short = True

    if volume_profile_level > 0:
        if latest_close > volume_profile_level:
            long_score += 6
            reasons.append("Price above volume profile POC")
        elif latest_close < volume_profile_level:
            short_score += 6
            reasons.append("Price below volume profile POC")

    # -----------------------------
    # Market alignment: mandatory
    # -----------------------------
    if index_trend == "uptrend":
        long_score += 10
        reasons.append("Index trend supports longs")
    elif index_trend == "downtrend":
        short_score += 10
        reasons.append("Index trend supports shorts")

    if sector_trend == "uptrend":
        long_score += 8
        reasons.append("Sector trend supports longs")
    elif sector_trend == "downtrend":
        short_score += 8
        reasons.append("Sector trend supports shorts")

    if breadth_label == "bullish":
        long_score += 6
        reasons.append("Market breadth is bullish")
    elif breadth_label == "bearish":
        short_score += 6
        reasons.append("Market breadth is bearish")

    # -----------------------------
    # Force alignment
    # -----------------------------
    if trend == "uptrend" and index_trend != "uptrend":
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": int(long_score),
            "short_score": int(short_score),
            "trade_reasons": reasons,
            "trade_warnings": ["Long blocked because index trend is not bullish"],
        }

    if trend == "downtrend" and index_trend != "downtrend":
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": int(long_score),
            "short_score": int(short_score),
            "trade_reasons": reasons,
            "trade_warnings": ["Short blocked because index trend is not bearish"],
        }

    if trend == "uptrend" and sector_trend != "uptrend":
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": int(long_score),
            "short_score": int(short_score),
            "trade_reasons": reasons,
            "trade_warnings": ["Long blocked because sector trend is not bullish"],
        }

    if trend == "downtrend" and sector_trend != "downtrend":
        return {
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "long_score": int(long_score),
            "short_score": int(short_score),
            "trade_reasons": reasons,
            "trade_warnings": ["Short blocked because sector trend is not bearish"],
        }

    # -----------------------------
    # Must have breakout OR smart money confirmation
    # -----------------------------
    long_confirmation = breakout_confirmed or smart_money_long
    short_confirmation = breakout_confirmed or smart_money_short

    if long_score >= short_score and long_score >= 75 and long_confirmation:
        return {
            "trade_action": "LONG",
            "intraday_bias": "bullish",
            "confidence_score": int(min(long_score, 95)),
            "long_score": int(long_score),
            "short_score": int(short_score),
            "trade_reasons": reasons,
            "trade_warnings": warnings,
        }

    if short_score > long_score and short_score >= 75 and short_confirmation:
        return {
            "trade_action": "SHORT",
            "intraday_bias": "bearish",
            "confidence_score": int(min(short_score, 95)),
            "long_score": int(long_score),
            "short_score": int(short_score),
            "trade_reasons": reasons,
            "trade_warnings": warnings,
        }

    warnings.append("Strong setup not confirmed")
    return {
        "trade_action": "NO TRADE",
        "intraday_bias": "neutral",
        "confidence_score": int(max(long_score, short_score)),
        "long_score": int(long_score),
        "short_score": int(short_score),
        "trade_reasons": reasons,
        "trade_warnings": warnings,
    }


def get_latest_indicator_summary(
    symbol: str,
    daily_df: pd.DataFrame,
    intraday_df: pd.DataFrame,
    market_context: dict,
    capital: float = 100000,
    risk_per_trade_pct: float = 1.0,
) -> dict:
    if daily_df.empty:
        return {
            "symbol": symbol,
            "trade_action": "NO TRADE",
            "intraday_bias": "neutral",
            "confidence_score": 0,
            "trade_reasons": [],
            "trade_warnings": ["Daily data is empty"],
        }

    if intraday_df.empty:
        intraday_df = pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

    daily_df = calculate_rsi(daily_df)
    daily_df = calculate_ema(daily_df, 9, "ema_9")
    daily_df = calculate_ema(daily_df, 21, "ema_21")
    daily_df = calculate_ema(daily_df, 50, "ema_50")
    daily_df = calculate_macd(daily_df)

    intraday_df = calculate_vwap(intraday_df)

    latest_close = float(daily_df["close"].iloc[-1])
    latest_rsi = (
        float(daily_df["rsi"].iloc[-1]) if pd.notna(daily_df["rsi"].iloc[-1]) else None
    )
    latest_macd = (
        float(daily_df["macd"].iloc[-1]) if pd.notna(daily_df["macd"].iloc[-1]) else 0.0
    )
    latest_macd_signal = (
        float(daily_df["macd_signal"].iloc[-1])
        if pd.notna(daily_df["macd_signal"].iloc[-1])
        else 0.0
    )
    ema_9 = (
        float(daily_df["ema_9"].iloc[-1])
        if pd.notna(daily_df["ema_9"].iloc[-1])
        else None
    )
    ema_21 = (
        float(daily_df["ema_21"].iloc[-1])
        if pd.notna(daily_df["ema_21"].iloc[-1])
        else None
    )
    ema_50 = (
        float(daily_df["ema_50"].iloc[-1])
        if pd.notna(daily_df["ema_50"].iloc[-1])
        else None
    )

    valid_intraday = (
        intraday_df[intraday_df["volume"] > 0].copy()
        if "volume" in intraday_df.columns
        else pd.DataFrame()
    )

    if valid_intraday.empty:
        latest_intraday_volume = 0.0
        latest_vwap = (
            float(intraday_df["vwap"].iloc[-1])
            if (not intraday_df.empty and "vwap" in intraday_df.columns)
            else latest_close
        )
    else:
        latest_intraday_volume = float(valid_intraday["volume"].iloc[-1])
        latest_vwap = float(valid_intraday["vwap"].iloc[-1])

    avg_intraday_volume = get_intraday_average_volume(intraday_df)
    relative_volume = get_relative_volume(latest_intraday_volume, avg_intraday_volume)
    volume_spike = relative_volume >= 1.5

    atr_value = calculate_atr(daily_df)
    high_52, low_52 = get_52_week_high_low(daily_df)
    support, resistance = get_support_resistance(daily_df)
    day_high, day_low = get_today_high_low(intraday_df)
    trend = get_short_trend(daily_df)

    gap_type, gap_percent = detect_gap(daily_df)
    orb_high, orb_low = get_opening_range(intraday_df)
    breakout_type = detect_breakout(
        latest_close, resistance, support, orb_high, orb_low
    )
    candle_pattern = detect_candle_pattern(daily_df)

    liquidity_sweep = detect_liquidity_sweep(daily_df)
    order_block = detect_order_block(daily_df)
    volume_profile_level = get_volume_profile_level(daily_df)

    delivery_pct = get_delivery_percentage(symbol)

    scoring = score_trade_setup(
        latest_close=latest_close,
        rsi=latest_rsi,
        trend=trend,
        latest_vwap=latest_vwap,
        relative_volume=relative_volume,
        gap_type=gap_type,
        breakout_type=breakout_type,
        candle_pattern=candle_pattern,
        liquidity_sweep=liquidity_sweep,
        order_block=order_block,
        volume_profile_level=volume_profile_level,
        macd=latest_macd,
        macd_signal=latest_macd_signal,
        index_trend=market_context.get("index_trend", "unknown"),
        sector_trend=market_context.get("sector_trend", "unknown"),
        breadth_label=market_context.get("breadth_label", "unknown"),
    )

    risk_engine = build_risk_engine(
        latest_close=latest_close,
        bias=scoring["intraday_bias"],
        day_high=day_high,
        day_low=day_low,
        atr_value=atr_value,
        capital=capital,
        risk_per_trade_pct=risk_per_trade_pct,
    )

    return {
        "latest_close": round(latest_close, 2),
        "latest_rsi": round(latest_rsi, 2) if latest_rsi is not None else None,
        "ema_9": round(ema_9, 2) if ema_9 is not None else None,
        "ema_21": round(ema_21, 2) if ema_21 is not None else None,
        "ema_50": round(ema_50, 2) if ema_50 is not None else None,
        "macd": round(latest_macd, 2),
        "macd_signal": round(latest_macd_signal, 2),
        "52_week_high": round(high_52, 2),
        "52_week_low": round(low_52, 2),
        "support": round(support, 2),
        "resistance": round(resistance, 2),
        "today_high": round(day_high, 2),
        "today_low": round(day_low, 2),
        "vwap": round(latest_vwap, 2),
        "atr": round(atr_value, 2),
        "trend": trend,
        "relative_volume": round(relative_volume, 2),
        "volume_spike": volume_spike,
        "latest_intraday_volume": round(latest_intraday_volume, 2),
        "average_intraday_candle_volume": round(avg_intraday_volume, 2),
        "gap_type": gap_type,
        "gap_percent": round(gap_percent, 2),
        "orb_high": round(orb_high, 2) if orb_high is not None else None,
        "orb_low": round(orb_low, 2) if orb_low is not None else None,
        "breakout_type": breakout_type,
        "candle_pattern": candle_pattern,
        "liquidity_sweep": liquidity_sweep,
        "order_block": order_block,
        "volume_profile_level": round(volume_profile_level, 2),
        "delivery_pct": delivery_pct,
        "index_symbol": market_context.get("index_symbol"),
        "index_trend": market_context.get("index_trend"),
        "sector_name": market_context.get("sector_name"),
        "sector_trend": market_context.get("sector_trend"),
        "sector_strength_percent": market_context.get("sector_strength_percent"),
        "breadth_percent": market_context.get("breadth_percent"),
        "breadth_label": market_context.get("breadth_label"),
        **scoring,
        **risk_engine,
    }

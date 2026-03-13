from data_fetcher import fetch_daily_data
from watchlists import get_sector_symbols


def get_trend_from_daily_df(df):
    if len(df) < 20:
        return "unknown"

    ma_5 = df["close"].rolling(5).mean().iloc[-1]
    ma_20 = df["close"].rolling(20).mean().iloc[-1]

    if ma_5 > ma_20:
        return "uptrend"
    if ma_5 < ma_20:
        return "downtrend"
    return "sideways"


def get_index_trend() -> dict:
    index_symbol = "^NSEI"

    try:
        df = fetch_daily_data(index_symbol, period="6mo")
        trend = get_trend_from_daily_df(df)
        latest_close = float(df["close"].iloc[-1])
        return {
            "index_symbol": index_symbol,
            "index_trend": trend,
            "index_close": round(latest_close, 2)
        }
    except Exception:
        return {
            "index_symbol": index_symbol,
            "index_trend": "unknown",
            "index_close": None
        }


def get_sector_trend(symbol: str) -> dict:
    sector_symbols = get_sector_symbols(symbol)

    if not sector_symbols:
        return {
            "sector_name": "UNKNOWN",
            "sector_trend": "unknown",
            "sector_strength_percent": 0
        }

    advancing = 0
    total = 0

    for s in sector_symbols:
        try:
            df = fetch_daily_data(s, period="3mo")
            if len(df) < 20:
                continue

            latest_close = float(df["close"].iloc[-1])
            ma_20 = float(df["close"].rolling(20).mean().iloc[-1])

            total += 1
            if latest_close > ma_20:
                advancing += 1
        except Exception:
            continue

    if total == 0:
        return {
            "sector_name": "UNKNOWN",
            "sector_trend": "unknown",
            "sector_strength_percent": 0
        }

    strength_percent = (advancing / total) * 100

    if strength_percent >= 60:
        trend = "uptrend"
    elif strength_percent <= 40:
        trend = "downtrend"
    else:
        trend = "sideways"

    return {
        "sector_name": symbol,
        "sector_trend": trend,
        "sector_strength_percent": round(strength_percent, 2)
    }


def get_market_breadth(symbols) -> dict:
    advancing = 0
    declining = 0
    total = 0

    for symbol in symbols:
        try:
            df = fetch_daily_data(symbol, period="2mo")
            if len(df) < 20:
                continue

            latest_close = float(df["close"].iloc[-1])
            ma_20 = float(df["close"].rolling(20).mean().iloc[-1])

            total += 1
            if latest_close > ma_20:
                advancing += 1
            else:
                declining += 1
        except Exception:
            continue

    if total == 0:
        return {
            "advancing_stocks": 0,
            "declining_stocks": 0,
            "breadth_percent": 0,
            "breadth_label": "unknown"
        }

    breadth_percent = (advancing / total) * 100

    if breadth_percent >= 60:
        breadth_label = "bullish"
    elif breadth_percent <= 40:
        breadth_label = "bearish"
    else:
        breadth_label = "neutral"

    return {
        "advancing_stocks": advancing,
        "declining_stocks": declining,
        "breadth_percent": round(breadth_percent, 2),
        "breadth_label": breadth_label
    }
from data_fetcher import fetch_daily_data, fetch_intraday_data
from indicators import get_latest_indicator_summary
from market_context import get_index_trend, get_sector_trend, get_market_breadth


def scan_stocks(symbols, capital=100000, risk_per_trade_pct=0.5, max_stocks=None):
    results = []

    if max_stocks is not None:
        symbols = symbols[:max_stocks]

    breadth = get_market_breadth(symbols)
    index_context = get_index_trend()

    for symbol in symbols:
        try:
            daily_df = fetch_daily_data(symbol, period="1y")
            intraday_df = fetch_intraday_data(symbol, period="1d", interval="5m")
            sector_context = get_sector_trend(symbol)

            market_context = {
                **index_context,
                **sector_context,
                **breadth,
            }

            summary = get_latest_indicator_summary(
                symbol=symbol,
                daily_df=daily_df,
                intraday_df=intraday_df,
                market_context=market_context,
                capital=capital,
                risk_per_trade_pct=risk_per_trade_pct,
            )

            results.append(
                {
                    "symbol": symbol,
                    **summary,
                }
            )

        except Exception as e:
            results.append(
                {
                    "symbol": symbol,
                    "trade_action": "NO TRADE",
                    "error": str(e),
                }
            )

    # Keep only strong actionable trades first
    actionable = [r for r in results if r.get("trade_action") in ["LONG", "SHORT"]]

    actionable = sorted(
        actionable,
        key=lambda x: (
            x.get("confidence_score", 0),
            x.get("relative_volume", 0),
            (
                x.get("long_score", 0)
                if x.get("trade_action") == "LONG"
                else x.get("short_score", 0)
            ),
        ),
        reverse=True,
    )

    # Keep NO TRADE results after actionable ones
    no_trade = [r for r in results if r.get("trade_action") not in ["LONG", "SHORT"]]

    return actionable + no_trade

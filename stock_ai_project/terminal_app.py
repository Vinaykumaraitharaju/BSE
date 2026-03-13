from data_fetcher import fetch_daily_data, fetch_intraday_data
from indicators import get_latest_indicator_summary
from market_context import get_index_trend, get_sector_trend, get_market_breadth
from watchlists import get_watchlist_by_name
from telegram_alerts import send_trade_alert


def print_section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def main():
    print("Indian Market Trade Analyzer - Terminal Mode")
    print("1. Analyze One Stock")
    print("2. Scan NIFTY 50")
    print("3. Scan BANKNIFTY")
    print("4. Scan LIQUID F&O")
    print("5. Scan Manual Symbols")

    choice = input("\nEnter choice (1-5): ").strip()

    capital = float(input("Enter capital (example 100000): ").strip() or "100000")
    risk_per_trade_pct = float(input("Enter risk % per trade (example 1): ").strip() or "1")

    if choice == "1":
        symbol = input("Enter Indian stock symbol (example RELIANCE.NS): ").strip().upper()

        breadth_input = input(
            "Enter breadth watchlist comma-separated "
            "(or press Enter for default): "
        ).strip()

        if breadth_input:
            breadth_symbols = [s.strip().upper() for s in breadth_input.split(",") if s.strip()]
        else:
            breadth_symbols = [
                "RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS",
                "SBIN.NS", "INFY.NS", "TCS.NS", "TATAMOTORS.NS"
            ]

        try:
            daily_df = fetch_daily_data(symbol, period="1y")
            intraday_df = fetch_intraday_data(symbol, period="1d", interval="5m")

            index_context = get_index_trend()
            sector_context = get_sector_trend(symbol)
            breadth = get_market_breadth(breadth_symbols)

            market_context = {
                **index_context,
                **sector_context,
                **breadth
            }

            summary = get_latest_indicator_summary(
                symbol=symbol,
                daily_df=daily_df,
                intraday_df=intraday_df,
                market_context=market_context,
                capital=capital,
                risk_per_trade_pct=risk_per_trade_pct
            )

            print_section("TRADE DECISION")
            for key, value in summary.items():
                print(f"{key}: {value}")

            send_alert = input("\nSend Telegram alert for this stock? (y/n): ").strip().lower()
            if send_alert == "y" and summary.get("trade_action") in ["LONG", "SHORT"]:
                result = send_trade_alert({"symbol": symbol, **summary})
                print("\nTelegram Result:", result)
            elif send_alert == "y":
                print("\nNo Telegram alert sent because trade_action is not LONG/SHORT.")

        except Exception as e:
            print("Error:", e)

    else:
        if choice == "2":
            symbols = get_watchlist_by_name("NIFTY 50")
            scan_name = "NIFTY 50"
        elif choice == "3":
            symbols = get_watchlist_by_name("BANKNIFTY")
            scan_name = "BANKNIFTY"
        elif choice == "4":
            symbols = get_watchlist_by_name("LIQUID F&O")
            scan_name = "LIQUID F&O"
        elif choice == "5":
            manual_input = input("Enter comma-separated Indian symbols: ").strip()
            symbols = [s.strip().upper() for s in manual_input.split(",") if s.strip()]
            scan_name = "MANUAL SYMBOLS"
        else:
            print("Invalid choice.")
            return

        max_scan_input = input("Enter max stocks to scan (example 10): ").strip()
        max_scan_count = int(max_scan_input) if max_scan_input else 10

        symbols = symbols[:max_scan_count]

        print_section(f"SCANNING {scan_name}")
        print("Symbols:", symbols)

        try:
            breadth = get_market_breadth(symbols)
            results = []

            for symbol in symbols:
                try:
                    daily_df = fetch_daily_data(symbol, period="1y")
                    intraday_df = fetch_intraday_data(symbol, period="1d", interval="5m")

                    index_context = get_index_trend()
                    sector_context = get_sector_trend(symbol)

                    market_context = {
                        **index_context,
                        **sector_context,
                        **breadth
                    }

                    summary = get_latest_indicator_summary(
                        symbol=symbol,
                        daily_df=daily_df,
                        intraday_df=intraday_df,
                        market_context=market_context,
                        capital=capital,
                        risk_per_trade_pct=risk_per_trade_pct
                    )

                    row = {
                        "symbol": symbol,
                        "trade_action": summary.get("trade_action"),
                        "confidence_score": summary.get("confidence_score"),
                        "trend": summary.get("trend"),
                        "index_trend": summary.get("index_trend"),
                        "sector_trend": summary.get("sector_trend"),
                        "latest_rsi": summary.get("latest_rsi"),
                        "relative_volume": summary.get("relative_volume"),
                        "breakout_type": summary.get("breakout_type"),
                        "entry": summary.get("entry"),
                        "stop_loss": summary.get("stop_loss"),
                        "target_1": summary.get("target_1"),
                        "target_2": summary.get("target_2"),
                    }

                    results.append(row)

                except Exception as e:
                    results.append({
                        "symbol": symbol,
                        "error": str(e)
                    })

            print_section("SCANNER RESULTS")
            for row in results:
                print("-" * 60)
                for key, value in row.items():
                    print(f"{key}: {value}")

            strong_setups = [
                row for row in results
                if row.get("trade_action") in ["LONG", "SHORT"]
                and (row.get("confidence_score") or 0) >= 65
            ]

            print_section("STRONG TRADE SETUPS")
            if strong_setups:
                for row in strong_setups:
                    print("-" * 60)
                    for key, value in row.items():
                        print(f"{key}: {value}")
            else:
                print("No strong setups found.")

            send_alerts = input("\nSend Telegram alerts for strong setups? (y/n): ").strip().lower()
            if send_alerts == "y":
                sent = 0
                failed = 0

                for row in strong_setups:
                    result = send_trade_alert(row)
                    if result.get("ok"):
                        sent += 1
                    else:
                        failed += 1

                print(f"\nTelegram alerts sent: {sent}, failed: {failed}")

        except Exception as e:
            print("Error:", e)


if __name__ == "__main__":
    main()
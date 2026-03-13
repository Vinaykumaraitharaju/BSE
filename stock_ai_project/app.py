import time
import streamlit as st
import pandas as pd

from data_fetcher import fetch_daily_data, fetch_intraday_data
from indicators import get_latest_indicator_summary
from market_context import get_index_trend, get_sector_trend, get_market_breadth
from scanner import scan_stocks
from backtester import run_simple_backtest
from watchlists import get_watchlist_by_name
from telegram_alerts import send_trade_alert
from live_scanner import prepare_live_results, should_send_alert, mark_alert_sent


st.set_page_config(page_title="Indian Market Trade Analyzer", layout="wide")
st.title("📈 Indian Market Trade Analyzer")
st.caption("Scanner, live setups, backtesting, and paper-trade-ready workflow")


if "scanner_results" not in st.session_state:
    st.session_state.scanner_results = None

if "scanner_filtered_results" not in st.session_state:
    st.session_state.scanner_filtered_results = None

if "live_results" not in st.session_state:
    st.session_state.live_results = None

if "live_filtered_results" not in st.session_state:
    st.session_state.live_filtered_results = None

if "live_last_updated" not in st.session_state:
    st.session_state.live_last_updated = None

if "paper_trades" not in st.session_state:
    st.session_state.paper_trades = []


def style_trade_action(action: str) -> str:
    if action == "LONG":
        return "🟢 LONG"
    if action == "SHORT":
        return "🔴 SHORT"
    return "⚪ NO TRADE"


def safe_metric(label, value):
    st.metric(label, value if value is not None else "-")


def add_paper_trade(row_dict: dict):
    st.session_state.paper_trades.append(
        {
            "symbol": row_dict.get("symbol"),
            "trade_action": row_dict.get("trade_action"),
            "entry": row_dict.get("entry"),
            "stop_loss": row_dict.get("stop_loss"),
            "target_1": row_dict.get("target_1"),
            "target_2": row_dict.get("target_2"),
            "confidence_score": row_dict.get("confidence_score"),
            "position_size": row_dict.get("position_size"),
            "status": "OPEN",
            "created_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
    )


tab1, tab2, tab3, tab4 = st.tabs(
    ["Analyze One Stock", "Scanner Mode", "Backtesting", "Live Scanner"]
)


with tab1:
    st.subheader("Analyze One Indian Stock")

    symbol = st.text_input("Enter stock symbol", value="RELIANCE.NS").strip().upper()

    col_a, col_b = st.columns(2)
    with col_a:
        capital = st.number_input(
            "Capital", min_value=1000.0, value=100000.0, step=1000.0
        )
    with col_b:
        risk_per_trade_pct = st.number_input(
            "Risk % per trade", min_value=0.1, value=0.5, step=0.1
        )

    watchlist_for_breadth = st.text_input(
        "Watchlist for market breadth",
        value="RELIANCE.NS,HDFCBANK.NS,ICICIBANK.NS,SBIN.NS,INFY.NS,TCS.NS,TATAMOTORS.NS",
    )

    if st.button("Analyze Stock"):
        try:
            breadth_symbols = [
                s.strip().upper() for s in watchlist_for_breadth.split(",") if s.strip()
            ]

            daily_df = fetch_daily_data(symbol, period="1y")
            intraday_df = fetch_intraday_data(symbol, period="1d", interval="5m")

            index_context = get_index_trend()
            sector_context = get_sector_trend(symbol)
            breadth = get_market_breadth(breadth_symbols)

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

            st.subheader("Trade Decision")

            top1, top2, top3, top4 = st.columns(4)
            with top1:
                safe_metric(
                    "Trade Action",
                    style_trade_action(summary.get("trade_action", "NO TRADE")),
                )
                safe_metric("Confidence %", summary.get("confidence_score", 0))
            with top2:
                safe_metric("Trend", summary.get("trend"))
                safe_metric("RSI", summary.get("latest_rsi"))
            with top3:
                safe_metric("VWAP", summary.get("vwap"))
                safe_metric("ATR", summary.get("atr"))
            with top4:
                safe_metric("Relative Volume", summary.get("relative_volume"))
                safe_metric("Breakout", summary.get("breakout_type"))

            st.subheader("Trade Scores")
            s1, s2, s3 = st.columns(3)
            with s1:
                safe_metric("Long Score", summary.get("long_score", 0))
            with s2:
                safe_metric("Short Score", summary.get("short_score", 0))
            with s3:
                safe_metric(
                    "Volume Spike", "Yes" if summary.get("volume_spike") else "No"
                )

            st.subheader("Market Context")
            c1, c2, c3 = st.columns(3)
            with c1:
                st.write(f"**Index Symbol:** {summary.get('index_symbol')}")
                st.write(f"**Index Trend:** {summary.get('index_trend')}")
            with c2:
                st.write(f"**Sector Name:** {summary.get('sector_name')}")
                st.write(f"**Sector Trend:** {summary.get('sector_trend')}")
                st.write(
                    f"**Sector Strength %:** {summary.get('sector_strength_percent')}"
                )
            with c3:
                st.write(f"**Breadth %:** {summary.get('breadth_percent')}")
                st.write(f"**Breadth Label:** {summary.get('breadth_label')}")

            st.subheader("Price Action")
            p1, p2 = st.columns(2)
            with p1:
                st.write(f"**Support:** {summary.get('support')}")
                st.write(f"**Resistance:** {summary.get('resistance')}")
                st.write(f"**Today High:** {summary.get('today_high')}")
                st.write(f"**Today Low:** {summary.get('today_low')}")
                st.write(f"**52 Week High:** {summary.get('52_week_high')}")
                st.write(f"**52 Week Low:** {summary.get('52_week_low')}")
            with p2:
                st.write(f"**ORB High:** {summary.get('orb_high')}")
                st.write(f"**ORB Low:** {summary.get('orb_low')}")
                st.write(f"**Gap Type:** {summary.get('gap_type')}")
                st.write(f"**Gap %:** {summary.get('gap_percent')}")
                st.write(f"**Candle Pattern:** {summary.get('candle_pattern')}")
                st.write(f"**Liquidity Sweep:** {summary.get('liquidity_sweep')}")
                st.write(f"**Order Block:** {summary.get('order_block')}")
                st.write(
                    f"**Volume Profile Level:** {summary.get('volume_profile_level')}"
                )

            st.subheader("Risk Engine")
            r1, r2, r3, r4 = st.columns(4)
            with r1:
                safe_metric("Entry", summary.get("entry"))
                safe_metric("Stop Loss", summary.get("stop_loss"))
            with r2:
                safe_metric("Target 1", summary.get("target_1"))
                safe_metric("Target 2", summary.get("target_2"))
            with r3:
                safe_metric("Position Size", summary.get("position_size"))
                safe_metric("Max Capital Risk", summary.get("max_capital_risk"))
            with r4:
                safe_metric("RR T1", summary.get("risk_reward_ratio_t1"))
                safe_metric("RR T2", summary.get("risk_reward_ratio_t2"))

            st.subheader("Reasons")
            reasons = summary.get("trade_reasons", [])
            if reasons:
                for reason in reasons:
                    st.write(f"- {reason}")
            else:
                st.write("No strong reasons.")

            st.subheader("Warnings")
            warnings = summary.get("trade_warnings", [])
            if warnings:
                for warning in warnings:
                    st.write(f"- {warning}")
            else:
                st.write("No warnings.")

            ccol1, ccol2 = st.columns(2)
            with ccol1:
                if st.button("Add to Paper Trades", key="single_add_paper"):
                    add_paper_trade({"symbol": symbol, **summary})
                    st.success("Added to paper trades.")

            with st.expander("Raw Summary"):
                st.json(summary)

        except Exception as e:
            st.error(f"Error: {e}")


with tab2:
    st.subheader("Scanner Mode")

    scanner_mode = st.radio(
        "Choose scanner type",
        options=["Manual Symbols", "NIFTY 50", "BANKNIFTY", "LIQUID F&O"],
        horizontal=True,
    )

    manual_symbols_input = st.text_input(
        "Enter Indian symbols separated by commas",
        value="RELIANCE.NS,HDFCBANK.NS,ICICIBANK.NS,SBIN.NS,INFY.NS,TCS.NS",
        key="scanner_symbols",
    )

    col_s1, col_s2, col_s3 = st.columns(3)
    with col_s1:
        scanner_capital = st.number_input(
            "Scanner Capital", min_value=1000.0, value=100000.0, step=1000.0
        )
    with col_s2:
        scanner_risk_pct = st.number_input(
            "Scanner Risk %", min_value=0.1, value=0.5, step=0.1
        )
    with col_s3:
        max_scan_count = st.number_input(
            "Max stocks to scan", min_value=5, value=25, step=5
        )

    send_telegram_alerts = st.checkbox(
        "Send Telegram alerts for strong setups", value=False
    )
    only_show_actionable = st.checkbox("Show only LONG/SHORT setups", value=True)

    if st.button("Scan Stocks"):
        try:
            if scanner_mode == "Manual Symbols":
                symbols = [
                    s.strip().upper()
                    for s in manual_symbols_input.split(",")
                    if s.strip()
                ]
            elif scanner_mode == "NIFTY 50":
                symbols = get_watchlist_by_name("NIFTY 50")
            elif scanner_mode == "BANKNIFTY":
                symbols = get_watchlist_by_name("BANKNIFTY")
            else:
                symbols = get_watchlist_by_name("LIQUID F&O")

            results = scan_stocks(
                symbols=symbols,
                capital=scanner_capital,
                risk_per_trade_pct=scanner_risk_pct,
                max_stocks=max_scan_count,
            )

            df = pd.DataFrame(results)

            if not df.empty and "trade_action" in df.columns:
                df["trade_action_display"] = df["trade_action"].apply(
                    style_trade_action
                )

            st.session_state.scanner_results = df

            if not df.empty and "trade_action" in df.columns:
                filtered = df[
                    (df["trade_action"].isin(["LONG", "SHORT"]))
                    & (df["confidence_score"] >= 75)
                ].copy()

                if not filtered.empty:
                    filtered = filtered.sort_values(
                        by=["confidence_score", "relative_volume"],
                        ascending=[False, False],
                    )
            else:
                filtered = pd.DataFrame()

            st.session_state.scanner_filtered_results = filtered

            if send_telegram_alerts and not filtered.empty:
                sent = 0
                failed = 0

                for _, row in filtered.iterrows():
                    result = send_trade_alert(row.to_dict())
                    if result.get("ok"):
                        sent += 1
                    else:
                        failed += 1

                st.success(f"Telegram alerts sent: {sent}, failed: {failed}")

            elif send_telegram_alerts and filtered.empty:
                st.info("No strong setups found, so no Telegram alerts were sent.")

        except Exception as e:
            st.error(f"Error: {e}")

    if (
        st.session_state.scanner_filtered_results is not None
        and not st.session_state.scanner_filtered_results.empty
    ):
        st.subheader("Strong Trade Setups")

        display_cols = [
            "symbol",
            "trade_action_display",
            "confidence_score",
            "trend",
            "latest_rsi",
            "relative_volume",
            "breakout_type",
            "liquidity_sweep",
            "order_block",
            "entry",
            "stop_loss",
            "target_1",
            "target_2",
            "position_size",
            "long_score",
            "short_score",
        ]

        available_cols = [
            col
            for col in display_cols
            if col in st.session_state.scanner_filtered_results.columns
        ]
        st.dataframe(
            st.session_state.scanner_filtered_results[available_cols],
            use_container_width=True,
        )

    elif st.session_state.scanner_results is not None:
        st.info("No strong LONG or SHORT setups found.")

    if st.session_state.scanner_results is not None:
        st.subheader("Scanner Results")

        scanner_df = st.session_state.scanner_results.copy()

        if only_show_actionable and "trade_action" in scanner_df.columns:
            scanner_df = scanner_df[scanner_df["trade_action"].isin(["LONG", "SHORT"])]

        if scanner_df.empty:
            st.info("No actionable setups to display.")
        else:
            display_cols = [
                "symbol",
                "trade_action_display",
                "confidence_score",
                "trend",
                "latest_rsi",
                "relative_volume",
                "breakout_type",
                "index_trend",
                "sector_trend",
                "breadth_label",
                "entry",
                "stop_loss",
                "target_1",
                "target_2",
                "position_size",
                "trade_warnings",
            ]
            available_cols = [col for col in display_cols if col in scanner_df.columns]
            st.dataframe(scanner_df[available_cols], use_container_width=True)


with tab3:
    st.subheader("Backtesting")

    backtest_symbol = (
        st.text_input("Backtest Symbol", value="RELIANCE.NS").strip().upper()
    )

    if st.button("Run Backtest"):
        try:
            daily_df = fetch_daily_data(backtest_symbol, period="1y")
            result = run_simple_backtest(daily_df)

            b1, b2, b3, b4 = st.columns(4)
            with b1:
                safe_metric("Total Trades", result.get("total_trades", 0))
            with b2:
                safe_metric("Wins", result.get("wins", 0))
            with b3:
                safe_metric("Losses", result.get("losses", 0))
            with b4:
                safe_metric("Win Rate %", result.get("win_rate", 0.0))

            b5, b6, b7, b8 = st.columns(4)
            with b5:
                safe_metric("Gross Profit", result.get("gross_profit", 0.0))
            with b6:
                safe_metric("Gross Loss", result.get("gross_loss", 0.0))
            with b7:
                safe_metric("Net Profit", result.get("net_profit", 0.0))
            with b8:
                safe_metric("Profit Factor", result.get("profit_factor", 0.0))

            b9, b10, b11, b12 = st.columns(4)
            with b9:
                safe_metric("Average Win", result.get("avg_win", 0.0))
            with b10:
                safe_metric("Average Loss", result.get("avg_loss", 0.0))
            with b11:
                safe_metric("Expectancy", result.get("expectancy", 0.0))
            with b12:
                safe_metric("Max Drawdown", result.get("max_drawdown", 0.0))

            st.subheader("Recent Trades")
            if result.get("trades"):
                trades_df = pd.DataFrame(result["trades"])
                st.dataframe(trades_df, use_container_width=True)
            else:
                st.info("No trades found in backtest.")

        except Exception as e:
            st.error(f"Error: {e}")


with tab4:
    st.subheader("Live Scanner")

    live_mode = st.radio(
        "Choose live scanner type",
        options=["Manual Symbols", "NIFTY 50", "BANKNIFTY", "LIQUID F&O"],
        horizontal=True,
        key="live_scanner_mode",
    )

    live_symbols_input = st.text_input(
        "Live symbols separated by commas",
        value="RELIANCE.NS,HDFCBANK.NS,ICICIBANK.NS,SBIN.NS,INFY.NS,TCS.NS",
        key="live_symbols",
    )

    l1, l2, l3, l4 = st.columns(4)
    with l1:
        live_capital = st.number_input(
            "Live Capital",
            min_value=1000.0,
            value=100000.0,
            step=1000.0,
            key="live_capital",
        )
    with l2:
        live_risk_pct = st.number_input(
            "Live Risk %", min_value=0.1, value=0.5, step=0.1, key="live_risk_pct"
        )
    with l3:
        live_max_scan = st.number_input(
            "Live Max Stocks", min_value=5, value=20, step=5, key="live_max_scan"
        )
    with l4:
        live_min_conf = st.number_input(
            "Min Confidence",
            min_value=50,
            max_value=95,
            value=75,
            step=1,
            key="live_min_conf",
        )

    auto_refresh = st.checkbox(
        "Automatic refresh", value=False, key="live_auto_refresh"
    )
    refresh_seconds = st.slider(
        "Refresh every seconds",
        min_value=5,
        max_value=60,
        value=15,
        step=5,
        key="live_refresh_seconds",
    )
    live_send_alerts = st.checkbox(
        "Send Telegram alerts", value=False, key="live_send_alerts"
    )

    if st.button("Run Live Scan Now"):
        try:
            if live_mode == "Manual Symbols":
                symbols = [
                    s.strip().upper()
                    for s in live_symbols_input.split(",")
                    if s.strip()
                ]
            elif live_mode == "NIFTY 50":
                symbols = get_watchlist_by_name("NIFTY 50")
            elif live_mode == "BANKNIFTY":
                symbols = get_watchlist_by_name("BANKNIFTY")
            else:
                symbols = get_watchlist_by_name("LIQUID F&O")

            live_df, live_filtered, updated_at = prepare_live_results(
                symbols=symbols,
                capital=live_capital,
                risk_per_trade_pct=live_risk_pct,
                max_stocks=live_max_scan,
                min_confidence=live_min_conf,
            )

            if not live_df.empty and "trade_action" in live_df.columns:
                live_df["trade_action_display"] = live_df["trade_action"].apply(
                    style_trade_action
                )

            if not live_filtered.empty and "trade_action" in live_filtered.columns:
                live_filtered["trade_action_display"] = live_filtered[
                    "trade_action"
                ].apply(style_trade_action)

            st.session_state.live_results = live_df
            st.session_state.live_filtered_results = live_filtered
            st.session_state.live_last_updated = updated_at

            if live_send_alerts and not live_filtered.empty:
                sent = 0
                skipped = 0
                failed = 0

                for _, row in live_filtered.iterrows():
                    row_dict = row.to_dict()

                    if should_send_alert(row_dict, min_confidence=live_min_conf):
                        result = send_trade_alert(row_dict)
                        if result.get("ok"):
                            mark_alert_sent(row_dict)
                            sent += 1
                        else:
                            failed += 1
                    else:
                        skipped += 1

                st.success(
                    f"Alerts sent: {sent} | skipped duplicates: {skipped} | failed: {failed}"
                )

        except Exception as e:
            st.error(f"Error: {e}")

    if st.session_state.live_last_updated:
        st.info(f"Last updated: {st.session_state.live_last_updated}")

    if (
        st.session_state.live_filtered_results is not None
        and not st.session_state.live_filtered_results.empty
    ):
        st.subheader("Top Live Setups")

        top_df = st.session_state.live_filtered_results.copy()

        display_cols = [
            "symbol",
            "trade_action_display",
            "confidence_score",
            "trend",
            "latest_rsi",
            "relative_volume",
            "breakout_type",
            "liquidity_sweep",
            "order_block",
            "entry",
            "stop_loss",
            "target_1",
            "target_2",
            "position_size",
        ]
        available_cols = [col for col in display_cols if col in top_df.columns]

        st.dataframe(top_df[available_cols], use_container_width=True)

        st.subheader("Paper Trade Ready")
        selected_symbol = st.selectbox(
            "Select symbol to add to paper trades",
            options=top_df["symbol"].tolist(),
            key="paper_trade_symbol",
        )

        if st.button("Add Selected Setup to Paper Trades"):
            selected_rows = top_df[top_df["symbol"] == selected_symbol]
            if not selected_rows.empty:
                add_paper_trade(selected_rows.iloc[0].to_dict())
                st.success(f"{selected_symbol} added to paper trades.")

    elif st.session_state.live_results is not None:
        st.info("No top live setups found right now.")

    st.subheader("Paper Trades")
    if st.session_state.paper_trades:
        paper_df = pd.DataFrame(st.session_state.paper_trades)
        st.dataframe(paper_df, use_container_width=True)
    else:
        st.write("No paper trades added yet.")

    if auto_refresh:
        st.caption(f"Auto refresh is ON. Refreshing every {refresh_seconds} seconds.")
        time.sleep(refresh_seconds)
        st.rerun()

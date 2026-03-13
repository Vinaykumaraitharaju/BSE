import json
import os
from datetime import datetime

import pandas as pd

from scanner import scan_stocks


ALERTS_FILE = "sent_live_alerts.json"


def load_sent_alerts() -> dict:
    if not os.path.exists(ALERTS_FILE):
        return {}
    try:
        with open(ALERTS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_sent_alerts(data: dict) -> None:
    with open(ALERTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def build_alert_key(row: dict) -> str:
    symbol = row.get("symbol", "")
    action = row.get("trade_action", "")
    entry = row.get("entry", "")
    breakout = row.get("breakout_type", "")
    return f"{symbol}|{action}|{entry}|{breakout}"


def should_send_alert(row: dict, min_confidence: int = 75) -> bool:
    if row.get("trade_action") not in ["LONG", "SHORT"]:
        return False

    if int(row.get("confidence_score", 0)) < min_confidence:
        return False

    sent_alerts = load_sent_alerts()
    alert_key = build_alert_key(row)

    return alert_key not in sent_alerts


def mark_alert_sent(row: dict) -> None:
    sent_alerts = load_sent_alerts()
    alert_key = build_alert_key(row)
    sent_alerts[alert_key] = {
        "symbol": row.get("symbol"),
        "trade_action": row.get("trade_action"),
        "confidence_score": row.get("confidence_score"),
        "sent_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_sent_alerts(sent_alerts)


def prepare_live_results(
    symbols,
    capital=100000,
    risk_per_trade_pct=0.5,
    max_stocks=25,
    min_confidence=75,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    results = scan_stocks(
        symbols=symbols,
        capital=capital,
        risk_per_trade_pct=risk_per_trade_pct,
        max_stocks=max_stocks,
    )

    df = pd.DataFrame(results)

    if df.empty:
        return df, df, datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if "trade_action" in df.columns:
        filtered = df[
            (df["trade_action"].isin(["LONG", "SHORT"]))
            & (df["confidence_score"] >= min_confidence)
        ].copy()
    else:
        filtered = pd.DataFrame()

    if not filtered.empty:
        sort_cols = [
            col
            for col in ["confidence_score", "relative_volume"]
            if col in filtered.columns
        ]
        if sort_cols:
            filtered = filtered.sort_values(by=sort_cols, ascending=False)

    updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return df, filtered, updated_at

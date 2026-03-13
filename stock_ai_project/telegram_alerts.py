import requests
from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID


def send_telegram_message(message: str) -> dict:
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return {"ok": False, "error": "Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID"}

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }

    try:
        response = requests.post(url, data=payload, timeout=20)
        response.raise_for_status()
        return {"ok": True, "response": response.json()}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def format_trade_alert(row: dict) -> str:
    return (
        f"🚨 *Indian Market Trade Setup*\n\n"
        f"*Stock:* `{row.get('symbol')}`\n"
        f"*Action:* *{row.get('trade_action')}*\n"
        f"*Confidence:* `{row.get('confidence_score')}%`\n\n"
        f"*Trend:* `{row.get('trend')}`\n"
        f"*Nifty Trend:* `{row.get('index_trend')}`\n"
        f"*Sector Trend:* `{row.get('sector_trend')}`\n"
        f"*Breadth:* `{row.get('breadth_label')}` ({row.get('breadth_percent')}%)\n"
        f"*RSI:* `{row.get('latest_rsi')}`\n"
        f"*VWAP:* `{row.get('vwap')}`\n"
        f"*ATR:* `{row.get('atr')}`\n"
        f"*RVOL:* `{row.get('relative_volume')}`\n"
        f"*Breakout:* `{row.get('breakout_type')}`\n"
        f"*Pattern:* `{row.get('candle_pattern')}`\n\n"
        f"*Entry:* `{row.get('entry')}`\n"
        f"*Stop Loss:* `{row.get('stop_loss')}`\n"
        f"*Target 1:* `{row.get('target_1')}`\n"
        f"*Target 2:* `{row.get('target_2')}`\n"
        f"*Position Size:* `{row.get('position_size')}`\n"
        f"*Max Risk:* `{row.get('max_capital_risk')}`"
    )


def send_trade_alert(row: dict) -> dict:
    message = format_trade_alert(row)
    return send_telegram_message(message)
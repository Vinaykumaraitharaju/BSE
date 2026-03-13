import json
from openai import OpenAI
from config import OPENAI_API_KEY


client = OpenAI(api_key=OPENAI_API_KEY)


def make_json_safe(obj):
    if isinstance(obj, dict):
        return {str(k): make_json_safe(v) for k, v in obj.items()}

    if isinstance(obj, list):
        return [make_json_safe(item) for item in obj]

    if hasattr(obj, "item"):
        try:
            return obj.item()
        except Exception:
            pass

    return obj


def analyze_trade_with_openai(symbol: str, summary: dict) -> dict:
    safe_summary = make_json_safe(summary)

    prompt = f"""
You are a disciplined intraday trading assistant.

Return ONLY valid JSON.
Do not add markdown.
Do not add ```json.
Do not add extra commentary.

Rules:
- Use only the provided data.
- Do not invent missing values.
- If the setup is weak, decision must be "NO TRADE".
- If trade_action from input is NO TRADE, respect it unless the data strongly supports otherwise.
- Keep summary concise and practical.

Required JSON format:
{{
  "symbol": "string",
  "decision": "LONG or SHORT or NO TRADE",
  "summary": "short explanation",
  "key_factors": ["factor1", "factor2", "factor3"],
  "trigger_for_long": "string",
  "trigger_for_short": "string",
  "confidence": 0
}}

Stock Symbol:
{symbol}

Stock Summary:
{json.dumps(safe_summary, indent=2)}
"""

    response = client.responses.create(
        model="gpt-5",
        input=prompt
    )

    text = response.output_text.strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {
            "symbol": symbol,
            "decision": safe_summary.get("trade_action", "NO TRADE"),
            "summary": text,
            "key_factors": [],
            "trigger_for_long": "",
            "trigger_for_short": "",
            "confidence": 0
        }
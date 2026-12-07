import os
import time
import json
import requests
from google import genai

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "AQ.Ab8RN6IE5ZQE_CIDb9G3EyKxU8dz5lyA0wf9tImBdhjXsiEqUw")
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "9201606327:AAEvVZ6oVZtv_aNZgPIHQomPIUeLaNYgqJc")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "9043422218")

SYMBOLS = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "LINKUSDT",
    "BNBUSDT", "AVAXUSDT", "SUIUSDT", "DOGEUSDT"
]

TIMEFRAMES = ["1m", "5m", "15m", "1h", "4h", "1d"]

STEP_DELAY = 3
CYCLE_PAUSE = 180
USE_FUTURES = True

client = genai.Client(api_key=GEMINI_API_KEY)

def get_candles(symbol: str, interval: str, limit: int = 60):
    url = "https://fapi.binance.com/fapi/v1/klines" if USE_FUTURES else "https://api.binance.com/api/v3/klines"
    r = requests.get(url, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=15)
    r.raise_for_status()
    return [
        {
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5]),
        }
        for k in r.json()
    ]

def analyze_scalp_with_gemini(symbol: str, interval: str, candles: list):
    current_price = candles[-1]["close"]
    prompt = f"""
You are a disciplined crypto scalping and market structure analyst.
Analyze {symbol} on the {interval} timeframe for a SCALP setup using these recent OHLCV candles (oldest to newest):
{json.dumps(candles[-35:])}

Current / Latest Close Price: {current_price}

Look for clear scalping market structure: recent swing highs/lows, BOS/CHoCH, liquidity sweeps/stop hunts, order blocks, FVGs, and volume/momentum shifts.
ONLY report a setup if there is a clear, high-probability scalp setup right now.
If there is NO clear scalp setup, reply with ONLY:
NO_SETUP

If there IS a clear scalp setup, provide concrete numerical price levels based on the candle data (never vague words alone) in this exact format:

- Bias: LONG or SHORT
- Current Price: {current_price}
- Entry Zone: <exact price or tight range, e.g. 96400 - 96550>
- Stop Loss (SL): <exact invalidation price beyond structure/sweep>
- Take Profit 1 (TP1): <exact nearest liquidity/structure target>
- Take Profit 2 (TP2): <exact next structure/extension target>
- Est. R:R: <e.g. 1:2.2>
- Reason (Sinhala + English terms): <short explanation of BOS/CHoCH/sweep/FVG/OB & why SL/TP are placed there>
- Risk Note: Not financial advice; manage risk & trading fees.
"""
    res = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    return (res.text or "").strip()

def send_telegram(text: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    r = requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": text}, timeout=15)
    r.raise_for_status()

send_telegram(
    "⚡ 24/7 SCLP Entry/SL/TP Bot active!\n"
    f"Pairs: {', '.join(SYMBOLS)}\n"
    f"TFs: {', '.join(TIMEFRAMES)}"
)
print("24/7 SCLP Entry/SL/TP Bot running...")

last_alerts = {}

while True:
    for sym in SYMBOLS:
        for tf in TIMEFRAMES:
            try:
                candles = get_candles(sym, tf, limit=60)
                analysis = analyze_scalp_with_gemini(sym, tf, candles)
                print(f"[{sym} | {tf}] -> {analysis[:55].replace(chr(10), ' ')}")

                key = f"{sym}_{tf}"
                if analysis != "NO_SETUP" and last_alerts.get(key) != analysis:
                    send_telegram(f"⚡ *SCLP SETUP* — *{sym}* (`{tf}`)\n\n{analysis}")
                    last_alerts[key] = analysis
            except Exception as e:
                print(f"Error on {sym} ({tf}): {e}")
            time.sleep(STEP_DELAY)
    print(f"Cycle complete. Sleeping {CYCLE_PAUSE}s...")
    time.sleep(CYCLE_PAUSE)

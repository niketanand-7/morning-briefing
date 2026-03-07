import yfinance as yf
from src.config import FLAG_THRESHOLD_MINOR, FLAG_THRESHOLD_MAJOR

FUTURES_MAP = {
    "S&P 500": "ES=F",
    "Nasdaq": "NQ=F",
    "Dow": "YM=F",
}


def get_futures():
    results = {}
    for name, symbol in FUTURES_MAP.items():
        try:
            t = yf.Ticker(symbol)
            info = t.info
            price = info.get("regularMarketPrice", 0)
            change = info.get("regularMarketChangePercent", 0)
            results[name] = {"price": price, "change_pct": round(change, 2)}
        except Exception:
            results[name] = {"price": "N/A", "change_pct": "N/A"}
    return results

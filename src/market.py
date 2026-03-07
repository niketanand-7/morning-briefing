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


def get_premarket_data(tickers):
    results = []
    for symbol in tickers:
        try:
            t = yf.Ticker(symbol)
            info = t.info
            pre_price = info.get("preMarketPrice")
            prev_close = info.get("regularMarketPreviousClose", 0)
            if pre_price and prev_close:
                change_pct = ((pre_price - prev_close) / prev_close) * 100
            else:
                pre_price = info.get("regularMarketPrice", 0)
                change_pct = info.get("regularMarketChangePercent", 0)
            results.append({
                "ticker": symbol,
                "price": round(pre_price, 2) if pre_price else 0,
                "change_pct": round(change_pct, 2),
            })
        except Exception:
            results.append({"ticker": symbol, "price": "N/A", "change_pct": "N/A"})
    return results


def flag_movers(data):
    for item in data:
        if not isinstance(item["change_pct"], (int, float)):
            item["flag"] = ""
            continue
        pct = abs(item["change_pct"])
        if pct >= FLAG_THRESHOLD_MAJOR:
            direction = "\U0001f534" if item["change_pct"] < 0 else "\U0001f7e2"
            item["flag"] = f"{direction} \u26a0\ufe0f"
        elif pct >= FLAG_THRESHOLD_MINOR:
            direction = "\U0001f534" if item["change_pct"] < 0 else "\U0001f7e2"
            item["flag"] = direction
        else:
            item["flag"] = ""
    return data

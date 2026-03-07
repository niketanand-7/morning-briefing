# src/sentiment.py
import requests
from src.config import PERPLEXITY_API_KEY, FLAG_THRESHOLD_MINOR

PERPLEXITY_URL = "https://api.perplexity.ai/chat/completions"
PERPLEXITY_MODEL = "sonar"


def filter_movers(premarket_data):
    return [
        item for item in premarket_data
        if isinstance(item.get("change_pct"), (int, float))
        and abs(item["change_pct"]) >= FLAG_THRESHOLD_MINOR
    ]


def get_sentiment(ticker, change_pct):
    direction = "up" if change_pct > 0 else "down"
    prompt = (
        f"{ticker} stock is {direction} {abs(change_pct):.1f}% today. "
        f"What is the latest news and market sentiment for {ticker}? "
        f"Reply in exactly one sentence with: Bullish, Bearish, or Neutral, "
        f"followed by a dash and a brief reason (under 15 words)."
    )
    try:
        response = requests.post(
            PERPLEXITY_URL,
            headers={
                "Authorization": f"Bearer {PERPLEXITY_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": PERPLEXITY_MODEL,
                "messages": [
                    {"role": "system", "content": "You are a concise stock market analyst."},
                    {"role": "user", "content": prompt},
                ],
            },
            timeout=15,
        )
        if response.status_code != 200:
            return "Sentiment unavailable"
        data = response.json()
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return "Sentiment unavailable"


def get_all_sentiments(premarket_data):
    movers = filter_movers(premarket_data)
    sentiments = {}
    for item in movers:
        label = get_sentiment(item["ticker"], item["change_pct"])
        sentiments[item["ticker"]] = label
    return sentiments

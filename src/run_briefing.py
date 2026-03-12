# src/run_briefing.py
from src.news import fetch_all_news
from src.market import get_futures, get_premarket_data, flag_movers
from src.sentiment import get_all_sentiments
from src.formatter import format_news_message, format_market_message
from src.config import load_tickers, load_preferences
from src.sender import send_webhook


def build_and_send():
    prefs = load_preferences()
    categories = prefs["news_categories"]

    print(f"Fetching news for: {', '.join(categories)}...")
    news = fetch_all_news(categories=categories)
    news_msg = format_news_message(news)

    print("Fetching market data...")
    tickers_data = load_tickers()
    holdings = tickers_data["holdings"]

    futures = get_futures()
    portfolio = get_premarket_data(holdings)
    portfolio = flag_movers(portfolio)

    print("Getting sentiments for big movers...")
    sentiments = get_all_sentiments(portfolio)
    market_msg = format_market_message(futures, portfolio, sentiments)

    print("Sending to Discord...")
    send_webhook(news_msg)
    send_webhook(market_msg)
    print("Briefing sent!")


if __name__ == "__main__":
    build_and_send()

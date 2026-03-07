# src/formatter.py
from datetime import datetime
from src.news import format_news_section


def format_news_message(news_data):
    today = datetime.now().strftime("%b %d, %Y")
    header = f"{'=' * 30}\nDAILY BRIEFING \u2014 {today}\n{'=' * 30}"

    sections = [
        format_news_section("LOCAL (Loudoun/NoVA)", news_data["local"]["headlines"]),
        format_news_section("VIRGINIA", news_data["state"]["headlines"]),
        format_news_section("FEDERAL/NATIONAL", news_data["federal"]["headlines"]),
        format_news_section("INTERNATIONAL", news_data["international"]["headlines"]),
    ]

    return header + "\n\n" + "\n\n".join(sections)


def format_market_message(futures, portfolio, sentiments):
    header = f"{'=' * 30}\nMARKET OVERVIEW\n{'=' * 30}"

    # Futures line
    futures_parts = []
    for name, data in futures.items():
        if not isinstance(data["change_pct"], (int, float)):
            futures_parts.append(f"{name} N/A")
            continue
        sign = "+" if data["change_pct"] >= 0 else ""
        futures_parts.append(f"{name} {sign}{data['change_pct']}%")
    futures_line = "Futures: " + " | ".join(futures_parts)

    # Portfolio
    portfolio_lines = ["**YOUR PORTFOLIO PRE-MARKET**"]
    for item in portfolio:
        if not isinstance(item["change_pct"], (int, float)):
            portfolio_lines.append(f"  **{item['ticker']}**  N/A")
        else:
            sign = "+" if item["change_pct"] >= 0 else ""
            flag = item.get("flag", "")
            prefix = f"{flag} " if flag else "  "
            portfolio_lines.append(
                f"{prefix}**{item['ticker']}**  ${item['price']}  {sign}{item['change_pct']}%"
            )
        if item["ticker"] in sentiments:
            portfolio_lines.append(f"    \u2192 {sentiments[item['ticker']]}")

    parts = [header, "", futures_line, "", "\n".join(portfolio_lines)]
    return "\n".join(parts)

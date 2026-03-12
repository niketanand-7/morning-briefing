# src/formatter.py
from datetime import datetime
from src.config import ALL_NEWS_CATEGORIES
from src.news import format_news_section

CATEGORY_LABELS = {
    "local": "LOCAL (Loudoun/NoVA)",
    "state": "VIRGINIA",
    "federal": "FEDERAL/NATIONAL",
    "international": "INTERNATIONAL",
}


def format_news_message(news_data):
    today = datetime.now().strftime("%b %d, %Y")
    header = f"{'=' * 30}\nDAILY BRIEFING \u2014 {today}\n{'=' * 30}"

    sections = []
    for cat in ALL_NEWS_CATEGORIES:
        if cat in news_data:
            label = CATEGORY_LABELS[cat]
            sections.append(format_news_section(label, news_data[cat]["headlines"]))

    if not sections:
        return header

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

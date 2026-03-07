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

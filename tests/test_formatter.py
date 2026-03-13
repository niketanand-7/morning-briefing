# tests/test_formatter.py
from unittest.mock import patch
from src.formatter import format_news_message, format_market_message


class TestFormatNewsMessage:
    def _make_news_data(self, local=None, state=None, federal=None, international=None):
        return {
            "local": {"headlines": local or [], "sources": []},
            "state": {"headlines": state or [], "sources": []},
            "federal": {"headlines": federal or [], "sources": []},
            "international": {"headlines": international or [], "sources": []},
        }

    def test_contains_date_header(self):
        news = self._make_news_data()
        with patch("src.formatter.datetime") as mock_dt:
            mock_dt.now.return_value.strftime.return_value = "Mar 07, 2026"
            result = format_news_message(news)
        assert "DAILY BRIEFING" in result
        assert "Mar 07, 2026" in result

    def test_contains_all_four_section_headers(self):
        news = self._make_news_data()
        result = format_news_message(news)
        assert "LOCAL" in result
        assert "VIRGINIA" in result
        assert "FEDERAL" in result
        assert "INTERNATIONAL" in result

    def test_includes_headline_text_and_links(self):
        news = self._make_news_data(
            local=[{"title": "Loudoun Event", "link": "https://ex.com/1", "source": "Patch"}],
            federal=[{"title": "DC News", "link": "https://ex.com/2", "source": "CNN"}],
        )
        result = format_news_message(news)
        assert "Loudoun Event" in result
        assert "DC News" in result
        assert "https://ex.com/1" in result

    def test_handles_all_empty_categories(self):
        news = self._make_news_data()
        result = format_news_message(news)
        assert "No headlines" in result

    def test_renders_only_categories_present_in_data(self):
        news = {
            "federal": {"headlines": [{"title": "DC News", "link": "https://ex.com/1", "source": "NPR"}], "sources": []},
            "international": {"headlines": [{"title": "World News", "link": "https://ex.com/2", "source": "BBC"}], "sources": []},
        }
        result = format_news_message(news)
        assert "FEDERAL" in result
        assert "INTERNATIONAL" in result
        assert "LOCAL" not in result
        assert "VIRGINIA" not in result

    def test_preserves_canonical_category_order(self):
        # Pass categories in reverse order — output should still be canonical
        news = {
            "international": {"headlines": [{"title": "World", "link": "https://ex.com/1", "source": "BBC"}], "sources": []},
            "local": {"headlines": [{"title": "Local", "link": "https://ex.com/2", "source": "Patch"}], "sources": []},
        }
        result = format_news_message(news)
        local_pos = result.index("LOCAL")
        intl_pos = result.index("INTERNATIONAL")
        assert local_pos < intl_pos

    def test_handles_empty_news_data(self):
        result = format_news_message({})
        assert "DAILY BRIEFING" in result
        assert "LOCAL" not in result


class TestFormatMarketMessage:
    def test_contains_market_header(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        result = format_market_message(futures, [], {})
        assert "MARKET OVERVIEW" in result

    def test_contains_futures_data(self):
        futures = {
            "S&P 500": {"price": 5000, "change_pct": 0.3},
            "Nasdaq": {"price": 18000, "change_pct": -0.5},
            "Dow": {"price": 40000, "change_pct": 0.1},
        }
        result = format_market_message(futures, [], {})
        assert "S&P 500" in result
        assert "+0.3%" in result
        assert "Nasdaq" in result
        assert "-0.5%" in result

    def test_contains_portfolio_tickers(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "AAPL", "price": 178.50, "change_pct": 0.8, "flag": ""},
            {"ticker": "GOOGL", "price": 170.0, "change_pct": 1.1, "flag": ""},
        ]
        result = format_market_message(futures, portfolio, {})
        assert "AAPL" in result
        assert "$178.5" in result
        assert "GOOGL" in result

    def test_includes_flags_for_movers(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "TSLA", "price": 305.0, "change_pct": 5.2, "flag": "\U0001f7e2 \u26a0\ufe0f"},
        ]
        result = format_market_message(futures, portfolio, {})
        assert "\U0001f7e2" in result

    def test_inline_sentiment_for_movers(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "TSLA", "price": 305.0, "change_pct": 5.2, "flag": "\U0001f7e2 \u26a0\ufe0f"},
            {"ticker": "AAPL", "price": 178.50, "change_pct": 0.8, "flag": ""},
        ]
        sentiments = {"TSLA": "Bullish - strong delivery numbers"}
        result = format_market_message(futures, portfolio, sentiments)
        assert "Bullish - strong delivery numbers" in result
        # Sentiment should NOT appear for AAPL (no sentiment entry)
        lines = result.split("\n")
        aapl_idx = next(i for i, l in enumerate(lines) if "AAPL" in l)
        # Line after AAPL should not be a sentiment line
        if aapl_idx + 1 < len(lines):
            assert "\u2192" not in lines[aapl_idx + 1] or "AAPL" not in lines[aapl_idx + 1]

    def test_no_sentiment_section_when_empty(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "AAPL", "price": 178.50, "change_pct": 0.8, "flag": ""},
        ]
        result = format_market_message(futures, portfolio, {})
        assert "\u2192" not in result

    def test_handles_na_futures(self):
        futures = {
            "S&P 500": {"price": "N/A", "change_pct": "N/A"},
            "Nasdaq": {"price": 18000, "change_pct": -0.5},
        }
        result = format_market_message(futures, [], {})
        assert "S&P 500 N/A" in result
        assert "Nasdaq" in result
        assert "-0.5%" in result

    def test_handles_na_portfolio_item(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        portfolio = [
            {"ticker": "AAPL", "price": "N/A", "change_pct": "N/A"},
            {"ticker": "GOOGL", "price": 170.0, "change_pct": 1.1, "flag": ""},
        ]
        result = format_market_message(futures, portfolio, {})
        assert "AAPL" in result
        assert "GOOGL" in result
        assert "$170.0" in result

    def test_empty_portfolio(self):
        futures = {"S&P 500": {"price": 5000, "change_pct": 0.3}}
        result = format_market_message(futures, [], {})
        assert "PORTFOLIO" in result

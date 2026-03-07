# tests/test_formatter.py
from unittest.mock import patch
from src.formatter import format_news_message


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

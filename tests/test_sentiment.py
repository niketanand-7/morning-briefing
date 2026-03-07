# tests/test_sentiment.py
from unittest.mock import patch, MagicMock
from src.sentiment import filter_movers, get_sentiment, get_all_sentiments


class TestFilterMovers:
    def test_filters_above_threshold(self):
        data = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 1.0},
            {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
            {"ticker": "PLTR", "price": 45.0, "change_pct": -6.0},
        ]
        result = filter_movers(data)
        tickers = [r["ticker"] for r in result]
        assert "TSLA" in tickers
        assert "PLTR" in tickers
        assert "AAPL" not in tickers

    def test_returns_empty_when_no_movers(self):
        data = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 0.5},
            {"ticker": "MSFT", "price": 400.0, "change_pct": -1.2},
        ]
        result = filter_movers(data)
        assert result == []


class TestGetSentiment:
    @patch("src.sentiment.requests.post")
    def test_returns_sentiment_for_mover(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "Bullish — Robotaxi launch hype driving momentum"}}
            ]
        }
        mock_post.return_value = mock_response

        result = get_sentiment("TSLA", 4.5)
        assert "Bullish" in result
        assert "TSLA" not in result  # function returns just the label, caller adds ticker
        mock_post.assert_called_once()

    @patch("src.sentiment.requests.post")
    def test_returns_fallback_on_api_error(self, mock_post):
        mock_post.side_effect = Exception("API timeout")

        result = get_sentiment("TSLA", 4.5)
        assert "unavailable" in result.lower()

    @patch("src.sentiment.requests.post")
    def test_returns_fallback_on_bad_status(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.json.return_value = {}
        mock_post.return_value = mock_response

        result = get_sentiment("TSLA", 4.5)
        assert "unavailable" in result.lower()


class TestGetAllSentiments:
    @patch("src.sentiment.requests.post")
    def test_queries_only_movers(self, mock_post):
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {"message": {"content": "Bullish — Strong earnings beat"}}
            ]
        }
        mock_post.return_value = mock_response

        premarket = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 0.5},
            {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
            {"ticker": "PLTR", "price": 45.0, "change_pct": -6.0},
        ]
        result = get_all_sentiments(premarket)
        assert "TSLA" in result
        assert "PLTR" in result
        assert "AAPL" not in result
        assert mock_post.call_count == 2

    @patch("src.sentiment.requests.post")
    def test_returns_empty_when_no_movers(self, mock_post):
        premarket = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 0.5},
        ]
        result = get_all_sentiments(premarket)
        assert result == {}
        mock_post.assert_not_called()

# tests/test_market.py
from unittest.mock import patch, MagicMock
from src.market import get_futures, get_premarket_data


def test_get_futures_returns_all_three():
    mock_ticker = MagicMock()
    mock_ticker.info = {
        "regularMarketPrice": 5000.0,
        "regularMarketChangePercent": 0.5,
    }
    with patch("src.market.yf.Ticker", return_value=mock_ticker):
        result = get_futures()
    assert "S&P 500" in result
    assert "Nasdaq" in result
    assert "Dow" in result


def test_get_futures_returns_price_and_change():
    mock_ticker = MagicMock()
    mock_ticker.info = {
        "regularMarketPrice": 18200.0,
        "regularMarketChangePercent": -1.2,
    }
    with patch("src.market.yf.Ticker", return_value=mock_ticker):
        result = get_futures()
    assert result["Nasdaq"]["price"] == 18200.0
    assert result["Nasdaq"]["change_pct"] == -1.2


def test_get_futures_returns_na_on_failure():
    with patch("src.market.yf.Ticker", side_effect=Exception("API error")):
        result = get_futures()
    for name in result:
        assert result[name]["price"] == "N/A"
        assert result[name]["change_pct"] == "N/A"


def test_get_premarket_data_returns_all_tickers():
    mock_ticker = MagicMock()
    mock_ticker.info = {
        "preMarketPrice": 150.0,
        "regularMarketPreviousClose": 148.0,
    }
    with patch("src.market.yf.Ticker", return_value=mock_ticker):
        result = get_premarket_data(["AAPL", "MSFT"])
    assert len(result) == 2
    assert result[0]["ticker"] == "AAPL"
    assert result[0]["price"] == 150.0
    assert abs(result[0]["change_pct"] - 1.35) < 0.01  # (150-148)/148*100


def test_get_premarket_data_falls_back_to_regular():
    mock_ticker = MagicMock()
    mock_ticker.info = {
        "preMarketPrice": None,
        "regularMarketPrice": 200.0,
        "regularMarketPreviousClose": 195.0,
        "regularMarketChangePercent": 2.56,
    }
    with patch("src.market.yf.Ticker", return_value=mock_ticker):
        result = get_premarket_data(["GOOGL"])
    assert result[0]["price"] == 200.0
    assert result[0]["change_pct"] == 2.56


def test_get_premarket_data_returns_na_on_failure():
    with patch("src.market.yf.Ticker", side_effect=Exception("timeout")):
        result = get_premarket_data(["AAPL"])
    assert result[0]["ticker"] == "AAPL"
    assert result[0]["price"] == "N/A"
    assert result[0]["change_pct"] == "N/A"

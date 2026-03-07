# tests/test_market.py
from unittest.mock import patch, MagicMock
from src.market import get_futures, get_premarket_data, flag_movers
from src.config import FLAG_THRESHOLD_MINOR, FLAG_THRESHOLD_MAJOR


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


class TestFlagMovers:
    def test_no_flag_below_minor_threshold(self):
        data = [{"ticker": "AAPL", "price": 150.0, "change_pct": 1.0}]
        result = flag_movers(data)
        assert result[0]["flag"] == ""

    def test_green_flag_for_positive_minor_move(self):
        data = [{"ticker": "TSLA", "price": 300.0, "change_pct": 4.0}]
        result = flag_movers(data)
        assert "\U0001f7e2" in result[0]["flag"]  # green circle
        assert "\u26a0" not in result[0]["flag"]   # no warning

    def test_red_flag_for_negative_minor_move(self):
        data = [{"ticker": "PLTR", "price": 45.0, "change_pct": -3.5}]
        result = flag_movers(data)
        assert "\U0001f534" in result[0]["flag"]  # red circle
        assert "\u26a0" not in result[0]["flag"]

    def test_green_alert_for_positive_major_move(self):
        data = [{"ticker": "TSLA", "price": 310.0, "change_pct": 6.0}]
        result = flag_movers(data)
        assert "\U0001f7e2" in result[0]["flag"]
        assert "\u26a0" in result[0]["flag"]

    def test_red_alert_for_negative_major_move(self):
        data = [{"ticker": "PLTR", "price": 40.0, "change_pct": -7.0}]
        result = flag_movers(data)
        assert "\U0001f534" in result[0]["flag"]
        assert "\u26a0" in result[0]["flag"]

    def test_mutates_and_returns_original_list(self):
        data = [{"ticker": "AAPL", "price": 150.0, "change_pct": 1.0}]
        result = flag_movers(data)
        assert result is data

    def test_skips_na_change_pct(self):
        data = [
            {"ticker": "AAPL", "price": "N/A", "change_pct": "N/A"},
            {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
        ]
        result = flag_movers(data)
        assert result[0]["flag"] == ""
        assert result[1]["flag"] != ""

    def test_handles_mixed_movers(self):
        data = [
            {"ticker": "AAPL", "price": 150.0, "change_pct": 1.0},
            {"ticker": "TSLA", "price": 300.0, "change_pct": 4.5},
            {"ticker": "PLTR", "price": 40.0, "change_pct": -6.0},
        ]
        result = flag_movers(data)
        assert result[0]["flag"] == ""
        assert result[1]["flag"] != ""
        assert result[2]["flag"] != ""

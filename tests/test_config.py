import json
from unittest.mock import patch
from src.config import load_tickers, save_tickers, load_feeds


def test_load_tickers_returns_holdings(tmp_path):
    tickers_file = tmp_path / "tickers.json"
    tickers_file.write_text(json.dumps({"holdings": ["AAPL", "MSFT"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_tickers()
    assert result == {"holdings": ["AAPL", "MSFT"]}


def test_save_tickers_writes_file(tmp_path):
    tickers_file = tmp_path / "tickers.json"
    tickers_file.write_text("{}")
    data = {"holdings": ["AAPL"]}
    with patch("src.config.CONFIG_DIR", tmp_path):
        save_tickers(data)
    saved = json.loads(tickers_file.read_text())
    assert saved == {"holdings": ["AAPL"]}


def test_load_feeds_returns_categories(tmp_path):
    feeds_file = tmp_path / "rss_feeds.json"
    feeds_file.write_text(json.dumps({
        "local": [{"name": "Test", "url": "https://test.com/rss"}]
    }))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_feeds()
    assert "local" in result
    assert result["local"][0]["name"] == "Test"

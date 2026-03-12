import json
from unittest.mock import patch
from src.config import load_tickers, save_tickers, load_feeds, load_preferences, ALL_NEWS_CATEGORIES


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


def test_load_preferences_returns_categories_from_file(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": ["federal", "international"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ["federal", "international"]


def test_load_preferences_defaults_when_file_missing(tmp_path):
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == list(ALL_NEWS_CATEGORIES)


def test_load_preferences_defaults_when_key_missing(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"other_key": "value"}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == list(ALL_NEWS_CATEGORIES)


def test_load_preferences_defaults_on_invalid_json(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text("not valid json{{{")
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == list(ALL_NEWS_CATEGORIES)


def test_load_preferences_filters_invalid_category_names(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": ["federal", "bogus", "international"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == ["federal", "international"]


def test_load_preferences_defaults_when_not_a_list(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": "federal"}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == list(ALL_NEWS_CATEGORIES)


def test_load_preferences_returns_empty_list_when_all_invalid(tmp_path):
    prefs = tmp_path / "preferences.json"
    prefs.write_text(json.dumps({"news_categories": ["bogus", "nope"]}))
    with patch("src.config.CONFIG_DIR", tmp_path):
        result = load_preferences()
    assert result["news_categories"] == []

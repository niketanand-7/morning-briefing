import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from src.news import (
    fetch_feed,
    fetch_category,
    fetch_all_news,
    deduplicate_headlines,
    format_news_section,
)


def _make_entry(title, link, hours_ago=None):
    """Create a dict mimicking a feedparser entry."""
    entry = {"title": title, "link": link}
    if hours_ago is not None:
        dt = datetime.now() - timedelta(hours=hours_ago)
        entry["published_parsed"] = dt.timetuple()
        entry["published"] = dt.strftime("%a, %d %b %Y %H:%M:%S GMT")
    return entry


def _mock_feed(entries, bozo=0):
    """Create a mock feedparser result."""
    feed = MagicMock()
    feed.entries = entries
    feed.bozo = bozo
    return feed


# --- fetch_feed ---

class TestFetchFeed:
    def test_parses_title_link_and_published(self):
        entries = [
            _make_entry("Headline 1", "https://example.com/1", hours_ago=2),
            _make_entry("Headline 2", "https://example.com/2", hours_ago=5),
        ]
        with patch("src.news.feedparser.parse", return_value=_mock_feed(entries)):
            results = fetch_feed("https://fake.rss")
        assert len(results) == 2
        assert results[0]["title"] == "Headline 1"
        assert results[0]["link"] == "https://example.com/1"
        assert results[0]["published"] is not None

    def test_limits_results_to_max_items(self):
        entries = [
            _make_entry(f"H{i}", f"https://ex.com/{i}", hours_ago=1)
            for i in range(10)
        ]
        with patch("src.news.feedparser.parse", return_value=_mock_feed(entries)):
            results = fetch_feed("https://fake.rss", max_items=3)
        assert len(results) == 3

    def test_filters_stale_entries_beyond_max_age(self):
        entries = [
            _make_entry("Fresh", "https://ex.com/1", hours_ago=2),
            _make_entry("Stale", "https://ex.com/2", hours_ago=30),
            _make_entry("Also Fresh", "https://ex.com/3", hours_ago=12),
        ]
        with patch("src.news.feedparser.parse", return_value=_mock_feed(entries)):
            results = fetch_feed("https://fake.rss", max_items=5, max_age_hours=24)
        titles = [r["title"] for r in results]
        assert "Fresh" in titles
        assert "Also Fresh" in titles
        assert "Stale" not in titles

    def test_falls_back_to_top_n_when_entries_lack_dates(self):
        entries = [
            _make_entry(f"H{i}", f"https://ex.com/{i}")  # no hours_ago => no date
            for i in range(5)
        ]
        with patch("src.news.feedparser.parse", return_value=_mock_feed(entries)):
            results = fetch_feed("https://fake.rss", max_items=3, max_age_hours=24)
        assert len(results) == 3

    def test_handles_entry_missing_title(self):
        entries = [{"link": "https://ex.com/1"}]
        with patch("src.news.feedparser.parse", return_value=_mock_feed(entries)):
            results = fetch_feed("https://fake.rss")
        assert results[0]["title"] == "No title"

    def test_handles_entry_missing_link(self):
        entries = [{"title": "Orphan headline"}]
        with patch("src.news.feedparser.parse", return_value=_mock_feed(entries)):
            results = fetch_feed("https://fake.rss")
        assert results[0]["link"] == ""

    def test_returns_empty_list_on_exception(self):
        with patch("src.news.feedparser.parse", side_effect=Exception("timeout")):
            results = fetch_feed("https://fake.rss")
        assert results == []


# --- deduplicate_headlines ---

class TestDeduplicateHeadlines:
    def test_removes_exact_duplicate_titles(self):
        headlines = [
            {"title": "Big Story", "link": "https://a.com", "source": "CNN"},
            {"title": "Big Story", "link": "https://b.com", "source": "Fox"},
        ]
        assert len(deduplicate_headlines(headlines)) == 1

    def test_removes_case_insensitive_duplicates(self):
        headlines = [
            {"title": "Big Story", "link": "https://a.com", "source": "CNN"},
            {"title": "big story", "link": "https://b.com", "source": "Fox"},
        ]
        assert len(deduplicate_headlines(headlines)) == 1

    def test_keeps_distinct_headlines(self):
        headlines = [
            {"title": "Story A", "link": "https://a.com", "source": "CNN"},
            {"title": "Story B", "link": "https://b.com", "source": "Fox"},
        ]
        assert len(deduplicate_headlines(headlines)) == 2

    def test_preserves_first_occurrence(self):
        headlines = [
            {"title": "Dup", "link": "https://a.com", "source": "CNN"},
            {"title": "Dup", "link": "https://b.com", "source": "Fox"},
        ]
        result = deduplicate_headlines(headlines)
        assert result[0]["source"] == "CNN"

    def test_strips_whitespace_for_comparison(self):
        headlines = [
            {"title": "  Story  ", "link": "https://a.com", "source": "A"},
            {"title": "Story", "link": "https://b.com", "source": "B"},
        ]
        assert len(deduplicate_headlines(headlines)) == 1


# --- fetch_category ---

class TestFetchCategory:
    def test_aggregates_multiple_feeds_with_source_tag(self):
        feeds_config = {
            "local": [
                {"name": "Patch Ashburn", "url": "https://patch.com/rss"},
                {"name": "Loudoun Now", "url": "https://loudounnow.com/feed"},
            ]
        }
        entries_a = [_make_entry("Ashburn Event", "https://ex.com/1", hours_ago=1)]
        entries_b = [_make_entry("Loudoun Event", "https://ex.com/2", hours_ago=1)]

        def mock_parse(url):
            if "patch" in url:
                return _mock_feed(entries_a)
            return _mock_feed(entries_b)

        with patch("src.news.load_feeds", return_value=feeds_config), \
             patch("src.news.feedparser.parse", side_effect=mock_parse):
            result = fetch_category("local", max_per_feed=3)
        sources_in_headlines = {h["source"] for h in result["headlines"]}
        assert "Patch Ashburn" in sources_in_headlines
        assert "Loudoun Now" in sources_in_headlines
        assert len(result["headlines"]) == 2

    def test_tracks_source_status_ok_and_error(self):
        feeds_config = {
            "local": [
                {"name": "Good Feed", "url": "https://good.com/rss"},
                {"name": "Bad Feed", "url": "https://bad.com/rss"},
            ]
        }
        good_entries = [_make_entry("News", "https://ex.com/1", hours_ago=1)]

        def mock_parse(url):
            if "good" in url:
                return _mock_feed(good_entries)
            raise Exception("Feed down")

        with patch("src.news.load_feeds", return_value=feeds_config), \
             patch("src.news.feedparser.parse", side_effect=mock_parse):
            result = fetch_category("local")
        sources = {s["name"]: s for s in result["sources"]}
        assert sources["Good Feed"]["status"] == "ok"
        assert sources["Good Feed"]["count"] == 1
        assert sources["Bad Feed"]["status"] == "error"
        assert sources["Bad Feed"]["count"] == 0

    def test_returns_empty_for_unknown_category(self):
        with patch("src.news.load_feeds", return_value={"local": []}):
            result = fetch_category("nonexistent")
        assert result["headlines"] == []
        assert result["sources"] == []

    def test_deduplicates_across_feeds_in_same_category(self):
        feeds_config = {
            "federal": [
                {"name": "CNN", "url": "https://cnn.com/rss"},
                {"name": "Fox", "url": "https://fox.com/rss"},
            ]
        }
        same_entry = [_make_entry("Breaking: Major Event", "https://ex.com/1", hours_ago=1)]
        with patch("src.news.load_feeds", return_value=feeds_config), \
             patch("src.news.feedparser.parse", return_value=_mock_feed(same_entry)):
            result = fetch_category("federal", max_per_feed=3)
        assert len(result["headlines"]) == 1


# --- fetch_all_news ---

class TestFetchAllNews:
    def test_returns_all_four_categories(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [], "sources": []}
            result = fetch_all_news()
        assert set(result.keys()) == {"local", "state", "federal", "international"}

    def test_fetches_only_requested_categories(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [], "sources": []}
            result = fetch_all_news(categories=["federal", "international"])
        assert set(result.keys()) == {"federal", "international"}

    def test_uses_correct_max_per_feed_per_category(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [], "sources": []}
            fetch_all_news(categories=["local", "federal"])
        calls = {c.args[0]: c.kwargs.get("max_per_feed", c.args[1] if len(c.args) > 1 else 3) for c in mock_cat.call_args_list}
        assert calls["local"] == 3
        assert calls["federal"] == 2

    def test_defaults_to_all_categories_when_none(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [], "sources": []}
            result = fetch_all_news(categories=None)
        assert set(result.keys()) == {"local", "state", "federal", "international"}

    def test_empty_categories_returns_empty_dict(self):
        with patch("src.news.fetch_category") as mock_cat:
            result = fetch_all_news(categories=[])
        mock_cat.assert_not_called()
        assert result == {}

    def test_each_category_has_headlines_and_sources_keys(self):
        with patch("src.news.fetch_category") as mock_cat:
            mock_cat.return_value = {"headlines": [{"title": "X"}], "sources": []}
            result = fetch_all_news()
        for cat in result.values():
            assert "headlines" in cat
            assert "sources" in cat


# --- format_news_section ---

class TestFormatNewsSection:
    def test_includes_section_title_and_sources(self):
        headlines = [
            {"title": "Big Thing", "link": "https://cnn.com/1", "source": "CNN"},
            {"title": "Other Event", "link": "https://fox.com/1", "source": "Fox News"},
        ]
        result = format_news_section("FEDERAL/NATIONAL", headlines)
        assert "FEDERAL/NATIONAL" in result
        assert "Big Thing" in result
        assert "CNN" in result
        assert "Fox News" in result

    def test_shows_no_headlines_message_when_empty(self):
        result = format_news_section("LOCAL", [])
        assert "LOCAL" in result
        assert "No headlines" in result

    def test_formats_as_markdown_links(self):
        headlines = [
            {"title": "Test", "link": "https://example.com", "source": "Src"},
        ]
        result = format_news_section("TEST", headlines)
        assert "[Test]" in result
        assert "(https://example.com)" in result

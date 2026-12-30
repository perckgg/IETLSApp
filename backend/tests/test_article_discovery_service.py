from datetime import date

from backend.src.app.services.article_discovery_service import (
    is_podcast_like,
    is_within_date_range,
    mark_imported_articles,
    normalize_discovered_url,
    parse_feed,
    source_from_url,
)
from backend.src.app.models.article import DiscoveredArticle


def test_parse_rss_feed_items() -> None:
    xml = """
    <rss version="2.0">
      <channel>
        <item>
          <title>Clean energy investment rises</title>
          <link>https://example.com/clean-energy</link>
          <description>Governments invest in renewable energy.</description>
          <pubDate>Thu, 21 May 2026 10:00:00 GMT</pubDate>
        </item>
      </channel>
    </rss>
    """

    items = parse_feed(xml, "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml")

    assert len(items) == 1
    assert items[0].title == "Clean energy investment rises"
    assert items[0].source_name == "BBC"
    assert items[0].url == "https://example.com/clean-energy"


def test_article_discovery_filters_by_published_date() -> None:
    xml = """
    <rss version="2.0">
      <channel>
        <item>
          <title>Clean energy investment rises</title>
          <link>https://example.com/clean-energy</link>
          <description>Governments invest in renewable energy.</description>
          <pubDate>Thu, 21 May 2026 10:00:00 GMT</pubDate>
        </item>
      </channel>
    </rss>
    """
    item = parse_feed(xml, "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml")[0]

    assert is_within_date_range(item, date(2026, 5, 20), date(2026, 5, 21))
    assert not is_within_date_range(item, date(2026, 5, 22), date(2026, 5, 23))


def test_source_names_for_added_publications() -> None:
    assert source_from_url("https://www.economist.com/science-and-technology/rss.xml") == "The Economist"
    assert source_from_url("https://www.newscientist.com/feed/home/") == "New Scientist"
    assert source_from_url("https://rss.sciam.com/ScientificAmerican-Global") == "Scientific American"
    assert source_from_url("https://www.nationalgeographic.com/rss/index.rss") == "National Geographic"
    assert source_from_url("https://theconversation.com/global/articles.atom") == "The Conversation"
    assert source_from_url("https://www.technologyreview.com/feed/") == "MIT Technology Review"


def test_normalize_discovered_url_rewrites_bbc_dot_com() -> None:
    url = "https://www.bbc.com/news/articles/example?at_medium=RSS"

    assert normalize_discovered_url(url) == "https://www.bbc.co.uk/news/articles/example?at_medium=RSS"


def test_parse_feed_filters_podcast_items() -> None:
    xml = """
    <rss version="2.0">
      <channel>
        <item>
          <title>Are robots nearing their ChatGPT moment? - podcast</title>
          <link>https://example.com/robot-podcast</link>
          <description>Listen to the latest episode.</description>
          <pubDate>Thu, 21 May 2026 10:00:00 GMT</pubDate>
        </item>
        <item>
          <title>Clean energy investment rises</title>
          <link>https://example.com/clean-energy</link>
          <description>Governments invest in renewable energy.</description>
          <pubDate>Thu, 21 May 2026 10:00:00 GMT</pubDate>
        </item>
      </channel>
    </rss>
    """

    items = parse_feed(xml, "https://www.theguardian.com/environment/rss")

    assert len(items) == 1
    assert items[0].title == "Clean energy investment rises"
    assert is_podcast_like("Daily news podcast", "https://example.com/news")


def test_mark_imported_articles_sets_read_and_analyzed_flags() -> None:
    discovered = [
        DiscoveredArticle(
            title="Imported article",
            url="https://www.bbc.com/news/articles/example",
            source_name="BBC",
        )
    ]
    imported = [
        {
            "id": "11111111-1111-1111-1111-111111111111",
            "source_url": "https://www.bbc.co.uk/news/articles/example",
            "level_label": "C1",
            "estimated_ielts_band": 7.5,
        }
    ]

    marked = mark_imported_articles(discovered, imported)

    assert marked[0].is_imported
    assert marked[0].is_analyzed
    assert str(marked[0].imported_article_id) == "11111111-1111-1111-1111-111111111111"

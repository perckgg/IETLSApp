import asyncio
import json
import logging
import re
from datetime import UTC, date, datetime, time
from html import unescape
from urllib.parse import urlparse, urlunparse
from xml.etree import ElementTree

import httpx

from backend.src.app.core.config import get_settings
from backend.src.app.models.article import DiscoveredArticle
from backend.src.app.services.ai_provider_service import AIProviderService

_client = None
_client_loop = None


def _get_client() -> httpx.AsyncClient:
    global _client, _client_loop
    try:
        current_loop = asyncio.get_running_loop()
    except RuntimeError:
        current_loop = None

    if _client is None or _client_loop is not current_loop:
        settings = get_settings()
        _client = httpx.AsyncClient(
            timeout=20.0,
            follow_redirects=True,
            limits=httpx.Limits(max_connections=50, max_keepalive_connections=20),
            verify=settings.verify_ssl,
        )
        _client_loop = current_loop
    return _client

logger = logging.getLogger(__name__)


CORE_NEWS_FEEDS = {
    "BBC": "https://feeds.bbci.co.uk/news/rss.xml",
    "The Guardian": "https://www.theguardian.com/world/rss",
}

PREMIUM_SOURCE_FEEDS = {
    "The Economist": [
        "https://www.economist.com/science-and-technology/rss.xml",
        "https://www.economist.com/finance-and-economics/rss.xml",
        "https://www.economist.com/business/rss.xml",
    ],
    "New Scientist": ["https://www.newscientist.com/feed/home/"],
    "Scientific American": ["https://rss.sciam.com/ScientificAmerican-Global"],
    "National Geographic": ["https://www.nationalgeographic.com/rss/index.rss"],
    "The Conversation": [
        "https://theconversation.com/global/articles.atom",
        "https://theconversation.com/us/articles.atom",
    ],
    "MIT Technology Review": [
        "https://www.technologyreview.com/feed/",
        "https://www.technologyreview.com/stories.rss",
    ],
}

GENERAL_PREMIUM_FEEDS = [
    feed
    for feeds in PREMIUM_SOURCE_FEEDS.values()
    for feed in feeds
]

SCIENCE_PREMIUM_FEEDS = [
    "https://www.economist.com/science-and-technology/rss.xml",
    "https://www.newscientist.com/feed/home/",
    "https://rss.sciam.com/ScientificAmerican-Global",
]

TECH_PREMIUM_FEEDS = [
    "https://www.economist.com/science-and-technology/rss.xml",
    "https://www.technologyreview.com/feed/",
    "https://www.technologyreview.com/stories.rss",
    "https://theconversation.com/us/technology/articles.atom",
]

BUSINESS_PREMIUM_FEEDS = [
    "https://www.economist.com/finance-and-economics/rss.xml",
    "https://www.economist.com/business/rss.xml",
    "https://theconversation.com/us/business/articles.atom",
]


TOPIC_FEEDS: dict[str, list[str]] = {
    "Environment": [
        "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
        "https://www.theguardian.com/environment/rss",
        "https://theconversation.com/us/environment/articles.atom",
        "https://www.nationalgeographic.com/rss/index.rss",
    ],
    "Education": [
        "https://www.theguardian.com/education/rss",
        "https://feeds.bbci.co.uk/news/education/rss.xml",
        "https://theconversation.com/us/education/articles.atom",
    ],
    "Health": [
        "https://feeds.bbci.co.uk/news/health/rss.xml",
        "https://www.theguardian.com/society/health/rss",
        "https://theconversation.com/us/health/articles.atom",
    ],
    "Technology": [
        "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "https://www.theguardian.com/technology/rss",
        *TECH_PREMIUM_FEEDS,
    ],
    "Work & Business": [
        "https://feeds.bbci.co.uk/news/business/rss.xml",
        "https://www.theguardian.com/business/rss",
        *BUSINESS_PREMIUM_FEEDS,
    ],
    "Economy": [
        "https://www.theguardian.com/business/economics/rss",
        "https://www.economist.com/finance-and-economics/rss.xml",
    ],
    "Society & Culture": [
        "https://www.theguardian.com/society/rss",
        "https://www.economist.com/culture/rss.xml",
        "https://theconversation.com/us/arts/articles.atom",
    ],
    "Science": [
        "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
        "https://www.theguardian.com/science/rss",
        *SCIENCE_PREMIUM_FEEDS,
    ],
    "Travel & Transport": [
        "https://www.theguardian.com/travel/rss",
        "https://www.theguardian.com/uk/transport/rss",
    ],
    "Crime & Law": [
        "https://www.theguardian.com/law/rss",
        "https://www.theguardian.com/uk/crime/rss",
    ],
    "Media & Advertising": [
        "https://www.theguardian.com/media/rss",
        "https://www.theguardian.com/media/advertising/rss",
    ],
    "Urbanisation": [
        "https://www.theguardian.com/cities/rss",
        "https://theconversation.com/us/urban-planning/articles.atom",
    ],
    "Globalisation": [
        "https://theconversation.com/global/articles.atom",
    ],
    "History & Archaeology": [
        "https://www.theguardian.com/science/archaeology/rss",
        "https://theconversation.com/us/archaeology/articles.atom",
    ],
    "Animals & Conservation": [
        "https://www.theguardian.com/environment/conservation/rss",
        "https://www.theguardian.com/environment/animals/rss",
        "https://www.nationalgeographic.com/rss/index.rss",
    ],
    "Other": [
        "https://feeds.bbci.co.uk/news/rss.xml",
        "https://www.theguardian.com/world/rss",
        "https://www.economist.com/international/rss.xml",
        *GENERAL_PREMIUM_FEEDS,
    ],
}


class ArticleDiscoveryService:
    async def discover(
        self,
        topic: str,
        limit: int = 12,
        from_date: date | None = None,
        to_date: date | None = None,
        imported_articles: list[dict] | None = None,
    ) -> list[DiscoveredArticle]:
        feeds = TOPIC_FEEDS.get(topic) or TOPIC_FEEDS["Other"]
        articles: list[DiscoveredArticle] = []

        async def fetch_feed(feed_url: str) -> list[DiscoveredArticle]:
            client = _get_client()
            try:
                response = await client.get(feed_url, headers={"User-Agent": "IELTSReadingCoach/1.0"})
                response.raise_for_status()
                return parse_feed(response.text, feed_url)
            except (httpx.HTTPError, ElementTree.ParseError):
                return []

        results = await asyncio.gather(*[fetch_feed(url) for url in feeds])
        for result in results:
            articles.extend(result)

        unique: dict[str, DiscoveredArticle] = {}
        for article in articles:
            if not is_within_date_range(article, from_date, to_date):
                continue
            unique.setdefault(article.url, article)
        discovered = sorted(unique.values(), key=sort_key, reverse=True)
        if topic != "Other" and discovered:
            discovered = await self._filter_by_topic_ai(discovered, topic, limit)
        else:
            discovered = discovered[:limit]

        return mark_imported_articles(discovered, imported_articles or [])

    async def _filter_by_topic_ai(self, articles: list[DiscoveredArticle], topic: str, limit: int) -> list[DiscoveredArticle]:
        candidates = articles[:40]
        if not candidates:
            return articles[:limit]

        articles_json = [
            {"id": i, "title": a.title, "summary": a.summary or ""}
            for i, a in enumerate(candidates)
        ]

        system_prompt = (
            f"You are an AI that filters articles for relevance to a specific topic.\n"
            f"Topic: {topic}\n\n"
            f"Instructions:\n"
            f"1. Evaluate each article to determine if it is primarily about the topic '{topic}'.\n"
            f"2. Return a JSON object with a single key 'relevant_ids' containing a list of integer IDs of the relevant articles.\n"
            f"Only include an ID if the article is clearly related to the topic.\n"
            f"Respond with ONLY valid JSON."
        )
        user_prompt = json.dumps(articles_json)

        try:
            ai_service = AIProviderService()
            result = await ai_service.complete_json(system_prompt, user_prompt, max_tokens=1024)
            relevant_ids = set(result.get("relevant_ids", []))
            filtered = [candidates[i] for i in range(len(candidates)) if i in relevant_ids]
            
            if len(filtered) < limit // 2:
                # Fallback if AI filters too aggressively and returns very few results
                return candidates[:limit]
            
            return filtered[:limit]
        except Exception as e:
            logger.error(f"Error filtering articles by AI: {e}")
            return candidates[:limit]


def parse_feed(xml_text: str, feed_url: str) -> list[DiscoveredArticle]:
    root = ElementTree.fromstring(xml_text)
    if root.tag.endswith("rss"):
        items = root.findall(".//channel/item")
    else:
        items = root.findall(".//{*}entry")

    source_name = source_from_url(feed_url)
    articles: list[DiscoveredArticle] = []
    for item in items:
        title = clean_text(find_text(item, ["title"]))
        link = normalize_discovered_url(find_link(item))
        summary = clean_text(find_text(item, ["description", "summary"]))
        if not title or not link:
            continue
        if is_podcast_like(title=title, url=link, summary=summary):
            continue
        articles.append(
            DiscoveredArticle(
                title=title,
                url=link,
                source_name=source_name,
                published_at=find_text(item, ["pubDate", "published", "updated"]),
                summary=summary,
            )
        )
    return articles


def find_text(item: ElementTree.Element, tags: list[str]) -> str | None:
    for tag in tags:
        found = item.find(tag)
        if found is None:
            found = item.find(f"{{*}}{tag}")
        if found is not None and found.text:
            return found.text
    return None


def find_link(item: ElementTree.Element) -> str | None:
    link_text = find_text(item, ["link"])
    if link_text:
        return link_text.strip()
    link = item.find("{*}link")
    if link is not None:
        href = link.attrib.get("href")
        if href:
            return href
    return None


def clean_text(value: str | None) -> str:
    text = unescape(value or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(text.split())


def source_from_url(url: str) -> str:
    host = urlparse(url).netloc.removeprefix("www.")
    if "bbc" in host:
        return "BBC"
    if "guardian" in host:
        return "The Guardian"
    if "economist" in host:
        return "The Economist"
    if "newscientist" in host:
        return "New Scientist"
    if "sciam" in host or "scientificamerican" in host:
        return "Scientific American"
    if "nationalgeographic" in host:
        return "National Geographic"
    if "theconversation" in host:
        return "The Conversation"
    if "technologyreview" in host:
        return "MIT Technology Review"
    return host or "RSS"


def normalize_discovered_url(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(url.strip())
    if parsed.netloc.lower() in {"www.bbc.com", "bbc.com"}:
        return urlunparse(parsed._replace(netloc="www.bbc.co.uk"))
    return url.strip()


def is_podcast_like(title: str, url: str, summary: str | None = None) -> bool:
    text = " ".join([title, summary or "", url]).lower()
    podcast_markers = [
        "podcast",
        "/podcasts/",
        "/podcast/",
        "listen:",
        "listen to",
        "audio edition",
        "the audio long read",
    ]
    return any(marker in text for marker in podcast_markers)


def mark_imported_articles(
    discovered: list[DiscoveredArticle],
    imported_articles: list[dict],
) -> list[DiscoveredArticle]:
    imported_by_url = {
        normalize_url_key(article.get("source_url")): article
        for article in imported_articles
        if article.get("source_url")
    }
    marked: list[DiscoveredArticle] = []
    for article in discovered:
        imported = imported_by_url.get(normalize_url_key(article.url))
        if not imported:
            marked.append(article)
            continue
        marked.append(
            article.model_copy(
                update={
                    "is_imported": True,
                    "imported_article_id": imported.get("id"),
                    "is_analyzed": bool(imported.get("level_label") or imported.get("estimated_ielts_band")),
                }
            )
        )
    return marked


def normalize_url_key(url: str | None) -> str:
    if not url:
        return ""
    normalized = normalize_discovered_url(url) or url
    parsed = urlparse(normalized.strip())
    return urlunparse(parsed._replace(fragment="")).rstrip("/")


def sort_key(article: DiscoveredArticle) -> datetime:
    if not article.published_at:
        return datetime.min.replace(tzinfo=UTC)
    try:
        from email.utils import parsedate_to_datetime

        parsed = parsedate_to_datetime(article.published_at)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=UTC)
        return parsed
    except (TypeError, ValueError):
        return datetime.min.replace(tzinfo=UTC)


def is_within_date_range(article: DiscoveredArticle, from_date: date | None, to_date: date | None) -> bool:
    if not from_date and not to_date:
        return True

    published_at = sort_key(article)
    if published_at == datetime.min.replace(tzinfo=UTC):
        return False

    if from_date:
        start = datetime.combine(from_date, time.min, tzinfo=UTC)
        if published_at < start:
            return False
    if to_date:
        end = datetime.combine(to_date, time.max, tzinfo=UTC)
        if published_at > end:
            return False
    return True

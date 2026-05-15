"""RSS/Web fetching and content extraction."""

from __future__ import annotations
import hashlib
import re
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape

import feedparser
import requests
from bs4 import BeautifulSoup

from config import SOURCES

USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
REQUEST_TIMEOUT = 15


def _clean_html(html_content: str) -> str:
    """Strip HTML tags and clean whitespace."""
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, "html.parser")
    text = soup.get_text(separator=" ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _parse_date(date_struct) -> datetime | None:
    """Parse feedparser time struct or string into datetime."""
    if date_struct is None:
        return None
    try:
        if hasattr(date_struct, "tm_year"):
            return datetime(
                date_struct.tm_year, date_struct.tm_mon, date_struct.tm_mday,
                date_struct.tm_hour, date_struct.tm_min, date_struct.tm_sec,
                tzinfo=timezone.utc,
            )
    except (ValueError, AttributeError):
        pass
    return None


def fetch_feed(source: dict) -> list[dict]:
    """Fetch and parse a single RSS feed. Returns list of article dicts."""
    articles = []
    try:
        resp = requests.get(
            source["url"],
            headers={"User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
    except requests.RequestException as e:
        print(f"  [WARN] Failed to fetch {source['name']}: {e}")
        return articles

    feed = feedparser.parse(resp.content)

    for entry in feed.entries[:20]:  # max 20 per source
        title = _clean_html(entry.get("title", ""))
        if not title:
            continue

        link = entry.get("link", "").strip()
        # Normalize URL: strip tracking params
        link = re.sub(r"\?utm_.*", "", link)
        link = re.sub(r"&utm_.*", "", link)

        published = _parse_date(entry.get("published_parsed"))
        if published is None:
            published = _parse_date(entry.get("updated_parsed"))
        if published is None:
            published = datetime.now(timezone.utc)

        summary_html = entry.get("summary", "") or entry.get("description", "")
        summary = _clean_html(summary_html)[:500]

        # Try to get full content if available
        content_html = ""
        if hasattr(entry, "content"):
            for c in entry.content:
                if c.get("type", "").startswith("text/html"):
                    content_html = c.value
                    break
        content = _clean_html(content_html) if content_html else summary

        article_id = hashlib.sha256(f"{link}{title}".encode()).hexdigest()[:16]

        articles.append({
            "id": article_id,
            "title": unescape(title),
            "link": link,
            "source": source["name"],
            "source_tier": source["tier"],
            "base_weight": source["base_weight"],
            "published": published.isoformat(),
            "published_ts": published.timestamp(),
            "summary": unescape(summary)[:500],
            "content": unescape(content)[:2000],
        })

    print(f"  [OK] {source['name']}: {len(articles)} articles")
    return articles


def fetch_all() -> list[dict]:
    """Fetch all configured RSS feeds. Returns combined list of articles."""
    all_articles = []
    for source in SOURCES:
        time.sleep(0.3)  # polite delay
        articles = fetch_feed(source)
        all_articles.extend(articles)
    # Sort by published time descending
    all_articles.sort(key=lambda a: a["published_ts"], reverse=True)
    return all_articles

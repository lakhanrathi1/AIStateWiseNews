from __future__ import annotations

import hashlib
import re
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urlsplit, urlunsplit

try:
    from bs4 import BeautifulSoup
except ImportError:  # pragma: no cover - exercised only when optional dependency is missing.
    BeautifulSoup = None

from statewise_news.models import Article, RawFeedItem


MULTISPACE_RE = re.compile(r"\s+")


class _HTMLStripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data:
            self._parts.append(data)

    def get_text(self) -> str:
        return " ".join(self._parts)


def strip_html(value: str) -> str:
    if not value:
        return ""
    raw = unescape(value)
    if BeautifulSoup is not None:
        text = BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
    else:
        stripper = _HTMLStripper()
        stripper.feed(raw)
        text = stripper.get_text()
    return MULTISPACE_RE.sub(" ", text).strip()


def canonicalize_url(url: str) -> str:
    if not url:
        return ""
    split = urlsplit(url.strip())
    return urlunsplit((split.scheme.lower(), split.netloc.lower(), split.path, "", ""))


def detect_language(raw_item: RawFeedItem) -> str:
    if raw_item.source_language:
        return raw_item.source_language
    text = f"{raw_item.title} {raw_item.summary}"
    return "mixed" if any(ord(char) > 127 for char in text) else "en"


def article_id(url: str, title: str) -> str:
    base = canonicalize_url(url) or title.strip().lower()
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]


def normalize_articles(raw_items: list[RawFeedItem]) -> list[Article]:
    articles: list[Article] = []
    for item in raw_items:
        title = strip_html(item.title)
        summary = strip_html(item.summary)
        url = canonicalize_url(item.url)
        if not title or not url:
            continue
        tags = [item.source_name, item.source_default_state] if item.source_default_state else [item.source_name]
        articles.append(
            Article(
                id=article_id(url, title),
                title=title,
                summary=summary,
                url=url,
                source_name=item.source_name,
                source_feed=item.source_feed,
                published_at=item.published_at,
                detected_states=[],
                primary_state=item.source_default_state,
                language=detect_language(item),
                image_url=item.image_url,
                tags=[tag for tag in tags if tag],
                source_priority=item.source_priority,
            )
        )
    return articles

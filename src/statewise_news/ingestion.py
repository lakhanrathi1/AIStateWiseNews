from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Iterable

import feedparser
import requests

from statewise_news.config import MAX_ARTICLES_PER_FEED
from statewise_news.models import FeedSource, RawFeedItem


USER_AGENT = "statewise-news/1.0 (+local-streamlit-app)"


def _parse_datetime(entry: dict) -> datetime:
    candidate = (
        entry.get("published")
        or entry.get("updated")
        or entry.get("pubDate")
        or entry.get("created")
    )
    if not candidate:
        return datetime.now(timezone.utc)
    try:
        parsed = parsedate_to_datetime(candidate)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, IndexError):
        return datetime.now(timezone.utc)


def _extract_image(entry: dict) -> str | None:
    media = entry.get("media_content") or []
    if media:
        first = media[0]
        if isinstance(first, dict):
            return first.get("url")
    image = entry.get("image") or {}
    if isinstance(image, dict):
        return image.get("href") or image.get("url")
    return None


def fetch_feed(source: FeedSource, timeout: int = 15) -> list[RawFeedItem]:
    response = requests.get(
        source.url,
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
    )
    response.raise_for_status()
    parsed = feedparser.parse(response.content)
    items: list[RawFeedItem] = []
    for entry in parsed.entries[:MAX_ARTICLES_PER_FEED]:
        items.append(
            RawFeedItem(
                source_id=source.id,
                source_name=source.name,
                source_feed=source.url,
                source_priority=source.priority,
                source_default_state=source.default_state,
                source_language=source.language,
                title=(entry.get("title") or "").strip(),
                summary=(entry.get("summary") or entry.get("description") or "").strip(),
                url=(entry.get("link") or "").strip(),
                published_at=_parse_datetime(entry),
                image_url=_extract_image(entry),
                raw=dict(entry),
            )
        )
    return items


def fetch_all_feeds(sources: Iterable[FeedSource]) -> tuple[list[RawFeedItem], list[str]]:
    items: list[RawFeedItem] = []
    errors: list[str] = []
    for source in sources:
        try:
            items.extend(fetch_feed(source))
        except requests.RequestException as exc:
            errors.append(f"{source.name}: {exc}")
    return items, errors


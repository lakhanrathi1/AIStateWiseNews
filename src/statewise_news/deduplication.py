from __future__ import annotations

import re
from collections import defaultdict
from datetime import timedelta
from difflib import SequenceMatcher

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - exercised only when optional dependency is missing.
    class _FuzzFallback:
        @staticmethod
        def ratio(left: str, right: str) -> int:
            return int(SequenceMatcher(None, left, right).ratio() * 100)

    fuzz = _FuzzFallback()

from statewise_news.models import Article
from statewise_news.normalization import canonicalize_url


NORMALIZE_TITLE_RE = re.compile(r"[^a-z0-9 ]+")


def _normalized_title(title: str) -> str:
    compact = NORMALIZE_TITLE_RE.sub(" ", title.lower())
    return " ".join(compact.split())


def deduplicate_articles(articles: list[Article]) -> list[Article]:
    url_seen: set[str] = set()
    buckets: dict[str, list[Article]] = defaultdict(list)
    unique: list[Article] = []

    for article in sorted(articles, key=lambda item: (item.published_at, item.source_priority), reverse=True):
        canonical_url = canonicalize_url(article.url)
        if canonical_url in url_seen:
            continue

        title_key = _normalized_title(article.title)
        duplicates = False
        for existing in buckets[title_key[:24]]:
            close_in_time = abs(existing.published_at - article.published_at) <= timedelta(hours=12)
            similar_title = fuzz.ratio(_normalized_title(existing.title), title_key) >= 94
            if close_in_time and similar_title:
                duplicates = True
                break
        if duplicates:
            continue

        url_seen.add(canonical_url)
        buckets[title_key[:24]].append(article)
        unique.append(article)
    return unique

from __future__ import annotations

import re
from difflib import SequenceMatcher

try:
    from rapidfuzz import fuzz
except ImportError:  # pragma: no cover - exercised only when optional dependency is missing.
    class _FuzzFallback:
        @staticmethod
        def partial_ratio(left: str, right: str) -> int:
            return int(SequenceMatcher(None, left, right).ratio() * 100)

    fuzz = _FuzzFallback()

from statewise_news.models import Article, StateRule


WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z .&-]+")


def _extract_terms(text: str) -> set[str]:
    return {match.group(0).strip().lower() for match in WORD_RE.finditer(text.lower())}


def classify_articles(articles: list[Article], state_rules: list[StateRule]) -> list[Article]:
    for article in articles:
        haystack = f"{article.title} {article.summary}".lower()
        terms = _extract_terms(haystack)
        matches: list[str] = []
        if article.primary_state:
            matches.append(article.primary_state)

        for rule in state_rules:
            if rule.name in matches:
                continue
            alias_hit = any(alias in haystack for alias in rule.aliases)
            fuzzy_hit = any(fuzz.partial_ratio(alias, term) >= 92 for alias in rule.aliases for term in terms)
            if alias_hit or fuzzy_hit:
                matches.append(rule.name)

        article.detected_states = matches
        if not article.primary_state:
            article.primary_state = matches[0] if matches else None
    return articles

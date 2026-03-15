from __future__ import annotations

from statewise_news.classification import classify_articles
from statewise_news.deduplication import deduplicate_articles
from statewise_news.ingestion import fetch_all_feeds
from statewise_news.models import Article, FeedSource, StateRule
from statewise_news.normalization import normalize_articles
from statewise_news.ranking import rank_articles


def refresh_pipeline(
    sources: list[FeedSource],
    state_rules: list[StateRule],
) -> tuple[list[Article], list[str]]:
    raw_items, errors = fetch_all_feeds(sources)
    articles = normalize_articles(raw_items)
    articles = classify_articles(articles, state_rules)
    articles = deduplicate_articles(articles)
    articles = rank_articles(articles)
    return articles, errors


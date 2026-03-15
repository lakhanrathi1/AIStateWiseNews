from __future__ import annotations

from datetime import datetime, timezone

from statewise_news.models import Article


def rank_articles(articles: list[Article]) -> list[Article]:
    now = datetime.now(timezone.utc)
    return sorted(
        articles,
        key=lambda item: (
            item.primary_state is not None,
            item.source_priority,
            -(now - item.published_at).total_seconds(),
        ),
        reverse=True,
    )


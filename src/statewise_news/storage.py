from __future__ import annotations

import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime
from pathlib import Path

from statewise_news.models import Article, StateMetric, StateRule


SCHEMA = """
CREATE TABLE IF NOT EXISTS articles (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    url TEXT NOT NULL,
    source_name TEXT NOT NULL,
    source_feed TEXT NOT NULL,
    published_at TEXT NOT NULL,
    detected_states TEXT NOT NULL,
    primary_state TEXT,
    language TEXT NOT NULL,
    image_url TEXT,
    tags TEXT NOT NULL,
    source_priority INTEGER NOT NULL,
    fetched_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_articles_primary_state ON articles(primary_state);
CREATE INDEX IF NOT EXISTS idx_articles_published_at ON articles(published_at);
"""


class ArticleStore:
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as connection:
            connection.executescript(SCHEMA)

    def store_articles(self, articles: list[Article]) -> None:
        if not articles:
            return
        rows = [article.to_record() for article in articles]
        with sqlite3.connect(self.db_path) as connection:
            connection.executemany(
                """
                INSERT INTO articles (
                    id, title, summary, url, source_name, source_feed, published_at,
                    detected_states, primary_state, language, image_url, tags,
                    source_priority, fetched_at
                ) VALUES (
                    :id, :title, :summary, :url, :source_name, :source_feed, :published_at,
                    :detected_states, :primary_state, :language, :image_url, :tags,
                    :source_priority, :fetched_at
                )
                ON CONFLICT(id) DO UPDATE SET
                    title=excluded.title,
                    summary=excluded.summary,
                    source_name=excluded.source_name,
                    source_feed=excluded.source_feed,
                    published_at=excluded.published_at,
                    detected_states=excluded.detected_states,
                    primary_state=excluded.primary_state,
                    language=excluded.language,
                    image_url=excluded.image_url,
                    tags=excluded.tags,
                    source_priority=excluded.source_priority,
                    fetched_at=excluded.fetched_at
                """,
                rows,
            )

    def query_articles(
        self,
        *,
        state: str | None = None,
        language: str | None = None,
        source_name: str | None = None,
        search: str | None = None,
        days: int = 7,
        include_unmapped: bool = False,
    ) -> list[Article]:
        conditions = ["published_at >= datetime('now', ?)"]
        params: list[object] = [f"-{days} days"]

        if state:
            conditions.append("primary_state = ?")
            params.append(state)
        elif not include_unmapped:
            conditions.append("primary_state IS NOT NULL")

        if language and language != "all":
            conditions.append("language = ?")
            params.append(language)
        if source_name and source_name != "all":
            conditions.append("source_name = ?")
            params.append(source_name)
        if search:
            conditions.append("(title LIKE ? OR summary LIKE ?)")
            pattern = f"%{search}%"
            params.extend([pattern, pattern])

        query = f"""
            SELECT *
            FROM articles
            WHERE {" AND ".join(conditions)}
            ORDER BY published_at DESC, source_priority DESC
        """
        with closing(sqlite3.connect(self.db_path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(query, params).fetchall()
        return [Article.from_record(dict(row)) for row in rows]

    def get_metadata(self) -> tuple[datetime | None, int]:
        with closing(sqlite3.connect(self.db_path)) as connection:
            row = connection.execute(
                "SELECT MAX(fetched_at) AS last_fetch, COUNT(*) AS count FROM articles"
            ).fetchone()
        if not row or not row[0]:
            return None, 0
        return datetime.fromisoformat(row[0]), int(row[1])


def build_state_metrics(articles: list[Article], state_rules: list[StateRule]) -> list[StateMetric]:
    by_state: dict[str, list[Article]] = {}
    for article in articles:
        if not article.primary_state:
            continue
        by_state.setdefault(article.primary_state, []).append(article)

    metrics: list[StateMetric] = []
    for rule in state_rules:
        rows = by_state.get(rule.name, [])
        source_counts = Counter(article.source_name for article in rows)
        latest = max((article.published_at for article in rows), default=None)
        metrics.append(
            StateMetric(
                state=rule.name,
                code=rule.code,
                article_count=len(rows),
                latest_published_at=latest,
                top_sources=[name for name, _ in source_counts.most_common(3)],
                centroid_lat=rule.centroid_lat,
                centroid_lon=rule.centroid_lon,
            )
        )
    return metrics


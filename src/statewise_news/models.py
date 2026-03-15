from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(slots=True)
class FeedSource:
    id: str
    name: str
    url: str
    category: str
    language: str
    domain: str | None = None
    default_state: str | None = None
    priority: int = 0
    active: bool = True
    usage_note: str | None = None


@dataclass(slots=True)
class RawFeedItem:
    source_id: str
    source_name: str
    source_feed: str
    source_priority: int
    source_default_state: str | None
    source_language: str | None
    title: str
    summary: str
    url: str
    published_at: datetime
    image_url: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class Article:
    id: str
    title: str
    summary: str
    url: str
    source_name: str
    source_feed: str
    published_at: datetime
    detected_states: list[str]
    primary_state: str | None
    language: str
    image_url: str | None
    tags: list[str]
    source_priority: int = 0
    fetched_at: datetime = field(default_factory=utc_now)

    def to_record(self) -> dict[str, Any]:
        data = asdict(self)
        data["published_at"] = self.published_at.isoformat()
        data["fetched_at"] = self.fetched_at.isoformat()
        data["detected_states"] = ",".join(self.detected_states)
        data["tags"] = ",".join(self.tags)
        return data

    @classmethod
    def from_record(cls, row: dict[str, Any]) -> "Article":
        return cls(
            id=row["id"],
            title=row["title"],
            summary=row["summary"],
            url=row["url"],
            source_name=row["source_name"],
            source_feed=row["source_feed"],
            published_at=datetime.fromisoformat(row["published_at"]),
            detected_states=[item for item in row["detected_states"].split(",") if item],
            primary_state=row["primary_state"] or None,
            language=row["language"],
            image_url=row["image_url"] or None,
            tags=[item for item in row["tags"].split(",") if item],
            source_priority=row["source_priority"],
            fetched_at=datetime.fromisoformat(row["fetched_at"]),
        )


@dataclass(slots=True)
class StateRule:
    name: str
    code: str
    aliases: list[str]
    centroid_lat: float
    centroid_lon: float


@dataclass(slots=True)
class StateMetric:
    state: str
    code: str
    article_count: int
    latest_published_at: datetime | None
    top_sources: list[str]
    centroid_lat: float
    centroid_lon: float

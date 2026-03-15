from __future__ import annotations

from pathlib import Path

import yaml

from statewise_news.models import FeedSource, StateRule


def _load_yaml(path: Path) -> dict | list:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_sources(path: Path) -> list[FeedSource]:
    payload = _load_yaml(path)
    return [FeedSource(**row) for row in payload if row.get("active", True)]


def load_state_rules(path: Path) -> list[StateRule]:
    payload = _load_yaml(path)
    state_items = payload.get("states", []) + payload.get("union_territories", [])
    rules: list[StateRule] = []
    for item in state_items:
        lat, lon = item["centroid"]
        rules.append(
            StateRule(
                name=item["name"],
                code=item["code"],
                aliases=[alias.lower() for alias in item["aliases"]],
                centroid_lat=lat,
                centroid_lon=lon,
            )
        )
    return rules


from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT_DIR / "config"
DATA_DIR = ROOT_DIR / "data"
DB_PATH = DATA_DIR / "app.db"

SOURCES_PATH = CONFIG_DIR / "sources.yaml"
STATES_PATH = CONFIG_DIR / "states.yaml"

CACHE_TTL_MINUTES = 30
MAX_ARTICLES_PER_FEED = 40


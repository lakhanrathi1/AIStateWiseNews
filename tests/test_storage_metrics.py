from datetime import datetime, timezone
import tempfile
import unittest
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from statewise_news.models import Article, StateRule
from statewise_news.storage import ArticleStore, build_state_metrics


class StorageMetricsTests(unittest.TestCase):
    def test_build_state_metrics_counts_articles(self):
        articles = [
            Article(
                id="1",
                title="Story",
                summary="Summary",
                url="https://example.com/story",
                source_name="Example One",
                source_feed="feed-1",
                published_at=datetime.now(timezone.utc),
                detected_states=["Karnataka"],
                primary_state="Karnataka",
                language="en",
                image_url=None,
                tags=[],
            ),
            Article(
                id="2",
                title="Another",
                summary="Summary",
                url="https://example.com/story-2",
                source_name="Example Two",
                source_feed="feed-2",
                published_at=datetime.now(timezone.utc),
                detected_states=["Karnataka"],
                primary_state="Karnataka",
                language="en",
                image_url=None,
                tags=[],
            ),
        ]
        rules = [StateRule("Karnataka", "KA", ["karnataka"], 12.0, 77.0)]
        metrics = build_state_metrics(articles, rules)
        self.assertEqual(metrics[0].article_count, 2)
        self.assertEqual(set(metrics[0].top_sources), {"Example One", "Example Two"})

    def test_store_round_trip(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            store = ArticleStore(Path(tmpdir) / "app.db")
            article = Article(
                id="1",
                title="Story",
                summary="Summary",
                url="https://example.com/story",
                source_name="Example",
                source_feed="feed-1",
                published_at=datetime.now(timezone.utc),
                detected_states=["Delhi"],
                primary_state="Delhi",
                language="en",
                image_url=None,
                tags=["Delhi"],
            )
            store.store_articles([article])
            rows = store.query_articles(days=30)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0].primary_state, "Delhi")


if __name__ == "__main__":
    unittest.main()

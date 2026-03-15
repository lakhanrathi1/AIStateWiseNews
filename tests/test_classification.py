import unittest
from datetime import datetime, timezone
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from statewise_news.classification import classify_articles
from statewise_news.models import Article, StateRule


class ClassificationTests(unittest.TestCase):
    def test_feed_default_state_has_priority(self):
        article = Article(
            id="1",
            title="Bengaluru startup policy announced",
            summary="Karnataka unveils a new policy in Bengaluru.",
            url="https://example.com/karnataka-story",
            source_name="Example",
            source_feed="https://example.com/rss",
            published_at=datetime.now(timezone.utc),
            detected_states=[],
            primary_state="Karnataka",
            language="en",
            image_url=None,
            tags=[],
        )
        rules = [
            StateRule("Karnataka", "KA", ["karnataka", "bengaluru"], 0, 0),
            StateRule("Tamil Nadu", "TN", ["tamil nadu", "chennai"], 0, 0),
        ]

        classified = classify_articles([article], rules)
        self.assertEqual(classified[0].primary_state, "Karnataka")
        self.assertIn("Karnataka", classified[0].detected_states)

    def test_keyword_match_assigns_state(self):
        article = Article(
            id="2",
            title="Flood alert issued in Guwahati",
            summary="Teams deployed across Assam districts.",
            url="https://example.com/assam-story",
            source_name="Example",
            source_feed="https://example.com/rss",
            published_at=datetime.now(timezone.utc),
            detected_states=[],
            primary_state=None,
            language="en",
            image_url=None,
            tags=[],
        )
        rules = [StateRule("Assam", "AS", ["assam", "guwahati"], 0, 0)]

        classified = classify_articles([article], rules)
        self.assertEqual(classified[0].primary_state, "Assam")


if __name__ == "__main__":
    unittest.main()

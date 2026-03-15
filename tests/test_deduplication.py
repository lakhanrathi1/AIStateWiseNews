import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from statewise_news.deduplication import deduplicate_articles
from statewise_news.models import Article


def make_article(article_id: str, title: str, url: str, hours_ago: int) -> Article:
    return Article(
        id=article_id,
        title=title,
        summary="Summary",
        url=url,
        source_name="Example",
        source_feed="https://example.com/rss",
        published_at=datetime.now(timezone.utc) - timedelta(hours=hours_ago),
        detected_states=["Delhi"],
        primary_state="Delhi",
        language="en",
        image_url=None,
        tags=[],
        source_priority=5,
    )


class DeduplicationTests(unittest.TestCase):
    def test_duplicate_url_is_removed(self):
        articles = [
            make_article("1", "Delhi plans new metro route", "https://example.com/a?utm=1", 1),
            make_article("2", "Delhi plans new metro route", "https://example.com/a?utm=2", 2),
        ]
        unique = deduplicate_articles(articles)
        self.assertEqual(len(unique), 1)

    def test_similar_titles_close_in_time_are_removed(self):
        articles = [
            make_article("1", "Maharashtra approves coastal highway project", "https://example.com/a", 1),
            make_article("2", "Maharashtra approves coastal highway projects", "https://example.com/b", 2),
        ]
        unique = deduplicate_articles(articles)
        self.assertEqual(len(unique), 1)


if __name__ == "__main__":
    unittest.main()

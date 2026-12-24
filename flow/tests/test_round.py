"""Tests for what the round over all repositories says."""

import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import round as tour  # noqa: E402

NOW = datetime.datetime(2026, 12, 24, 20, tzinfo=datetime.UTC)


class RoundTest(unittest.TestCase):
    def test_a_pull_request_in_one_line(self):
        request = {"number": 7, "title": "feat: x", "draft": False, "updated_at": "2026-12-24T18:00:00Z", "mergeable_state": "clean"}
        self.assertEqual(tour.state(request, NOW), "#7 feat: x, ready, 2 h without a change")
        late = request | {"draft": True, "updated_at": "2026-12-23T18:00:00Z", "mergeable_state": "dirty"}
        self.assertEqual(tour.state(late, NOW), "#7 feat: x, draft, 26 h without a change, CONFLICT with dev, ASK its owner")


if __name__ == "__main__":
    unittest.main()

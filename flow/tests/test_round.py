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

    def test_branches_that_nobody_removed(self):
        self.assertEqual(tour.left_branches(["HEAD", "dev", "main", "feat/x"], ["feat/x"]), [])
        found = tour.left_branches(["dev", "ci/a", "ci/b", "feat/x"], ["feat/x"], lengths=1)
        self.assertEqual(found, ["branches without an open pull request (2): ci/a and 1 more. Whoever made one removes it"])

    def test_an_issue_that_was_settled_and_is_open(self):
        merged = [("kovar", {"number": 9, "body": "Fixes #3, part of #4.\nCloses kovar-run/std#5"}), ("std", {"number": 2, "body": None})]
        self.assertEqual(tour.settled(merged, {3, 4, 5}, "kovar"), ["issue #3 is open, and kovar#9 is merged and says that it settles it"])
        self.assertEqual(tour.settled(merged, {5}, "std"), ["issue #5 is open, and kovar#9 is merged and says that it settles it"])


if __name__ == "__main__":
    unittest.main()

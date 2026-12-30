"""Tests for the two queues of builders and testers."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import lanes  # noqa: E402


def request(number, draft=False, body="", label=None, mergeable="MERGEABLE"):
    labels = [{"name": label}] if label else []
    return {"number": number, "title": "t", "isDraft": draft, "mergeable": mergeable, "labels": labels, "body": body}


def numbers(lane):
    return [entry["number"] for entry, _ in lane]


class LanesTest(unittest.TestCase):
    def test_a_draft_is_the_builders_and_a_ready_one_the_testers(self):
        builder, tester = lanes.lanes("std", [request(1, draft=True), request(2)], set())
        self.assertEqual((numbers(builder), numbers(tester)), ([1], [2]))

    def test_a_returned_one_is_the_builders_and_comes_first(self):
        builder, tester = lanes.lanes("std", [request(1, draft=True), request(2, label="returned")], set())
        self.assertEqual((numbers(builder), numbers(tester)), ([2, 1], []))
        self.assertEqual(builder[0][1], ["RETURNED"])

    def test_what_waits_comes_last_until_the_other_is_merged(self):
        both = [request(1, body="Text\nAfter: kovar-run/spec#9, #7\n"), request(2)]
        _, tester = lanes.lanes("std", both, {("spec", 9), ("std", 7)})
        self.assertEqual(numbers(tester), [2, 1])
        self.assertEqual(tester[1][1], ["after spec#9, std#7"])
        self.assertEqual(numbers(lanes.lanes("std", both, set())[1]), [1, 2])

    def test_numbers_of_others_and_an_empty_text_do_not_count(self):
        self.assertEqual(lanes.waits_for(request(1, body="After: other/std#9"), "std", {("std", 9)}), [])
        self.assertEqual(lanes.waits_for(request(1, body=None), "std", {("std", 9)}), [])

    def test_a_conflict_is_said(self):
        _, tester = lanes.lanes("std", [request(1, mergeable="CONFLICTING")], set())
        self.assertEqual(tester[0][1], ["conflict with dev"])


if __name__ == "__main__":
    unittest.main()

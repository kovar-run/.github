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

    def test_faults_come_before_speed_and_the_rest_and_a_decision_is_left_out(self):
        issues = [request(1), request(2, label="speed"), request(3, label="bug"), request(4, label="decision"), request(5, label="safety"), request(6, label="safety")]
        lane = lanes.issues_to_take("std", issues, {("std", 5): ["std#9"], ("spec", 6): ["spec#1"]})
        self.assertEqual(numbers(lane), [6, 3, 2, 1])
        self.assertEqual([notes for _, notes in lane], [["safety"], ["bug"], ["speed"], []])

    def test_one_from_outside_waits_until_it_is_accepted(self):
        def issue(number, author, *labels):
            return {"number": number, "title": "t", "labels": [{"name": label} for label in labels], "author": author}

        issues = [issue(1, {"login": "outside"}, "safety"), issue(2, {"login": "outside"}, "bug", "accepted"),
                  issue(3, {"login": "member"}), issue(4, None, "bug")]
        self.assertEqual([it["number"] for it, _ in lanes.issues_to_take("std", issues, {}, {"member"})], [2, 3])

    def test_a_pull_request_names_the_issues_it_settles(self):
        requests = {"std": [request(9, body="Fixes #7, #8 and kovar-run/kovar#3. See #5.\nPart of #6"), request(10, body=None)], "spec": [request(1, body="closes other/x#4\nIssue: #2")]}
        self.assertEqual(lanes.settled_by(requests), {("std", 7): ["std#9"], ("std", 8): ["std#9"], ("kovar", 3): ["std#9"], ("std", 6): ["std#9"], ("spec", 2): ["spec#1"]})


if __name__ == "__main__":
    unittest.main()

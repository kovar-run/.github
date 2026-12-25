"""Tests for what the background job of the Mac picks, and what it says about it."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mac  # noqa: E402


def head(number, commit, *labels, repository="kovar-run/kovar"):
    return {"number": number, "labels": [{"name": label} for label in labels], "head": {"sha": commit, "repo": {"full_name": repository}}}


class WantedTest(unittest.TestCase):
    def wanted(self, state, files=(), requests=()):
        def run(*command, root=None):
            return "new" if command[1] == "rev-parse" else "\n".join(files)

        with mock.patch.object(mac, "api", lambda path: list(requests)), mock.patch.object(mac, "run", run):
            return mac.wanted("kovar", Path(), state)

    def test_dev_after_a_change_that_matters(self):
        self.assertEqual(self.wanted({}), [("new", None)])
        self.assertEqual(self.wanted({"kovar": "old"}, ["compiler/k10-driver/src/lib.rs"]), [("new", None)])
        self.assertEqual(self.wanted({"kovar": "old"}, ["README.md", "plan/x.md"]), [])
        self.assertEqual(self.wanted({"kovar": "new"}), [])

    def test_what_somebody_asked_for_comes_first(self):
        requests = [head(1, "a", "docs"), head(2, "b", "docs", "macos")]
        self.assertEqual(self.wanted({}, requests=requests), [("b", 2), ("new", None)])

    def test_code_from_a_fork_never_runs(self):
        self.assertEqual(self.wanted({"kovar": "new"}, requests=[head(1, "a", "macos", repository="other/kovar")]), [])


class RunTest(unittest.TestCase):
    def execute(self, *command):
        with tempfile.TemporaryDirectory() as folder, open(Path(folder) / "log", "w", encoding="utf-8") as log:
            return mac.execute([sys.executable, "-c", *command], folder, log)

    def test_a_step(self):
        self.assertIsNone(self.execute("pass"))
        self.assertEqual(self.execute("raise SystemExit(3)"), "ended with 3")

    def test_a_step_that_hangs_is_stopped(self):
        with mock.patch.object(mac, "LIMIT", 0.5):
            self.assertIn("did not end", self.execute("import time; time.sleep(60)"))

    def outcome(self, *answers):
        """What `test` says when the steps of conformance end like this, one after the other."""
        with tempfile.TemporaryDirectory() as folder, open(Path(folder) / "log", "w", encoding="utf-8") as log, \
                mock.patch.object(mac, "run"), mock.patch.object(mac, "PAUSE", 0), \
                mock.patch.dict(mac.TESTS, {"small": {"steps": [["a"], ["b"]]}}), \
                mock.patch.object(mac, "execute", side_effect=answers):
            return mac.test("small", Path(folder), "abc", log)

    def test_a_step_that_fails_runs_once_more(self):
        self.assertEqual(self.outcome(None, None, None), ([], []))
        self.assertEqual(self.outcome(None, "ended with 1", None, None), ([], ["`a` ended with 1 at the first try"]))
        self.assertEqual(self.outcome(None, "ended with 9", "ended with 1", None), (["`a` ended with 1"], []))

    def test_nothing_runs_without_the_packages(self):
        self.assertEqual(self.outcome("ended with 1", "ended with 1"), (["`python3 .dev/flow/packages.py fetch` ended with 1"], []))


class IssueTest(unittest.TestCase):
    def calls(self, failed, entries):
        calls = []

        def api(path, *arguments):
            calls.append((path.removeprefix("repos/kovar-run/kovar/issues").partition("?")[0], *arguments[:2]))
            return entries

        with tempfile.TemporaryDirectory() as folder, mock.patch.object(mac, "api", api):
            log = Path(folder) / "log"
            log.write_text("output", "utf-8")
            mac.issue("kovar", "abc", failed, log)
        return calls[1:]

    def test_the_report_leaves_out_what_passes(self):
        passed = "\nrunning 0 tests\n\ntest result: ok. 0 passed; 0 failed\n...... 87/90\n" * 900
        failed = "running 2 tests\n.a --- FAILED\nthread 'a' panicked at b.rs:1:2:\n  left: 1\n"
        self.assertEqual(mac.telling(failed + passed), ".a --- FAILED\nthread 'a' panicked at b.rs:1:2:\n  left: 1")

    def test_one_issue_that_closes_itself(self):
        there = [{"number": 5, "title": mac.TITLE}]
        self.assertEqual(self.calls(["x"], []), [("", "-X", "POST")])
        self.assertEqual(self.calls(["x"], there), [("/5/comments", "-X", "POST")])
        self.assertEqual(self.calls([], there), [("/5/comments", "-X", "POST"), ("/5", "-X", "PATCH")])
        self.assertEqual(self.calls([], []), [])


class PlanTest(unittest.TestCase):
    def test_the_repositories_exist(self):
        import tomllib
        names = tomllib.loads((mac.Path(mac.__file__).parent / "repositories.toml").read_text("utf-8"))
        for name in [*mac.TESTS, *mac.SOURCES]:
            self.assertIn(name, names)

    def test_launchd_starts_the_clone_of_the_job(self):
        plan = mac.agent()
        self.assertEqual(plan["ProgramArguments"][1:], [str(mac.BASE / "clones/.github/flow/mac.py"), "look"])
        json.dumps(plan)

    def test_the_tools_of_the_system_come_last(self):
        with mock.patch.object(mac.shutil, "which", lambda tool: {"git": "/usr/bin/git", "cargo": "/home/x/.cargo/bin/cargo"}.get(tool, f"/opt/bin/{tool}")):
            path = mac.agent()["EnvironmentVariables"]["PATH"].split(":")
        self.assertEqual(path[-4:], ["/usr/bin", "/bin", "/usr/sbin", "/sbin"])
        self.assertIn("/home/x/.cargo/bin", path)


if __name__ == "__main__":
    unittest.main()

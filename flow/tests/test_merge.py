"""Tests for the tool that checks a pull request here and merges it."""

import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import merge  # noqa: E402

NAME = ["-c", "user.name=T", "-c", "user.email=t@example.com"]


class MergeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.hub, self.root = Path(folder.name) / "kovar-run/std.git", Path(folder.name) / "std"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "dev", self.hub], check=True)
        subprocess.run(["git", "clone", "-q", self.hub, self.root], check=True, capture_output=True)
        self.git("switch", "-q", "-c", "dev")
        (self.root / "check").write_text("#!/bin/sh\nexit $(cat result)\n")
        (self.root / "check").chmod(0o755)
        self.commit("result", "0", "chore: start")
        self.git("push", "-q", "origin", "dev")
        self.git("switch", "-q", "-c", "feat/a")
        (self.root / ".tasks").mkdir()
        (self.root / ".tasks/row").write_text("a")
        self.commit("a", "1", "feat: a\n\nWhat a does.\n\nSigned-off-by: T <t@example.com>")
        self.pull = {"state": "open", "draft": True, "title": "feat: a", "base": {"ref": "dev"}, "head": {"sha": self.head()}}
        self.calls = []

    def git(self, *arguments):
        return subprocess.run(["git", *NAME, *arguments], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, name, text, about):
        (self.root / name).parent.mkdir(exist_ok=True)
        (self.root / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", about)

    def head(self):
        return self.git("rev-parse", "HEAD")

    def merge(self, *arguments):
        real = merge.run

        def run(*command, root=None):
            if command[0] != "gh":
                return real(*command, root=root)
            self.calls.append(command)
            return merge.json.dumps(self.pull)

        output = io.StringIO()
        with mock.patch.object(merge, "run", run), contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = merge.main(["7", "--root", str(self.root), *arguments])
        return code, output.getvalue()

    def merged(self):
        return [call for call in self.calls if any(part.endswith("/merge") for part in call)]

    def test_merges_what_it_checked(self):
        code, output = self.merge()
        self.assertEqual(code, 0, output)
        (call,) = self.merged()
        self.assertIn(f"sha={self.head()}", call)
        text = next(part for part in call if part.startswith("commit_message="))
        self.assertIn("What a does.\n\nSigned-off-by: T <t@example.com>\nChecked: ./check on " + self.head(), text)
        self.assertIn("commit_title=feat: a (#7)", call)

    def test_dry_merges_nothing(self):
        self.assertIn("would merge", self.merge("--dry")[1])
        self.assertEqual(self.merged(), [])

    def test_what_stops_it(self):
        def stopped(part):
            code, output = self.merge()
            self.assertEqual((code, self.merged()), (1, []), output)
            self.assertIn(part, output)

        (self.root / "a").write_text("2")
        stopped("not committed")
        self.commit("a", "2", "fix: a")
        stopped("push or pull first")
        self.commit("result", "3", "fix: b")
        self.pull["head"]["sha"] = self.head()
        stopped("./check failed")
        self.git("switch", "-q", "dev")
        self.commit("b", "1", "feat: b")
        self.git("push", "-q", "origin", "dev")
        self.git("switch", "-q", "feat/a")
        stopped("bring them in first")
        self.pull["state"] = "closed"
        stopped("not open")

    def test_a_feature_comes_with_its_task(self):
        self.git("rm", "-q", "-r", ".tasks")
        self.git("commit", "-q", "-m", "chore: no row")
        self.pull["head"]["sha"] = self.head()
        self.assertIn("belongs in the plan", self.merge()[1])
        self.assertEqual(self.merged(), [])
        self.pull["title"] = "fix: a"
        self.assertEqual(self.merge()[0], 0)

    def test_dev_moves_during_the_check(self):
        self.commit("check", f"#!/bin/sh\ncd '{self.root.parent}/other' && git push -q origin dev\n", "test: a slow check")
        self.pull["head"]["sha"] = self.head()
        subprocess.run(["git", "clone", "-q", self.hub, self.root.parent / "other"], check=True, capture_output=True)

        def other(name, text):
            (self.root.parent / "other" / name).write_text(text)
            for command in (["add", "-A"], ["commit", "-q", "-m", "x"]):
                subprocess.run(["git", *NAME, *command], cwd=self.root.parent / "other", check=True)

        other("b", "1")
        self.assertIn("meanwhile, without a conflict", self.merge("--dry")[1])
        self.git("merge", "-q", "origin/dev", "-m", "chore: merge dev")
        self.pull["head"]["sha"] = self.head()
        other("a", "other")
        code, output = self.merge()
        self.assertEqual((code, self.merged()), (1, []))
        self.assertIn("these files conflict: a. Bring", output)

    def test_message_of_several_commits(self):
        text = merge.message(["feat: a\n\nSigned-off-by: T <t>", "fix: b"], "./check on 1")
        self.assertEqual(text, "* feat: a\n\nSigned-off-by: T <t>\n\n* fix: b\n\nChecked: ./check on 1")
        self.assertEqual(merge.message(["feat: a"], "x"), "Checked: x")


if __name__ == "__main__":
    unittest.main()

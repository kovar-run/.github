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
import flow  # noqa: E402
import merge  # noqa: E402

NAME = ["-c", "user.name=T", "-c", "user.email=t@example.com"]
OWNER = ["-c", "user.name=Procaseycash", "-c", "user.email=19539984+Procaseycash@users.noreply.github.com"]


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
        self.commit("a", "1", f"feat: a\n\nWhat a does.\n\nSigned-off-by: {flow.OWNER}")
        self.pull = {"state": "open", "draft": True, "title": "feat: a", "base": {"ref": "dev"}, "head": {"sha": self.head(), "ref": "feat/a"}}
        self.start = self.at("dev")
        self.calls = []
        self.name = NAME

    def git(self, *arguments):
        return subprocess.run(["git", *getattr(self, "name", NAME), *arguments], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, name, text, about):
        (self.root / name).parent.mkdir(exist_ok=True)
        (self.root / name).write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", about)

    def at(self, branch, form="%H"):
        """What the shared repository has on a branch."""
        return subprocess.run(["git", "log", "-1", f"--format={form}", branch], cwd=self.hub, check=True, capture_output=True, text=True).stdout.strip()

    def head(self):
        return self.git("rev-parse", "HEAD")

    def merge(self, *arguments):
        real = merge.run

        def run(*command, root=None):
            if command[0] != "gh":
                return real(*command, root=root)
            self.calls.append(command)
            return merge.json.dumps(self.pull)

        self.git("push", "-q", "-f", "origin", "feat/a")
        output = io.StringIO()
        with mock.patch.object(merge, "run", run), contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = merge.main(["7", "--root", str(self.root), *arguments])
        return code, output.getvalue()

    def merged(self):
        return self.at("dev", "%s").endswith("(#7)")

    def test_merges_what_it_checked(self):
        code, output = self.merge()
        self.assertEqual(code, 0, output)
        self.assertEqual(self.at("dev", "%P %an <%ae> %cn <%ce>"), f"{self.start} {flow.OWNER} {flow.OWNER}")
        self.assertEqual(self.at("dev", "%T"), self.git("rev-parse", "HEAD^{tree}"))
        self.assertEqual(self.at("feat/a"), self.at("dev"))  # so GitHub calls it merged
        text = self.at("dev", "%B")
        self.assertTrue(text.startswith("feat: a (#7)\n\nWhat a does.\n\nSigned-off-by: "), text)
        self.assertIn(f"Signed-off-by: {flow.OWNER}\nChecked: ./check on {self.head()}", text)

    def test_another_push_during_the_merge(self):
        head = self.head()
        self.git("push", "-q", "origin", "feat/a")
        self.git("switch", "-q", "dev")
        self.commit("b", "1", "feat: b")
        self.git("push", "-q", "origin", "dev")
        commit = merge.commit(self.root, f"{head}^{{tree}}", [self.start], "feat: a")
        with self.assertRaisesRegex(merge.Problem, "nothing was merged"):
            merge.push(self.root, commit, head, "feat/a", "dev")
        self.assertEqual((self.at("feat/a"), self.at("dev")), (head, self.head()))

    def test_dry_merges_nothing(self):
        self.assertIn("would merge", self.merge("--dry")[1])
        self.assertFalse(self.merged())

    def test_what_stops_it(self):
        def stopped(part):
            code, output = self.merge()
            self.assertEqual((code, self.merged()), (1, False), output)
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
        self.assertFalse(self.merged())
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
        self.assertEqual((code, self.merged()), (1, False))
        self.assertIn("these files conflict: a. Bring", output)

    def joined(self):
        """A branch that joins two others, all by the owner, and is ready. Gives the heads of the two."""
        self.name = OWNER
        heads = []
        for name in ("one", "two"):
            self.git("switch", "-q", "-C", f"docs/{name}", "origin/dev")
            self.commit(f"{name}/text", name, f"docs: {name}\n\nSigned-off-by: {flow.OWNER}")
            heads.append(self.head())
        self.git("switch", "-q", "-C", "feat/a", "origin/dev")
        for name in ("one", "two"):
            self.git("merge", "-q", "--no-ff", "--signoff", "-m", f"docs: merge {name}", f"docs/{name}")
        self.pull |= {"draft": False, "title": "docs: one and two"}
        self.now()
        return heads

    def now(self):
        self.pull["head"]["sha"] = self.head()

    def test_join_keeps_the_commits(self):
        heads, head = self.joined(), self.head()
        code, output = self.merge("--join")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.at("dev", "%P %an <%ae> %cn <%ce>"), f"{self.start} {head} {flow.OWNER} {flow.OWNER}")
        self.assertEqual(self.at("dev", "%T"), self.git("rev-parse", "HEAD^{tree}"))
        for each in heads:  # so GitHub calls those pull requests merged too
            subprocess.run(["git", "merge-base", "--is-ancestor", each, "dev"], cwd=self.hub, check=True)
        self.assertEqual(self.at("feat/a"), head)
        self.assertEqual(self.at("dev", "%B").strip(), "docs: one and two (#7)\n\nIt keeps the 4 commits of the branch as they are.\n\n"
                         f"Signed-off-by: {flow.OWNER}\nChecked: ./check on {head} with dev {self.start[:12]}, {merge.platform.system()} {merge.platform.machine()}")

    def test_join_stops_as_the_other_way_does(self):
        self.joined()
        self.assertIn("would merge", self.merge("--join", "--dry")[1])
        self.pull["draft"] = True
        self.assertIn("is a draft", self.merge("--join")[1])
        self.pull["draft"] = False
        self.commit("result", "3", f"test: no\n\nSigned-off-by: {flow.OWNER}")
        self.assertIn("push or pull first", self.merge("--join")[1])
        self.now()
        self.assertIn("./check failed", self.merge("--join")[1])
        self.assertEqual(self.at("dev"), self.start)

    def test_join_takes_only_the_owners_commits(self):
        def refused(*parts):
            self.now()
            code, output = self.merge("--join")
            self.assertEqual((code, self.at("dev")), (1, self.start), output)
            for part in parts:
                self.assertIn(part, output)
            self.joined()

        self.joined()
        self.name = NAME
        self.commit("b", "1", f"docs: b\n\nSigned-off-by: {flow.OWNER}")
        refused("by T <t@example.com>, committed by T <t@example.com>")
        self.commit("b", "1", "docs: b")
        refused("no Signed-off-by line")
        self.commit("b", "1", f"docs: b\n\nSigned-off-by: {flow.OWNER}\nCo-authored-by: T <t@example.com>")
        refused("names somebody else: 'Co-authored-by: T")
        # The same in merge commits, which ./check leaves out.
        for name, about, part in ((NAME, f"docs: m\n\nSigned-off-by: {flow.OWNER}", "by T <t@"), (OWNER, "docs: m", "no Signed-off-by"),
                                  (OWNER, f"docs: m\n\nSigned-off-by: {flow.OWNER}\nCo-authored-by: T <t@example.com>", "somebody else")):
            self.git("switch", "-q", "-C", "docs/three", "origin/dev")
            self.commit("three", "1", f"docs: three\n\nSigned-off-by: {flow.OWNER}")
            self.git("switch", "-q", "feat/a")
            self.name = name
            self.git("merge", "-q", "--no-ff", "-m", about, "docs/three")
            refused(part)

    def test_join_looks_into_merge_commits(self):
        self.joined()
        self.git("switch", "-q", "-C", "docs/three", "origin/dev")
        self.commit("three", "1", f"docs: three\n\nSigned-off-by: {flow.OWNER}")
        self.git("switch", "-q", "feat/a")
        self.git("merge", "-q", "--no-commit", "--no-ff", "docs/three")
        self.commit("three", "ghp_" + "a1B2" * 9, f"docs: a merge with more in it\n\nSigned-off-by: {flow.OWNER}")
        self.assertEqual(len(self.git("log", "-1", "--format=%P").split()), 2)
        self.commit("three", "1", f"docs: and out again\n\nSigned-off-by: {flow.OWNER}")
        self.now()
        code, output = self.merge("--join")
        self.assertEqual((code, self.at("dev")), (1, self.start), output)
        self.assertRegex(output, "three:1: looks like a GitHub token")
        self.assertNotIn("a1B2", output)

    def test_join_when_dev_moves(self):
        self.joined()
        self.commit("check", f"#!/bin/sh\ncd '{self.root.parent}/other' && git push -q origin dev\n", f"test: a slow check\n\nSigned-off-by: {flow.OWNER}")
        self.now()
        other = self.root.parent / "other"
        subprocess.run(["git", "clone", "-q", self.hub, other], check=True, capture_output=True)
        (other / "b").write_text("1")
        for command in (["add", "-A"], ["commit", "-q", "-m", "x"]):
            subprocess.run(["git", *NAME, *command], cwd=other, check=True)
        code, output = self.merge("--join")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.at("dev", "%P"), f"{subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=other, capture_output=True, text=True).stdout.strip()} {self.head()}")
        self.assertIn("meanwhile, without a conflict", self.at("dev", "%B"))

    def test_message_of_several_commits(self):
        signed = f"Signed-off-by: {flow.OWNER}"
        text = merge.message([f"feat: a\n\n{signed}", "fix: b"], "./check on 1")
        self.assertEqual(text, f"* feat: a\n\n* fix: b\n\n{signed}\nChecked: ./check on 1")
        self.assertEqual(merge.message(["feat: a"], "x"), f"{signed}\nChecked: x")
        self.assertEqual(merge.message([f"feat: a\n\nWhy.\n\nSpeed: none\n{signed}"], "x"), f"Why.\n\nSpeed: none\n{signed}\nChecked: x")


if __name__ == "__main__":
    unittest.main()

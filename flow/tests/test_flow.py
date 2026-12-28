"""Tests for the shared check runner and the sync tool. Run: python3 -m unittest discover -s flow/tests"""

import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import flow  # noqa: E402
import sync  # noqa: E402

NAME = ["-c", "user.name=" + flow.OWNER.split(" <")[0], "-c", "user.email=" + flow.OWNER.split("<")[1][:-1]]


class FlowTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.org = Path(folder.name)

    def repo(self, files, name="std"):
        root = self.org / name
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, "utf-8")
        subprocess.run(["git", "init", "-q", "-b", "dev", root], check=True)
        return flow.Repo(root)

    def git(self, repo, *arguments):
        identity = [*NAME, "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *identity, *arguments], cwd=repo.root, check=True, capture_output=True)

    def run_check(self, repo, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = flow.main(["--root", str(repo.root), *arguments])
        return code, output.getvalue()

    def test_good_links_pass(self):
        repo = self.repo({
            "a.md": "# One two\n\n## `x!` & y\n\n## Same\n\n## Same\n\n<a id=\"own\"></a>\n"
                    "[1](#one-two) [2](#x--y) [3](#same-1) [4](#own) [5](docs/b%20c.md#top) [6](/docs/)\n"
                    "[7](https://example.com/x) [8](mailto:a@b.c) [9](../../issues) `[no](gone.md)`\n\n[ref]: docs/b%20c.md\n",
            "docs/b c.md": "# Top\n\n```md\n[not a link](gone.md)\n```\n<!-- [nor this](gone.md) -->\n",
        })
        self.assertEqual(flow.check_links(repo, None), [])

    def test_bad_links_fail_with_their_line(self):
        repo = self.repo({"a.md": "# A\n\n[x](gone.md)\n[`y`](#nope)\n<img src=\"no.svg\">\n[z](../other/file.md)\n\n[r]: lost.md\n"})
        problems = flow.check_links(repo, None)
        self.assertEqual([p.split(": ")[0] for p in problems], ["a.md:3", "a.md:4", "a.md:6", "a.md:8", "a.md:5"])

    def test_links_between_repositories(self):
        self.repo({"docs/m.md": "# Here\n"}, "spec")
        url = "https://github.com/kovar-run/spec/blob/dev/docs/m.md"
        repo = self.repo({"a.md": f"[a]({url}#here)\n[b]({url}#gone)\n[c]({url[:-4]}x.md)\n"})
        self.assertEqual(flow.check_links(repo, None), [])
        self.assertEqual([p.split(": ")[0] for p in flow.check_links(repo, self.org)], ["a.md:2", "a.md:3"])

    def test_skipped_files_are_not_read(self):
        repo = self.repo({".dev/flow.toml": 'docs.skip = ["history/*"]', "history/old.md": "[x](gone.md)\n```\n"})
        self.assertEqual(flow.check_links(repo, None) + flow.check_fences(repo, None), [])

    def test_fences(self):
        repo = self.repo({"a.md": "```kov lines\nlet x = 1\n```\n\n````md\n```\n````\n\n```\nplain\n```\n\n- ```sh\n  ls\n  ```\n\n```text\nopen\n", "b.md": "```kovar\nlet x = 1\n```\n"})
        problems = flow.check_fences(repo, None)
        self.assertEqual([p.split(": ")[0] for p in problems], ["a.md:17", "a.md:9", "b.md:1"])

    def test_layout(self):
        agents = "## Layout\n\n- `docs/` design\n- `packages/{a,b}/` two\n- `kits/<name>/` · `.docs/` · `@kovar/x`\n\n## Rules\n\n- `gone/`\n"
        repo = self.repo({"AGENTS.md": agents, "docs/x": "", "packages/a/x": "", "kits/x": "", ".docs/x": "", "extra/x": ""})
        problems = flow.check_layout(repo, None)
        self.assertEqual(len(problems), 2, problems)
        self.assertIn("packages/b/", problems[0])
        self.assertIn("extra/", problems[1])

    def test_data(self):
        repo = self.repo({"a.json": "{}", "b.json": "{,}", "c.toml": "x = ", "d/tsconfig.json": "// ok\n{}", ".dev/flow.toml": 'data.skip = ["d/*"]'})
        self.assertEqual([p.split(": ")[0] for p in flow.check_data(repo, None)], ["b.json", "c.toml"])

    def test_tasks(self):
        stream = "| Package | State |\n|---|---|\n| WP-08.4 | done (2026-12-23) |\n| WP-08.5 | finished |\n"
        repo = self.repo({
            ".tasks/streams/WS-08.md": stream,
            ".tasks/board.md": "- [x] WP-08.04 and WP-08.4a\n- [ ] WP-99.1\n",
            ".tasks/plan.md": "1. WP-08.5\n2. WP-98.1\n",
            ".tasks/items/WP-08.4-lists.md": "State: in-progress (claude)\n",
            ".tasks/items/lists.md": "State: started\n",
        })
        problems = flow.check_tasks(repo, None)
        self.assertEqual(len(problems), 5, problems)
        self.assertTrue(any(p.startswith(".tasks/plan.md:2: WP-98.1") for p in problems))
        self.assertTrue(any("finished" in p for p in problems) and any("WP-99.1" in p for p in problems))

    def test_the_board_agrees_with_the_streams(self):
        rows = {"WP-08.4": "done (2026-12-23)", "WP-08.4a": "done (2026-12-23)", "WP-08.4b": "todo", "WP-08.5": "todo", "WP-08.5a": "done (2026-12-24)"}
        repo = self.repo({
            ".tasks/streams/WS-08.md": "".join(f"| {name} | {state} |\n" for name, state in rows.items()),
            ".tasks/board.md": "- [x] WP-08.4: a\n- [ ] WP-08.4a: b\n- [x] WP-08.5: c, after WP-08.4\n- [x] WP-08.5a: d\n",
        })
        problems = flow.check_tasks(repo, None)
        self.assertEqual([p.split(": ")[0] for p in problems], [".tasks/streams/WS-08.md:3", ".tasks/board.md:2", ".tasks/board.md:3"])

    def test_secrets(self):
        token = "ghp_" + "a1B2" * 9
        repo = self.repo({"a.txt": f"ok\nkey = {token}\n", "b.pem": "-----BEGIN RSA " + "PRIVATE KEY-----\n", "c.md": "ghp_short\n"})
        problems = flow.check_secrets(repo, None)
        self.assertEqual([p.split(": ")[0] for p in problems], ["a.txt:2", "b.pem:1"])
        self.assertNotIn(token, "".join(problems))

    def test_secrets_in_binary_files(self):
        token = "ghp_" + "a1B2" * 9
        repo = self.repo({"a.txt": "ok\n"})
        (repo.root / "core").write_bytes(b"\x7fELF\0\xff\xfe" + b"\0" * 9000 + b"GH_TOKEN=" + token.encode() + b"\0HOME=/root\0")
        (repo.root / "picture").write_bytes(b"\0\xff" * 9000)
        problems = flow.check_secrets(flow.Repo(repo.root), None)
        self.assertEqual(problems, ["core: looks like a GitHub token, in a binary file"])
        code, output = self.run_check(repo, "secrets")
        self.assertEqual((code, token in output), (1, False))

    def test_what_a_commit_brings(self):
        token = "gho_" + "a1B2" * 9
        dump = b"\x7fELF\0" + b"\0" * flow.LARGE
        repo = self.repo({".dev/flow.toml": '[files]\nlarge = ["pdf/*.pdf"]\n', "old": "1"})

        def commit(files=None, gone=()):
            for path, data in (files or {}).items():
                (repo.root / path).parent.mkdir(exist_ok=True)
                (repo.root / path).write_bytes(data)
            for path in gone:
                (repo.root / path).unlink()
            self.git(repo, "add", "-A")
            self.git(repo, "commit", "-s", "-m", "feat: a")

        def problems(base="HEAD~1"):
            return flow.check_commits(flow.Repo(repo.root), base)

        commit({"kept": dump})
        self.git(repo, "branch", "base")
        # What was there may change, small files and texts may come, and so may files that are named.
        commit({"kept": dump + b"1", "small": dump[:flow.LARGE], "text": b"a\n" * flow.LARGE, "pdf/a.pdf": dump, "a \u00e9\n b": b"1"})
        self.assertEqual(problems(), [])
        commit({"tools/core": dump})
        (problem,) = problems()
        self.assertIn("tools/core: a new binary file of 1.0 MB", problem)
        commit({"note": f"{token}\n".encode()})
        (problem,) = problems()
        self.assertIn("note:1: looks like a GitHub token", problem)
        self.assertNotIn(token, problem)
        # Both are still in the commits.
        commit(gone=["tools/core", "note"])
        self.assertEqual((problems(), len(problems("base"))), ([], 2))
        self.assertEqual(flow.check_secrets(flow.Repo(repo.root), None), [])

    def test_commits(self):
        repo = self.repo({"a": "1"})
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-m", "start")
        self.git(repo, "branch", "base")
        self.git(repo, "commit", "--allow-empty", "-s", "-m", "feat(core): add lists")
        self.assertEqual(flow.check_commits(repo, "base"), [])
        self.git(repo, "commit", "--allow-empty", "-m", "Add maps")
        self.assertEqual(len(flow.check_commits(repo, "base")), 2)
        with mock.patch.dict(os.environ, PR_TITLE="docs: " + "x" * 80):
            self.assertEqual(len(flow.check_commits(repo, "base")), 3)

    def test_a_change_of_fast_code_says_what_was_measured(self):
        repo = self.repo({".dev/flow.toml": '[speed]\npaths = ["src/*"]\n', "src/a/b.kov": "1", "notes.md": "1"})
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-m", "start")
        self.git(repo, "branch", "base")
        (repo.root / "notes.md").write_text("2")
        self.git(repo, "commit", "-a", "-s", "-m", "docs: change the notes")
        self.assertEqual(flow.check_commits(repo, "base"), [])
        (repo.root / "src/a/b.kov").write_text("2")
        self.git(repo, "commit", "-a", "-s", "-m", "feat: change the code")
        self.assertIn("src/a/b.kov has to be fast", flow.check_commits(repo, "base")[0])
        self.git(repo, "commit", "--allow-empty", "-s", "-m", "test: measure", "-m", "Speed: no change (changed.py)")
        self.assertEqual(flow.check_commits(repo, "base"), [])

    def test_the_hard_rule_stands_in_agents_md(self):
        old = "# A\n\n## What\n\nx\n\n## Read before you work\n\n1. This file.\n\n## Rules\n\n- Fast by measurement: old.\n- Other.\n"
        new = sync.with_rule(old)
        self.assertEqual(sync.with_rule(new), new)
        self.assertLess(new.index("## The hard rule"), new.index("## Read before you work"))
        self.assertNotIn("Fast by measurement", new)
        self.assertEqual(sync.with_rule(new.replace("not equal to it", "or equal")), new)
        self.assertNotEqual(flow.check_rule(self.repo({"AGENTS.md": old}), None), [])
        self.assertEqual(flow.check_rule(self.repo({"AGENTS.md": new}, "spec"), None), [])

    def test_steps_run_and_fail(self):
        repo = self.repo({".dev/flow.toml": """
            [[step]]
            name = "good"
            run = "true"
            [[step]]
            name = "bad"
            run = "exit 3"
            [[step]]
            name = "tool"
            run = "true"
            needs = ["no-such-tool"]
        """})
        self.assertEqual(self.run_check(repo, "good")[0], 0)
        code, output = self.run_check(repo, "bad", "tool")
        self.assertEqual(code, 1)
        self.assertIn("exited with 3", output)
        self.assertIn("no-such-tool", output)
        self.assertIn("failed: bad, tool", output)

    def test_step_is_left_out_when_only_ignored_files_change(self):
        repo = self.repo({"code/a": "1\n", "notes/a.md": "# A\n", ".dev/flow.toml": """
            [[step]]
            name = "slow"
            run = "exit 3"
            ignore = ["notes/*"]
        """})

        def git(*arguments):
            subprocess.run(["git", *NAME, *arguments], cwd=repo.root, check=True, capture_output=True)

        git("add", "-A")
        git("commit", "-qm", f"test: start\n\nSigned-off-by: {flow.OWNER}")
        git("branch", "base")
        check = lambda *names: self.run_check(repo, *names, "--commits", "base")[1]
        self.assertIn("exited with 3", check())  # nothing changed, as in a run by hand
        (repo.root / "notes/a.md").write_text("# B\n", "utf-8")
        self.assertIn("skip slow", check())
        self.assertIn("exited with 3", check("slow"))
        self.assertIn("exited with 3", self.run_check(repo, "slow")[1])
        git("mv", "code/a", "notes/b")
        self.assertIn("exited with 3", check())
        git("reset", "-q", "--hard")
        (repo.root / "code/b").write_text("2\n", "utf-8")
        self.assertIn("exited with 3", check())

    def test_only_the_owner_is_named(self):
        repo = self.repo({"a": "1\n"})
        name, email = re.fullmatch(r"(.*) <(.*)>", flow.OWNER).groups()

        def commit(text, author=name, by=email):
            subprocess.run(["git", "-c", f"user.name={author}", "-c", f"user.email={by}", "commit", "-q", "--allow-empty", "-m", text], cwd=repo.root, check=True)

        signed = f"feat: a\n\nSigned-off-by: {flow.OWNER}"
        commit("chore: start")
        subprocess.run(["git", "branch", "base"], cwd=repo.root, check=True)
        commit(f"{signed}\nCo-Authored-By: {flow.OWNER}")
        self.assertEqual(flow.check_commits(flow.Repo(repo.root), "base"), [])
        for line in ("Co-Authored-By: Claude <noreply@anthropic.com>", "Claude-Session: https://claude.ai/code/session_1",
                     "🤖 Generated with [Claude Code](https://claude.com/claude-code)", "Signed-off-by: T <t@example.com>"):
            commit(f"{signed}\n{line}")
            (problem,) = flow.check_commits(flow.Repo(repo.root), "HEAD~1")
            self.assertIn(line, problem)
        commit(signed, "Claude", "noreply@anthropic.com")
        (problem,) = flow.check_commits(flow.Repo(repo.root), "HEAD~1")
        self.assertIn("by Claude <noreply@anthropic.com>", problem)

    def test_sync_then_edit(self):
        repo = self.repo({"README.md": "# Std\n"})
        self.assertTrue(sync.behind(repo.root))
        sync.copy(repo.root)
        self.assertEqual(sync.behind(repo.root), [])
        self.assertEqual(flow.check_shared(flow.Repo(repo.root), None), [])
        self.assertTrue(os.access(repo.root / "check", os.X_OK))
        (repo.root / "CONTRIBUTING.md").write_text("mine", "utf-8")
        self.assertEqual(len(flow.check_shared(flow.Repo(repo.root), None)), 1)

    def test_old_python_is_explained(self):
        repo = self.repo({"README.md": "# Std\n"})
        sync.copy(repo.root)
        old = self.org / "bin/python3"
        old.parent.mkdir()
        old.write_text("#!/bin/sh\nexit 1\n", "utf-8")
        old.chmod(0o755)
        path = f"{old.parent}:{os.environ['PATH']}"
        run = subprocess.run([repo.root / "check"], env={"PATH": path}, capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn("3.11", run.stderr)

    def test_own_workflow_is_left_alone(self):
        repo = self.repo({".dev/flow.toml": 'own_workflow = true\n', sync.WORKFLOW: "mine"})
        sync.copy(repo.root)
        self.assertEqual((repo.root / sync.WORKFLOW).read_text("utf-8"), "mine")
        self.assertEqual(sync.behind(repo.root), [])


if __name__ == "__main__":
    unittest.main()

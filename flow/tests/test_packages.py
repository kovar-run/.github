"""Tests for the packages between repositories and for the map of the repositories."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import flow  # noqa: E402
import packages  # noqa: E402
import readme  # noqa: E402
import sync  # noqa: E402

STD = {
    ".dev/flow.toml": 'repo = "std"\n',
    ".dev/packages.toml": '[[publish]]\nname = "std"\nversion = "0.3.0"\nroot = "src"\nfiles = ["src/*.kov"]\n',
    "src/fs/file.kov": "export struct File {}\n",
    "src/README.md": "# src\n",
}
KOVAR = {".dev/flow.toml": 'repo = "kovar"\n', ".dev/packages.toml": '[[use]]\nname = "std"\n'}


def setUpModule():
    """The clones of who runs the tests stay out of them."""
    clean = mock.patch.dict(os.environ)
    clean.start()
    unittest.addModuleCleanup(clean.stop)
    os.environ.pop("KOVAR_CLONES", None)


class Shelf:
    """Stands in for the registry: what was published, by name."""

    def __init__(self):
        self.blobs, self.tags = {}, {}

    def open(self, name, write=False):
        shelf = self

        class Registry:
            def manifest(self, tag, missing_is_fine=False):
                if (name, tag) not in shelf.tags and not missing_is_fine:
                    raise packages.Problem("no such package")
                return shelf.tags.get((name, tag))

            def blob(self, digest):
                if digest not in shelf.blobs:
                    raise packages.Problem("no such package")
                return shelf.blobs[digest]

            def upload(self, data):
                assert write
                shelf.blobs[packages.digest_of(data)] = data
                return {"digest": f"sha256:{packages.digest_of(data)}", "size": len(data)}

            def put_manifest(self, tag, manifest):
                assert write
                shelf.tags[name, tag] = json.loads(json.dumps(manifest))

        return Registry()


class PackagesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.org, self.shelf = Path(folder.name).resolve(), Shelf()
        patch = mock.patch.object(packages, "Registry", self.shelf.open)
        patch.start()
        self.addCleanup(patch.stop)

    def repo(self, name, files):
        root = self.org / name
        for path, text in files.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_bytes(text.encode())
        if not (root / ".git").exists():
            self.git(root, "init", "-q", "-b", "dev")
        self.git(root, "add", "-A")
        self.git(root, "commit", "-q", "-m", "x")
        self.git(root, "update-ref", "refs/remotes/origin/dev", "HEAD")
        return root

    def git(self, root, *arguments):
        identity = ["-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *identity, *arguments], cwd=root, check=True, capture_output=True)

    def run_tool(self, root, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = packages.main(["--root", str(root), *map(str, arguments)])
        return code, output.getvalue()

    def test_an_archive_has_one_form(self):
        data = packages.archive({"b.kov": b"2", "a/é.kov": b"1"})
        self.assertEqual(data, packages.archive({"a/é.kov": b"1", "b.kov": b"2"}))
        self.assertEqual(len(data) % 512, 0)
        self.assertEqual(data[-1024:], bytes(1024))
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            self.assertEqual([(e.name, e.mode, e.mtime, e.uname) for e in tar], [("a/é.kov", 0o644, 0, ""), ("b.kov", 0o644, 0, "")])

    def test_publish_update_fetch(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        code, output = self.run_tool(std, "publish")
        self.assertEqual(code, 0, output)
        self.assertIn("published 0.3.0-dev.1", output)
        self.assertIn("unchanged since 0.3.0-dev.1", self.run_tool(std, "publish")[1])
        self.assertIn("not pinned", self.run_tool(kovar, "fetch")[1])
        self.assertEqual(self.run_tool(kovar, "update", "std")[0], 0)
        file = kovar / ".packages/std/fs/file.kov"
        self.assertEqual(file.read_text(), "export struct File {}\n")
        self.assertFalse((kovar / ".packages/std/README.md").exists())
        self.assertEqual(self.run_tool(kovar, "fetch"), (0, ""))
        self.assertEqual(subprocess.run(["git", "status", "--porcelain"], cwd=kovar, capture_output=True, text=True).stdout.split(), ["??", ".dev/packages.lock"])

        # What is published later changes nothing until the next update.
        self.repo("std", {"src/fs/file.kov": "export struct File { id: Int }\n"})
        self.run_tool(std, "publish")
        self.run_tool(kovar, "fetch")
        self.assertNotIn("id", file.read_text())
        self.run_tool(kovar, "update", "std")
        self.assertIn("id", file.read_text())

    def test_a_clone_gives_what_the_registry_gives(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        self.assertEqual(self.run_tool(kovar, "update", "std", "--from", std)[0], 0)
        first = (kovar / ".dev/packages.lock").read_text()
        self.run_tool(std, "publish")
        self.run_tool(kovar, "update", "std")
        self.assertEqual((kovar / ".dev/packages.lock").read_text(), first)

        # Without a clone and without the package, the message says what to do.
        self.shelf.blobs.clear()
        std.rename(self.org / "elsewhere")
        (kovar / ".packages/std.digest").unlink()
        code, output = self.run_tool(kovar, "fetch")
        self.assertEqual(code, 1)
        self.assertIn("clone it", output)

    def test_only_merged_commits_are_pinned(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        (std / "src/fs/file.kov").write_text("mine")
        self.git(std, "commit", "-aqm", "mine")
        self.assertIn("pinned 0.3.0-dev.1", self.run_tool(kovar, "update", "std", "--from", std)[1])
        self.assertEqual((kovar / ".packages/std/fs/file.kov").read_text(), "export struct File {}\n")

    def test_update_takes_the_newest_commit_that_changed_a_package(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        self.repo("std", {"notes.md": "not in the package"})
        self.assertIn("pinned 0.3.0-dev.1", self.run_tool(kovar, "update")[1])
        pins = (kovar / ".dev/packages.lock").read_text()
        self.assertIn("is the newest", self.run_tool(kovar, "update")[1])
        self.assertEqual((kovar / ".dev/packages.lock").read_text(), pins)
        self.repo("std", {"src/fs/file.kov": "export struct File { id: Int }\n"})
        self.assertIn("pinned 0.3.0-dev.3", self.run_tool(kovar, "update")[1])

    def test_other_bytes_are_refused(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        self.run_tool(std, "publish")
        self.run_tool(kovar, "update", "std")
        std.rename(self.org / "elsewhere")
        (kovar / ".packages/std.digest").unlink()
        self.shelf.blobs = dict.fromkeys(self.shelf.blobs, b"other")
        self.assertIn("not the pinned one", self.run_tool(kovar, "fetch")[1])

    def test_paths_that_leave_are_refused(self):
        for path in ("../x", "/x", "a//b", "a\\b", "c:x"):
            with self.subTest(path), self.assertRaises(packages.Problem):
                packages.unpack(packages.archive({path: b""}), self.org / "out")

    def test_link_and_back(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        self.run_tool(kovar, "update", "std", "--from", std)
        self.run_tool(kovar, "link", "std", std)
        (std / "src/fs/file.kov").write_text("changed")
        self.assertEqual((kovar / ".packages/std/fs/file.kov").read_text(), "changed")
        self.assertIn("linked to", self.run_tool(kovar, "fetch")[1])
        self.run_tool(kovar, "update", "std", "--from", std)
        self.assertEqual((kovar / ".packages/std/fs/file.kov").read_text(), "export struct File {}\n")
        self.assertEqual((std / "src/fs/file.kov").read_text(), "changed")

    def test_a_package_from_a_build(self):
        settings = '[[publish]]\nname = "tool"\nversion = "0.3.0"\nbuilt = true\n'
        kovar = self.repo("kovar", {".dev/flow.toml": 'repo = "kovar"\n', ".dev/packages.toml": settings, "out/kovar": "program"})
        self.assertEqual(self.run_tool(kovar, "publish"), (0, ""))
        self.assertIn("published", self.run_tool(kovar, "publish", "tool", "--folder", kovar / "out")[1])
        (kovar / "out/kovar").write_text("other program")
        self.assertIn("was built before", self.run_tool(kovar, "publish", "tool", "--folder", kovar / "out")[1])

    def test_a_local_package_is_not_uploaded(self):
        settings = '[[publish]]\nname = "std"\nversion = "0.3.0"\nfiles = ["docs/*"]\nlocal = true\n'
        std, kovar = self.repo("std", {**STD, ".dev/packages.toml": settings, "docs/a.md": "# A\n"}), self.repo("kovar", KOVAR)
        self.assertEqual(self.run_tool(std, "publish"), (0, ""))
        self.assertEqual(self.shelf.tags, {})
        sync.copy(std)
        self.assertFalse((std / sync.PUBLISH).exists())
        self.assertEqual(self.run_tool(kovar, "update", "std", "--from", std)[0], 0)
        self.assertEqual((kovar / ".packages/std/docs/a.md").read_text(), "# A\n")
        self.assertEqual(flow.check_pins(flow.Repo(kovar), None), [])
        shutil.rmtree(kovar / ".packages")
        std.rename(self.org / "elsewhere")
        self.assertIn("comes from a clone only", self.run_tool(kovar, "fetch")[1])

    def test_a_package_that_is_built_from_its_commit(self):
        settings = '[[publish]]\nname = "std"\nversion = "0.3.0"\nfiles = ["out/tool"]\nlocal = true\nbuild = "BUILD"\n'
        command = "mkdir -p out && cp source out/tool && chmod +x out/tool && echo built >> $COUNT && test -d $KOVAR_CLONES/std"
        std = self.repo("std", {".dev/flow.toml": 'repo = "std"\n', ".dev/packages.toml": settings.replace("BUILD", command), "source": "one"})
        kovar, count, tool = self.repo("kovar", KOVAR), self.org / "count", self.org / "kovar/.packages/std/tool"
        with mock.patch.dict("os.environ", {"KOVAR_PACKAGE_CACHE": str(self.org / "cache"), "COUNT": str(count)}):
            code, output = self.run_tool(kovar, "update", "std", "--from", std)
            self.assertEqual(code, 0, output)
            self.assertEqual(tool.read_text(), "one")
            self.assertTrue(tool.stat().st_mode & 0o100)
            self.assertFalse((std / "out").exists())
            shutil.rmtree(kovar / ".packages")
            (std / "source").write_text("not committed")
            self.run_tool(kovar, "fetch")
            self.assertEqual((tool.read_text(), count.read_text()), ("one", "built\n"))
            self.assertIn("cannot be linked", self.run_tool(kovar, "link", "std", std)[1])
            self.repo("std", {"source": "two"})
            self.run_tool(kovar, "update", "std", "--from", std)
            self.assertEqual((tool.read_text(), count.read_text()), ("two", "built\nbuilt\n"))
            self.assertEqual(flow.check_pins(flow.Repo(kovar), None), [])
            sources = settings.replace("BUILD", command) + 'sources = ["source"]\n'
            self.repo("std", {".dev/packages.toml": sources})
            self.run_tool(kovar, "update", "std")
            self.repo("std", {"other": "not a source"})
            self.assertIn("is the newest", self.run_tool(kovar, "update", "std")[1])

    def test_pins(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        self.assertEqual(flow.check_pins(flow.Repo(std), None), [])
        self.assertIn("not pinned", flow.check_pins(flow.Repo(kovar), None)[0])
        self.run_tool(kovar, "update", "std", "--from", std)
        self.assertEqual(flow.check_pins(flow.Repo(kovar), None), [])
        (kovar / ".dev/packages.toml").write_text('[[publish]]\nname = "std"\nversion = "0.3.0"\nfiles = ["library/*"]\n[[use]]\nname = "nothing"\n')
        problems = "\n".join(flow.check_pins(flow.Repo(kovar), None))
        for part in ("`std` is not a package of this repository", "no repository publishes `nothing`", "`std` is pinned but not used"):
            self.assertIn(part, problems)

    def test_places(self):
        good = {".dev/flow.toml": 'repo = "kovar"\n', "kovarc/src/main.kov": "", "compiler/fixtures/run/a.kov": "", "Cargo.toml": ""}
        repo = self.repo("kovar", good)
        self.assertEqual(flow.check_places(flow.Repo(repo), None), [])
        self.repo("kovar", {"library/std/fs.kov": ""})
        self.assertEqual([p.split(": ")[0] for p in flow.check_places(flow.Repo(repo), None)], ["library/", "library/std/fs.kov"])
        known = flow.repositories()
        known["kovar"]["leaving"] = {"library/": "std"}
        with mock.patch.object(flow, "repositories", return_value=known):
            self.assertEqual(flow.check_places(flow.Repo(repo), None), [])
        shutil.rmtree(repo / "library")
        self.repo("kovar", {"stdlib/fs.kov": "", "tools/http.kov": "", "tools/redis/kovar.toml": '[package]\nname = "@kovar/redis"\n'})
        problems = flow.check_places(flow.Repo(repo), None)
        self.assertEqual([p.split(": ")[0] for p in problems], ["stdlib/", "stdlib/fs.kov", "tools/http.kov", "tools/redis/kovar.toml"])

    def test_the_map(self):
        known = flow.repositories()
        given = [package for entry in known.values() for package in entry.get("packages", [])]
        self.assertEqual(len(given), len(set(given)))
        for name, entry in known.items():
            self.assertTrue(entry["about"] and entry["holds"], name)
            for target in entry.get("leaving", {}).values():
                self.assertIn(target, known)
            self.assertEqual(set(entry.get("needs", {})) - set(known) - {name}, set())

    def test_the_readme_lists_the_repositories(self):
        root = self.repo("std", {**STD, "README.md": "# std\n\n## Licence\n\nMIT\n", ".dev/flow.toml": 'repo = "std"\n'})
        self.assertEqual(len(flow.check_readme(flow.Repo(root), None)), 1)
        self.assertEqual(readme.out_of_date(root, "std", readme.repositories(), write=True), ["README.md"])
        self.assertEqual(flow.check_readme(flow.Repo(root), None), [])
        text = (root / "README.md").read_text()
        self.assertIn("`std` needs these:", text)
        self.assertLess(text.index("kovar-run/website"), text.index("## Licence"))
        (root / "README.md").write_text(text.replace("kovar-run/website", "kovar-run/web"))
        self.assertEqual(len(flow.check_readme(flow.Repo(root), None)), 1)

    def test_sync_writes_the_workflow_of_a_publisher(self):
        std, kovar = self.repo("std", STD), self.repo("kovar", KOVAR)
        for root in (std, kovar):
            sync.copy(root)
            self.assertEqual(sync.behind(root), [])
        self.assertIn('paths: [".dev/packages.toml", "src/**.kov"]', (std / sync.PUBLISH).read_text())
        self.assertFalse((kovar / sync.PUBLISH).exists())
        self.assertEqual(flow.check_shared(flow.Repo(std), None), [])


if __name__ == "__main__":
    unittest.main()

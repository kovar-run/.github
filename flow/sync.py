#!/usr/bin/env python3
"""Copy the shared files of kovar-run/.github into other repositories.

    python3 flow/sync.py ../std ../batteries     copy
    python3 flow/sync.py --check ../*/           report clones that are behind

It writes the files and `.dev/flow/shared.sha256`, and never commits.
"""

import argparse
import hashlib
import sys
import tomllib
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
WORKFLOW = ".github/workflows/check.yml"


def shared_files():
    """Map each shared file's path in a repository to its source here."""
    files = {
        "check": HOME / "flow/check",
        ".dev/flow/flow.py": HOME / "flow/flow.py",
        WORKFLOW: HOME / "flow/check.yml",
        "CONTRIBUTING.md": HOME / "CONTRIBUTING.md",
        "SECURITY.md": HOME / "SECURITY.md",
        ".github/PULL_REQUEST_TEMPLATE.md": HOME / "PULL_REQUEST_TEMPLATE.md",
    }
    for policy in sorted((HOME / "policies").glob("*.md")):
        files[f".docs/policies/{policy.name}"] = policy
    return files


def files_for(repo):
    """The shared files that apply to one repository."""
    files = shared_files()
    settings = repo / ".dev/flow.toml"
    if settings.is_file() and tomllib.loads(settings.read_text("utf-8")).get("own_workflow"):
        del files[WORKFLOW]
    if repo.resolve() == HOME:
        # GitHub reads this repository's own template from the root.
        del files[".github/PULL_REQUEST_TEMPLATE.md"]
    return files


def manifest(files):
    return "".join(f"{hashlib.sha256(source.read_bytes()).hexdigest()}  {path}\n" for path, source in sorted(files.items()))


def behind(repo):
    """The shared files that are missing or different in `repo`."""
    files = files_for(repo)
    stale = [path for path, source in files.items() if not (repo / path).is_file() or (repo / path).read_bytes() != source.read_bytes()]
    listed = repo / ".dev/flow/shared.sha256"
    if not listed.is_file() or listed.read_text("utf-8") != manifest(files):
        stale.append(".dev/flow/shared.sha256")
    return stale


def copy(repo):
    files = files_for(repo)
    for path, source in files.items():
        target = repo / path
        if target.resolve() != source:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
            target.chmod(source.stat().st_mode)
    (repo / ".dev/flow/shared.sha256").write_text(manifest(files), "utf-8")
    settings = repo / ".dev/flow.toml"
    if not settings.is_file():
        settings.write_text(f'repo = "{repo.resolve().name}"\n', "utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repos", nargs="+", type=Path)
    parser.add_argument("--check", action="store_true", help="only report")
    options = parser.parse_args(argv)
    stale = False
    for repo in options.repos:
        if not (repo / ".git").exists():
            print(f"{repo}: not a repository, skipped")
            continue
        paths = behind(repo)
        if paths and not options.check:
            copy(repo)
        stale = stale or bool(paths)
        print(f"{repo}: {('behind: ' if options.check else 'updated: ') + ', '.join(paths) if paths else 'up to date'}")
    return 1 if options.check and stale else 0


if __name__ == "__main__":
    sys.exit(main())

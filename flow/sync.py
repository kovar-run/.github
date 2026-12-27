#!/usr/bin/env python3
"""Copy the shared files of kovar-run/.github into other repositories.

    python3 flow/sync.py ../std ../batteries     copy
    python3 flow/sync.py --check ../*/           report clones that are behind

It writes the files, `.dev/flow/shared.sha256` and the list of repositories in the README, and never commits.
"""

import argparse
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import readme  # noqa: E402

HOME = Path(__file__).resolve().parent.parent
WORKFLOW = ".github/workflows/check.yml"
PUBLISH = ".github/workflows/packages.yml"


def shared_files():
    """Map each shared file's path in a repository to its source here."""
    files = {
        "check": HOME / "flow/check",
        ".dev/flow/flow.py": HOME / "flow/flow.py",
        ".dev/flow/packages.py": HOME / "flow/packages.py",
        ".dev/flow/merge.py": HOME / "flow/merge.py",
        ".dev/flow/readme.py": HOME / "flow/readme.py",
        ".dev/flow/hard-rule.txt": HOME / "flow/hard-rule.txt",
        ".dev/flow/repositories.toml": HOME / "flow/repositories.toml",
        WORKFLOW: HOME / "flow/check.yml",
        ".claude/settings.json": HOME / "flow/claude-settings.json",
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


def contents_for(repo):
    """What each shared file of one repository has to hold."""
    contents = {path: source.read_bytes() for path, source in files_for(repo).items()}
    settings = repo / ".dev/packages.toml"
    published = tomllib.loads(settings.read_text("utf-8")).get("publish", []) if settings.is_file() else []
    # A package that is made from a build has its own workflow.
    if patterns := [pattern for package in published if not package.get("built") and not package.get("local") for pattern in package["files"]]:
        # In a path filter `*` stops at `/`, and in `files` it does not.
        paths = [".dev/packages.toml", *(pattern.replace("*", "**") for pattern in patterns)]
        contents[PUBLISH] = (HOME / "flow/packages.yml").read_text("utf-8").replace("PATHS", json.dumps(paths)).encode()
    return contents


def manifest(contents):
    return "".join(f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path, data in sorted(contents.items()))


def name_of(repo):
    settings = repo / ".dev/flow.toml"
    return (tomllib.loads(settings.read_text("utf-8")) if settings.is_file() else {}).get("repo", repo.resolve().name)


def with_rule(text):
    """AGENTS.md with the hard rule as the first thing to read, in place of an older one."""
    rule = (HOME / "flow/hard-rule.txt").read_text("utf-8")
    text = re.sub(r"^## The hard rule\b.*?(?=^## )", "", text, count=1, flags=re.M | re.S)
    # Its first form was one line of the rules.
    text = re.sub(r"^- Fast by measurement: .*\n", "", text, flags=re.M)
    before, heading, after = text.partition("## Read before you work\n")
    return f"{before}{rule}\n{heading}{after}" if heading else f"{text.rstrip()}\n\n{rule}"


def behind(repo):
    """The shared files that are missing or different in `repo`."""
    files = contents_for(repo)
    stale = [path for path, data in files.items() if not (repo / path).is_file() or (repo / path).read_bytes() != data]
    stale += readme.out_of_date(repo, name_of(repo), readme.repositories()) if name_of(repo) in readme.repositories() else []
    agents = repo / "AGENTS.md"
    if agents.is_file() and with_rule(agents.read_text("utf-8")) != agents.read_text("utf-8"):
        stale.append("AGENTS.md")
    listed = repo / ".dev/flow/shared.sha256"
    if not listed.is_file() or listed.read_text("utf-8") != manifest(files):
        stale.append(".dev/flow/shared.sha256")
    return stale


def copy(repo):
    files, sources = contents_for(repo), files_for(repo)
    for path, data in files.items():
        target, source = repo / path, sources.get(path)
        if target.resolve() != source:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            if source:
                target.chmod(source.stat().st_mode)
    (repo / ".dev/flow/shared.sha256").write_text(manifest(files), "utf-8")
    agents = repo / "AGENTS.md"
    if agents.is_file():
        agents.write_text(with_rule(agents.read_text("utf-8")), "utf-8")
    settings = repo / ".dev/flow.toml"
    if not settings.is_file():
        settings.write_text(f'repo = "{repo.resolve().name}"\n', "utf-8")
    if name_of(repo) in readme.repositories():
        readme.out_of_date(repo, name_of(repo), readme.repositories(), write=True)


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

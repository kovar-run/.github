#!/usr/bin/env python3
"""What is left lying between the repositories: old pins, old shared files and open pull requests.

    python3 flow/round.py ..          the clones of all repositories, beside this one

The Organisation lead runs it several times a day (policies/repository-leads.md). For each
repository it says which package has a newer merged version, which shared files are behind, and
what is with every open pull request: a draft or not, a conflict, how many hours without a change.
It also names what policies/builders-and-testers.md asks for and was not done: branches that nobody
removed, issues that stay open after their repair was merged, and too many open pull requests.
It changes nothing. Needs git, and `gh` for the pull requests.
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOME / "flow"))
import packages  # noqa: E402

QUIET = 24  # hours without a change, after which a pull request needs a question
MANY = 15  # open pull requests in one repository
SETTLES = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+(?:kovar-run/([\w.-]+))?#(\d+)", re.IGNORECASE)


def at_dev(clone, path):
    try:
        return packages.git(clone, "show", f"origin/dev:{path}").decode("utf-8")
    except packages.Problem:
        return ""


def old_pins(clones, clone):
    """The packages of which `dev` pins an older one than was merged."""
    found = []
    pins = json.loads(at_dev(clone, packages.LOCK) or "{}")
    for name, pin in pins.items():
        source = clones / pin["repository"]
        if not (source / ".git").exists():
            found.append(f"{name}: no clone of {pin['repository']}")
            continue
        package, commit = packages.newest(source, name)
        digest = packages.source_digest(source, name, commit) if package.get("build") else packages.digest_of(packages.pack(source, name, commit))
        if digest != pin["digest"]:
            found.append(f"{name}: {pin['version']} is pinned, {packages.version_of(source, package['version'], commit)} is merged")
    for use in tomllib.loads(at_dev(clone, packages.SETTINGS)).get("use", []):
        if use["name"] not in pins:
            found.append(f"{use['name']}: not pinned")
    return found


def old_files(clone):
    """The shared files in `dev` that differ from the ones here."""
    names = [line.split("  ", 1)[1] for line in at_dev(clone, ".dev/flow/shared.sha256").splitlines() if "  " in line]
    mine = {".docs/policies/": HOME / "policies", ".dev/flow/": HOME / "flow"}
    found = []
    for name in names:
        for start, folder in mine.items():
            source = folder / name.removeprefix(start)
            if name.startswith(start) and source.is_file() and source.read_text("utf-8") != at_dev(clone, name):
                found.append(name)
    return found


def state(request, now):
    """One line about a pull request."""
    changed = datetime.datetime.fromisoformat(request["updated_at"])
    hours = (now - changed).total_seconds() / 3600
    words = [f"#{request['number']} {request['title']}", "draft" if request["draft"] else "ready", f"{hours:.0f} h without a change"]
    if request.get("mergeable_state") == "dirty":
        words.append("CONFLICT with dev")
    if hours >= QUIET:
        words.append("ASK its owner")
    return ", ".join(words)


def left_branches(names, used, lengths=6):
    """Branches on GitHub without an open pull request."""
    left = sorted(set(names) - {"dev", "main", "HEAD", "site-kovar"} - set(used))
    if not left:
        return []
    shown = ", ".join(left[:lengths]) + (f" and {len(left) - lengths} more" if len(left) > lengths else "")
    return [f"branches without an open pull request ({len(left)}): {shown}. Whoever made one removes it"]


def settled(merged, still_open, name):
    """Open issues of `name` that a merged pull request said it settles. `merged` holds (repository, pull request)."""
    found = {}
    for repository, request in merged:
        for other, number in SETTLES.findall(request.get("body") or ""):
            if (other or repository) == name and int(number) in still_open:
                found.setdefault(int(number), f"{repository}#{request['number']}")
    return [f"issue #{number} is open, and {by} is merged and says that it settles it" for number, by in sorted(found.items())]


def api(path):
    done = subprocess.run(["gh", "api", path], capture_output=True, text=True)
    if done.returncode:
        raise packages.Problem(done.stderr.strip())
    return json.loads(done.stdout)


def requests(name):
    address = f"repos/{packages.ORG}/{name}/pulls"
    return [api(f"{address}/{entry['number']}") for entry in api(f"{address}?state=open&per_page=100")]


def merged_lately(name):
    path = f"repos/{packages.ORG}/{name}/pulls?state=closed&sort=updated&direction=desc&per_page=100"
    return [(name, entry) for entry in api(path) if entry["merged_at"]]


def open_issues(name):
    return {entry["number"] for entry in api(f"repos/{packages.ORG}/{name}/issues?state=open&per_page=100") if "pull_request" not in entry}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clones", type=Path)
    clones, now = parser.parse_args().clones.resolve(), datetime.datetime.now(datetime.UTC)
    repositories = tomllib.loads((HOME / "flow/repositories.toml").read_text("utf-8"))
    for name in repositories:
        clone = clones / name
        if (clone / ".git").exists():
            packages.git(clone, "fetch", "--quiet", "--prune", "origin")
    merged = []
    for name in repositories:
        try:
            merged += merged_lately(name)
        except packages.Problem as problem:
            print(f"{name}: merged pull requests: {problem}")
    for name in repositories:
        clone, lines = clones / name, []
        if (clone / ".git").exists():
            lines += [f"package {line}" for line in old_pins(clones, clone)]
            lines += [f"shared file {line} is old: flow/sync.py" for line in old_files(clone)]
        else:
            lines.append("no clone here")
        try:
            waiting = requests(name)
            lines += [state(request, now) for request in waiting]
            if len(waiting) > MANY:
                lines.append(f"{len(waiting)} open pull requests, more than {MANY}: finish one before a new one")
            if (clone / ".git").exists():
                names = packages.git(clone, "for-each-ref", "--format=%(refname:lstrip=3)", "refs/remotes/origin").decode().split()
                lines += left_branches(names, [request["head"]["ref"] for request in waiting])
            lines += settled(merged, open_issues(name), name)
        except packages.Problem as problem:
            lines.append(f"pull requests: {problem}")
        print(f"{name}: {'nothing left' if not lines else ''}".rstrip())
        print("".join(f"  {line}\n" for line in lines), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())

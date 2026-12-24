#!/usr/bin/env python3
"""Check a pull request on this machine and merge it. GitHub does not run the Linux checks any more.

    python3 .dev/flow/merge.py 42          run ./check on the branch, then merge pull request 42
    python3 .dev/flow/merge.py 42 --dry    only say whether it could be merged, and run ./check

Run it in a clone on the branch of the pull request, with everything committed and pushed and
with the newest `dev` merged in. It merges only the commit that it checked, and the message of
the merge says which commit that was and where it was checked: that line is the record.
Shared file: change it in kovar-run/.github `flow/`, then run `flow/sync.py`.
Needs Python 3.11 or newer, git and `gh`.
"""

import argparse
import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path


class Problem(Exception):
    """Something the person has to know, without a stack trace."""


def run(*command, root=None):
    done = subprocess.run(command, cwd=root, capture_output=True, text=True)
    if done.returncode:
        raise Problem(f"{' '.join(command[:4])}: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def api(path, *arguments):
    return json.loads(run("gh", "api", path, *arguments) or "{}")


def message(commits, record):
    """The message of the squashed commit: what each commit says, then the record."""
    if len(commits) == 1:
        text = commits[0].partition("\n")[2].strip()
    else:
        text = "\n\n".join(f"* {commit.strip()}" for commit in commits)
    trailers = re.search(r"\n\n(?:[A-Z][\w-]*: .*\n?)+\Z", "\n\n" + text)
    return f"{text}{'' if not text else chr(10) if trailers else chr(10) * 2}Checked: {record}"


def merge(root, number, dry=False):
    repository = re.search(r"([\w.-]+/[\w.-]+?)(?:\.git)?$", run("git", "remote", "get-url", "origin", root=root))[1]
    pull = f"repos/{repository}/pulls/{number}"
    about = api(pull)
    base, head = about["base"]["ref"], run("git", "rev-parse", "HEAD", root=root)
    if about["state"] != "open":
        raise Problem(f"pull request {number} is not open")
    if run("git", "status", "--porcelain", root=root):
        raise Problem("there are changes that are not committed")
    if about["head"]["sha"] != head:
        raise Problem(f"this clone is at {head[:12]}, and the pull request at {about['head']['sha'][:12]}; push or pull first")
    run("git", "fetch", "--quiet", "origin", base, root=root)
    onto = run("git", "rev-parse", "FETCH_HEAD", root=root)
    if run("git", "merge-base", onto, head, root=root) != onto:
        raise Problem(f"`{base}` has commits that this branch does not have; bring them in first, so that the result is what gets checked")
    changed = run("git", "diff", "--name-only", f"{onto}..{head}", root=root).splitlines()
    if about["title"].startswith("feat") and not any(name.startswith(".tasks/") for name in changed):
        raise Problem("a new feature belongs in the plan: add or change its row in .tasks/streams/ in this pull request (tasks policy)")

    print(f"checking {head[:12]}", flush=True)
    environment = {**os.environ, "PR_TITLE": about["title"]}
    if subprocess.run(["./check", "--commits", onto], cwd=root, env=environment).returncode:
        raise Problem("./check failed, so nothing was merged")
    if run("git", "status", "--porcelain", root=root) or run("git", "rev-parse", "HEAD", root=root) != head:
        raise Problem("the files changed while ./check ran, so nothing was merged")
    record = f"./check on {head} with {base} {onto[:12]}, {platform.system()} {platform.machine()}"
    record += moved(root, base, onto, head)
    if dry:
        print(f"would merge. Checked: {record}")
        return
    if about["draft"]:
        ready(repository, number)
    commits = [text for text in run("git", "log", "--reverse", "--no-merges", "--format=%B%x00", f"{onto}..{head}", root=root).split("\0") if text.strip()]
    api(f"{pull}/merge", "-X", "PUT", "-f", "merge_method=squash", "-f", f"sha={head}",
        "-f", f"commit_title={about['title']} (#{number})", "-f", f"commit_message={message([c.strip() for c in commits], record)}")
    print(f"merged. Checked: {record}")


def moved(root, base, onto, head):
    """What to add to the record when others merged during the check. A conflict stops the merge."""
    run("git", "fetch", "--quiet", "origin", base, root=root)
    now = run("git", "rev-parse", "FETCH_HEAD", root=root)
    if now == onto:
        return ""
    done = subprocess.run(["git", "merge-tree", "--write-tree", "--name-only", "--no-messages", now, head], cwd=root, capture_output=True, text=True)
    if done.returncode == 1:
        files = ", ".join(done.stdout.split("\n\n")[0].splitlines()[1:])
        raise Problem(f"./check passed, but `{base}` moved to {now[:12]} meanwhile, and these files conflict: {files}. Bring it in and check again")
    if done.returncode:
        raise Problem(f"git merge-tree: {done.stderr.strip()}")
    return f"; {base} moved to {now[:12]} meanwhile, without a conflict"


def ready(repository, number):
    """A draft cannot be merged. A session in the cloud has its own way to say that it is ready."""
    try:
        run("gh", "api", "-X", "POST", f"repos/{repository}/pulls/{number}/ccr/ready_for_review")
    except Problem:
        run("gh", "pr", "ready", str(number), "--repo", repository)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("number", type=int, help="the pull request")
    parser.add_argument("--dry", action="store_true", help="check, but do not merge")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    try:
        merge(options.root.resolve(), options.number, options.dry)
    except Problem as problem:
        print(problem, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

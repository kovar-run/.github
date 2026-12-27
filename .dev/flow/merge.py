#!/usr/bin/env python3
"""Check a pull request on this machine and merge it. GitHub does not run the Linux checks any more.

    python3 .dev/flow/merge.py 42          run ./check on the branch, then merge pull request 42
    python3 .dev/flow/merge.py 42 --dry    only say whether it could be merged, and run ./check

Run it in a clone on the branch of the pull request, with everything committed and pushed and
with the newest `dev` merged in. It merges only the commit that it checked, and the message of
the merge says which commit that was and where it was checked: that line is the record.
It makes the one commit of the merge itself and pushes it, first to the branch, so that GitHub
sees the pull request as merged. GitHub would write the name and the address of the profile into it.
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

import flow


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
        text = commits[0].partition("\n")[2]
    else:
        text = "\n\n".join(f"* {commit.strip()}" for commit in commits)
    signed = f"Signed-off-by: {flow.OWNER}"
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(line for line in text.splitlines() if line.strip() != signed)).strip()
    trailers = re.search(r"\n\n(?:[A-Z][\w-]*: .*\n?)+\Z", "\n\n" + text)
    return f"{text}{'' if not text else chr(10) if trailers else chr(10) * 2}{signed}\nChecked: {record}"


def squash(root, tree, onto, text):
    """One commit on `onto` with the files of `tree`, by the owner."""
    name, email = re.fullmatch(r"(.*) <(.*)>", flow.OWNER).groups()
    who = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in (("NAME", name), ("EMAIL", email))}
    done = subprocess.run(["git", "commit-tree", tree, "-p", onto], cwd=root, input=text, env={**os.environ, **who}, capture_output=True, text=True)
    if done.returncode:
        raise Problem(f"git commit-tree: {done.stderr.strip()}")
    return done.stdout.strip()


def push(root, commit, head, branch, base):
    """Put `commit` on the branch and then on `base`, which has to be what the commit was made on."""
    lease = f"--force-with-lease=refs/heads/{branch}"
    run("git", "push", "--quiet", f"{lease}:{head}", "origin", f"{commit}:refs/heads/{branch}", root=root)
    try:
        run("git", "push", "--quiet", "origin", f"{commit}:refs/heads/{base}", root=root)
    except Problem as problem:
        run("git", "push", "--quiet", f"{lease}:{commit}", "origin", f"{head}:refs/heads/{branch}", root=root)
        raise Problem(f"`{base}` did not take the merge, so nothing was merged: {problem}") from None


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
    tree, parent, note = moved(root, base, onto, head)
    record += note
    if dry:
        print(f"would merge. Checked: {record}")
        return
    if about["draft"]:
        ready(repository, number)
    commits = [text for text in run("git", "log", "--reverse", "--no-merges", "--format=%B%x00", f"{onto}..{head}", root=root).split("\0") if text.strip()]
    text = f"{about['title']} (#{number})\n\n{message([c.strip() for c in commits], record)}\n"
    push(root, squash(root, tree, parent, text), head, about["head"]["ref"], base)
    print(f"merged. Checked: {record}")


def moved(root, base, onto, head):
    """The files to merge, the commit they go on, and what to add to the record when others merged during the check.

    A conflict stops the merge."""
    run("git", "fetch", "--quiet", "origin", base, root=root)
    now = run("git", "rev-parse", "FETCH_HEAD", root=root)
    if now == onto:
        return f"{head}^{{tree}}", onto, ""
    done = subprocess.run(["git", "merge-tree", "--write-tree", "--name-only", "--no-messages", now, head], cwd=root, capture_output=True, text=True)
    if done.returncode == 1:
        files = ", ".join(done.stdout.split("\n\n")[0].splitlines()[1:])
        raise Problem(f"./check passed, but `{base}` moved to {now[:12]} meanwhile, and these files conflict: {files}. Bring it in and check again")
    if done.returncode:
        raise Problem(f"git merge-tree: {done.stderr.strip()}")
    return done.stdout.splitlines()[0], now, f"; {base} moved to {now[:12]} meanwhile, without a conflict"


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

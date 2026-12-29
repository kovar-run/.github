#!/usr/bin/env python3
"""Check a pull request on this machine and merge it. GitHub does not run the Linux checks any more.

    python3 .dev/flow/merge.py 42          run ./check on the branch, then merge pull request 42
    python3 .dev/flow/merge.py 42 --dry    only say whether it could be merged, and run ./check
    python3 .dev/flow/merge.py 42 --join   keep the commits of the branch, for one that joins other pull requests

Run it in a clone on the branch of the pull request, with everything committed and pushed and
with the newest `dev` merged in. It merges only the commit that it checked, and the message of
the merge says which commit that was and where it was checked: that line is the record.
It makes the one commit of the merge itself and pushes it, first to the branch, so that GitHub
sees the pull request as merged. GitHub would write the name and the address of the profile into it.

With `--join` that commit has two parents, `dev` and the head that was checked. So every commit of
the branch enters the history as it is, and GitHub sees each pull request whose head is among them
as merged. All of them have to be the owner's and signed off, merge commits too, and none may bring
a secret. It needs no force, not even on the branch, and it takes no draft.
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


def commit(root, tree, parents, text):
    """One commit on `parents` with the files of `tree`, by the owner."""
    name, email = re.fullmatch(r"(.*) <(.*)>", flow.OWNER).groups()
    who = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in (("NAME", name), ("EMAIL", email))}
    done = subprocess.run(["git", "commit-tree", tree, *(part for parent in parents for part in ("-p", parent))], cwd=root, input=text, env={**os.environ, **who}, capture_output=True, text=True)
    if done.returncode:
        raise Problem(f"git commit-tree: {done.stderr.strip()}")
    return done.stdout.strip()


def push(root, made, head, branch, base):
    """Put the commit `made` on the branch and then on `base`, which has to be what it was made on."""
    lease = f"--force-with-lease=refs/heads/{branch}"
    run("git", "push", "--quiet", f"{lease}:{head}", "origin", f"{made}:refs/heads/{branch}", root=root)
    try:
        run("git", "push", "--quiet", "origin", f"{made}:refs/heads/{base}", root=root)
    except Problem as problem:
        run("git", "push", "--quiet", f"{lease}:{made}", "origin", f"{head}:refs/heads/{branch}", root=root)
        raise Problem(f"`{base}` did not take the merge, so nothing was merged: {problem}") from None


def not_the_owners(root, onto):
    """What speaks against taking every commit since `onto` into the history as it is.

    `./check` looks at the subjects and the files of all but merge commits. This looks at the
    names of all of them, and at the files that a merge commit has and none of its parents."""
    form = "%h%x00%an <%ae>%x00%cn <%ce>%x00%(trailers:key=Signed-off-by,valueonly,separator=%x2C)%x00%B%x01"
    problems = []
    for entry in filter(None, (part.strip() for part in run("git", "log", f"--format={form}", f"{onto}..HEAD", root=root).split("\1"))):
        name, author, committer, signed, text = entry.split("\0")
        if {author, committer} != {flow.OWNER}:
            problems.append(f"{name}: by {author}, committed by {committer}")
        if not signed.strip():
            problems.append(f"{name}: no Signed-off-by line")
        problems += [f"{name}: names somebody else: '{line}'" for line in flow.credits(text)]
    return problems + flow.check_contents(flow.Repo(root), onto, merges=True)


def merge(root, number, dry=False, join=False):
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

    if join:
        if about["draft"]:
            raise Problem(f"pull request {number} is a draft; `--join` takes one that somebody called ready")
        if problems := not_the_owners(root, onto):
            raise Problem("\n".join([f"these commits would enter the history as they are, and only {flow.OWNER} may be there:", *problems]))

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
    if join:
        count = run("git", "rev-list", "--count", f"{onto}..{head}", root=root)
        text = f"{about['title']} (#{number})\n\nIt keeps the {count} commits of the branch as they are.\n\n{message([about['title']], record)}\n"
        made = commit(root, tree, [parent, head], text)
        try:
            run("git", "push", "--quiet", "origin", f"{made}:refs/heads/{base}", root=root)
        except Problem as problem:
            raise Problem(f"`{base}` did not take the merge, so nothing was merged: {problem}") from None
        print(f"merged with {count} commits. Checked: {record}")
        return
    if about["draft"]:
        ready(repository, number)
    commits = [text for text in run("git", "log", "--reverse", "--no-merges", "--format=%B%x00", f"{onto}..{head}", root=root).split("\0") if text.strip()]
    text = f"{about['title']} (#{number})\n\n{message([c.strip() for c in commits], record)}\n"
    push(root, commit(root, tree, [parent], text), head, about["head"]["ref"], base)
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
    parser.add_argument("--join", action="store_true", help="keep the commits of the branch, with a merge commit")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help=argparse.SUPPRESS)
    options = parser.parse_args(argv)
    try:
        merge(options.root.resolve(), options.number, options.dry, options.join)
    except Problem as problem:
        print(problem, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

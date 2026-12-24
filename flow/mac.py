#!/usr/bin/env python3
"""Test kovar and conformance on macOS, in the background of a Mac of the project.

    python3 flow/mac.py install       start it every ten minutes (a LaunchAgent of this user)
    python3 flow/mac.py uninstall     stop that; the clones and logs stay
    python3 flow/mac.py look          what the LaunchAgent runs: test what is new or asked for

Tested are the newest `dev`, when a file changed that the tests depend on, and every open pull
request for which somebody asked (policies/testing-policy.md, "Other systems"):

    gh api -X POST repos/kovar-run/kovar/statuses/<commit> -f state=pending -f context=macos

The answer is the same status on the same commit: `success` or `failure`. When `dev` fails, an
issue opens in that repository, and it closes when `dev` passes again.
There is never more than one run, it has a low priority, and it waits while the Mac runs on its
battery. It works in its own clones, `~/dev/kovar/mac-tests`, and changes nothing else.
Needs Python 3.11 or newer, git, `rustup` and a signed-in `gh`. No package from elsewhere.
"""

import argparse
import datetime
import fcntl
import json
import os
import plistlib
import signal
import shutil
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

ORG = "kovar-run"
CONTEXT = "macos"
LABEL = "run.kovar.mac-tests"
EVERY = 600  # seconds between two looks
LIMIT = 90 * 60  # seconds for one step
TITLE = "The tests fail on macOS"
FULL = 25  # GB of build files, after which they are deleted
BASE = Path(os.environ.get("KOVAR_MAC_TESTS", Path.home() / "dev/kovar/mac-tests"))
AGENT = Path.home() / f"Library/LaunchAgents/{LABEL}.plist"

# What is tested, and which files can change the result. `*` also matches `/`.
TESTS = {
    "kovar": {
        "sources": ["compiler/*", "tools/*", "runtime/*", "kovarc/*", "ci/conformance/*", "Cargo.*", ".cargo/*", "rust-toolchain.toml", ".dev/packages.*"],
        "steps": [
            ["cargo", "test", "--workspace", "--locked", "--quiet", "--no-fail-fast"],
            [sys.executable, "ci/conformance/conformance.py"],
        ],
    },
    "conformance": {
        "sources": ["runner/*", "network/*", "registry/*", "resolution/*", "data/*", "fixtures/*", ".dev/packages.*"],
        "steps": [
            [sys.executable, "-m", "unittest", "discover", "-s", "runner"],
            [sys.executable, "runner/conform.py", "run"],
            [sys.executable, "runner/conform.py", "resolve"],
            [sys.executable, "runner/conform.py", "registry"],
            [sys.executable, "runner/data.py"],
            [sys.executable, "runner/network.py"],
        ],
    },
}
# Their packages are taken from clones of these (packages.py).
SOURCES = ["spec", "std", "benchmarks"]


class Problem(Exception):
    """Something that stops this look, without a stack trace."""


def run(*command, root=None):
    done = subprocess.run(command, cwd=root, capture_output=True, text=True, errors="replace")
    if done.returncode:
        raise Problem(f"{' '.join(command[:4])}: {(done.stderr or done.stdout).strip()}")
    return done.stdout.strip()


def api(path, *arguments):
    return json.loads(run("gh", "api", path, *arguments) or "null")


def say(text):
    print(f"[{datetime.datetime.now():%Y-%m-%d %H:%M}] {text}", flush=True)


def matters(files, sources):
    return any(fnmatch(name, pattern) for name in files for pattern in sources)


def asked(statuses):
    """Whether the newest `macos` status of a commit asks for a run. GitHub lists the newest first."""
    mine = [status for status in statuses if status["context"] == CONTEXT]
    return bool(mine) and mine[0]["state"] == "pending"


def on_battery():
    return "Battery Power" in run("pmset", "-g", "batt") if shutil.which("pmset") else False


def clone_of(name):
    """The clone of a repository, with the newest commits."""
    clone = BASE / "clones" / name
    if not (clone / ".git").exists():
        clone.parent.mkdir(parents=True, exist_ok=True)
        run("gh", "repo", "clone", f"{ORG}/{name}", str(clone), "--", "--quiet")
    run("git", "fetch", "--quiet", "--prune", "origin", root=clone)
    return clone


def wanted(name, clone, state):
    """The commits to test: first those that somebody asked for, then `dev`."""
    dev = run("git", "rev-parse", "origin/dev", root=clone)
    address = f"repos/{ORG}/{name}"
    heads = {
        entry["head"]["sha"]: f"pull request {entry['number']}"
        for entry in api(f"{address}/pulls?state=open&per_page=100")
        if (entry["head"]["repo"] or {}).get("full_name") == f"{ORG}/{name}"  # never code from a fork
    }
    found = [
        (commit, about, False) for commit, about in heads.items()
        if commit != dev and asked(api(f"{address}/commits/{commit}/statuses?per_page=100"))
    ]
    last = state.get(name)
    if last != dev:
        try:
            files = run("git", "diff", "--name-only", last, dev, root=clone).splitlines() if last else None
        except Problem:
            files = None  # the last commit is gone
        if files is None or matters(files, TESTS[name]["sources"]):
            return [*found, (dev, "dev", True)]
    if asked(api(f"{address}/commits/{dev}/statuses?per_page=100")):
        found.append((dev, "dev", True))
    return found


def execute(command, clone, log):
    """Run one step at a low priority. None when it passed, or what went wrong."""
    polite = [word for tool, words in (("caffeinate", ["-i"]), ("taskpolicy", ["-c", "utility"])) if shutil.which(tool) for word in (tool, *words)]
    environment = {**os.environ, "KOVAR_CLONES": str(BASE / "clones"), "PYTHONUTF8": "1"}
    log.write(f"\n$ {' '.join(command)}\n")
    log.flush()
    process = subprocess.Popen(
        [*polite, "nice", "-n", "10", *command], cwd=clone, env=environment, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True,
    )
    try:
        code = process.wait(LIMIT)
        return None if code == 0 else f"ended with {code}"
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)  # the group that this step started
        process.wait()
        return f"did not end within {LIMIT // 60} minutes"


def test(name, clone, commit, log):
    """Everything that fails on this commit, one line each."""
    run("git", "checkout", "--quiet", "--force", "--detach", commit, root=clone)
    run("git", "clean", "-fdq", root=clone)  # build files are ignored by git, so they stay
    failed = []
    fetch = [sys.executable, ".dev/flow/packages.py", "fetch"]
    problem = execute(fetch, clone, log)
    if problem:
        return [f"`packages.py fetch` {problem}"]
    for command in TESTS[name]["steps"]:
        problem = execute(command, clone, log)
        if problem:
            failed.append(f"`{' '.join(command).replace(sys.executable, 'python3')}` {problem}")
    return failed


def report(name, commit, failed):
    description = "; ".join(failed).replace("`", "")[:140] or "all tests pass"
    api(f"repos/{ORG}/{name}/statuses/{commit}", "-X", "POST", "-f", f"state={'failure' if failed else 'success'}", "-f", f"context={CONTEXT}", "-f", f"description={description}")


def issue(name, commit, failed, log):
    """Open an issue when `dev` fails, add to the open one, and close it when `dev` passes again."""
    address = f"repos/{ORG}/{name}/issues"
    number = next((entry["number"] for entry in api(f"{address}?state=open&per_page=100") if entry["title"] == TITLE), None)
    if not failed:
        if number:
            api(f"{address}/{number}/comments", "-X", "POST", "-f", f"body=`dev` passes again on macOS, at {commit}.")
            api(f"{address}/{number}", "-X", "PATCH", "-f", "state=closed")
        return
    end = log.read_text("utf-8", "replace")[-6000:].replace("```", "'''").replace(str(Path.home()), "~")
    body = f"`dev` at {commit}, tested by `flow/mac.py` of kovar-run/.github:\n\n" + "".join(f"- {line}\n" for line in failed) + f"\nThe end of the output:\n\n```text\n{end}\n```\n"
    if number:
        api(f"{address}/{number}/comments", "-X", "POST", "-f", f"body={body}")
    else:
        api(address, "-X", "POST", "-f", f"title={TITLE}", "-f", f"body={body}")


def tidy(clone, logs):
    """Keep the last 40 logs, and delete the build files when there are too many."""
    for old in sorted(logs.glob("*.log"))[:-40]:
        old.unlink()
    target = clone / "target"
    if target.is_dir() and int(run("du", "-sk", str(target)).split()[0]) > FULL * 1024 * 1024:
        shutil.rmtree(target)


def look():
    BASE.mkdir(parents=True, exist_ok=True)
    with open(BASE / "lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0  # the run before is still busy
        # The newest version of this file is used from the next look on.
        run("git", "merge", "--quiet", "--ff-only", "origin/dev", root=clone_of(".github"))
        if on_battery():
            return 0
        memory, logs = BASE / "tested.json", BASE / "logs"
        logs.mkdir(exist_ok=True)
        state = json.loads(memory.read_text("utf-8")) if memory.exists() else {}
        for name in TESTS:
            clone = clone_of(name)
            for commit, about, is_dev in wanted(name, clone, state):
                for source in [*SOURCES, *TESTS]:
                    clone_of(source)
                log = logs / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{name}-{commit[:12]}.log"
                say(f"{name}: testing {about} at {commit[:12]}, {log.name}")
                with open(log, "w", encoding="utf-8") as output:
                    failed = test(name, clone, commit, output)
                say(f"{name}: {'; '.join(failed) or 'all tests pass'}")
                report(name, commit, failed)
                if is_dev:
                    issue(name, commit, failed, log)
                    state[name] = commit
                    memory.write_text(json.dumps(state, indent=2) + "\n", "utf-8")
                tidy(clone, logs)
    return 0


def agent():
    """What launchd reads."""
    log = str(BASE / "look.log")
    system = ["/usr/bin", "/bin", "/usr/sbin", "/sbin"]  # last: the python3 of macOS is too old
    places = [str(Path(tool).parent) for tool in map(shutil.which, ("python3", "gh", "cargo", "openssl", "git")) if tool]
    path = list(dict.fromkeys([str(Path(sys.executable).parent), *(place for place in places if place not in system), *system]))
    return {
        "Label": LABEL,
        "ProgramArguments": [sys.executable, str(BASE / "clones/.github/flow/mac.py"), "look"],
        "StartInterval": EVERY,
        "RunAtLoad": True,
        "ProcessType": "Background",
        "StandardOutPath": log,
        "StandardErrorPath": log,
        "EnvironmentVariables": {"PATH": ":".join(path), "GIT_TERMINAL_PROMPT": "0"},
    }


def install():
    missing = [tool for tool in ("git", "gh", "cargo") if not shutil.which(tool)]
    if missing:
        raise Problem(f"not found: {', '.join(missing)}")
    run("git", "merge", "--quiet", "--ff-only", "origin/dev", root=clone_of(".github"))
    AGENT.parent.mkdir(parents=True, exist_ok=True)
    AGENT.write_bytes(plistlib.dumps(agent()))
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    run("launchctl", "bootstrap", f"gui/{os.getuid()}", str(AGENT))
    say(f"installed: looks every {EVERY // 60} minutes, writes to {BASE / 'look.log'}")
    return 0


def uninstall():
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LABEL}"], capture_output=True)
    AGENT.unlink(missing_ok=True)
    say(f"removed; the clones are still in {BASE}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["install", "uninstall", "look"])
    try:
        return {"install": install, "uninstall": uninstall, "look": look}[parser.parse_args().command]()
    except Problem as problem:
        say(str(problem))
        return 1


if __name__ == "__main__":
    sys.exit(main())

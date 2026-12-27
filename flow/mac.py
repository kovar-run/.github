#!/usr/bin/env python3
"""Test kovar and conformance on macOS, in the background of a Mac of the project.

    python3 flow/mac.py install       start it every ten minutes (a LaunchAgent of this user)
    python3 flow/mac.py uninstall     stop that; the clones and logs stay
    python3 flow/mac.py look          what the LaunchAgent runs: test what is new or asked for

Tested are the newest `dev`, when a file changed that the tests depend on, and every open pull
request for which somebody asked (policies/testing-policy.md, "Other systems"):

    gh api -X POST repos/kovar-run/kovar/issues/<number>/labels -f 'labels[]=macos'

The label goes away when the run starts. The answer is the status `macos` of the commit. When `dev` fails, an
issue opens in that repository, and it closes when `dev` passes again. A step that fails runs once more
after five minutes, because a Mac in use can be short of memory or asleep; the status then says so.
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
import re
import signal
import shutil
import subprocess
import sys
import time
from fnmatch import fnmatch
from pathlib import Path

ORG = "kovar-run"
CONTEXT = "macos"
LABEL = "run.kovar.mac-tests"
EVERY = 600  # seconds between two looks
LIMIT = 90 * 60  # seconds for one step
PAUSE = 5 * 60  # seconds before a step that failed runs again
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
    """The commits to test, each with its pull request: first what somebody asked for, then `dev`."""
    dev = run("git", "rev-parse", "origin/dev", root=clone)
    found = [
        (entry["head"]["sha"], entry["number"]) for entry in api(f"repos/{ORG}/{name}/pulls?state=open&per_page=100")
        if any(label["name"] == CONTEXT for label in entry["labels"])
        and (entry["head"]["repo"] or {}).get("full_name") == f"{ORG}/{name}"  # never code from a fork
    ]
    last = state.get(name)
    if last != dev:
        try:
            files = run("git", "diff", "--name-only", last, dev, root=clone).splitlines() if last else None
        except Problem:
            files = None  # the last commit is gone
        if files is None or matters(files, TESTS[name]["sources"]):
            found.append((dev, None))
    return found


def execute(command, clone, log):
    """Run one step at a low priority. None when it passed, or what went wrong."""
    polite = [word for tool, words in (("caffeinate", ["-i"]), ("taskpolicy", ["-c", "utility"])) if shutil.which(tool) for word in (tool, *words)]
    environment = {**os.environ, "KOVAR_CLONES": str(BASE / "clones"), "PYTHONUTF8": "1"}
    environment["CARGO_BUILD_JOBS"] = str(max(2, (os.cpu_count() or 2) // 2))  # leaves memory to who uses the Mac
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


def persistent(command, clone, log):
    """Run one step, and once more when it fails: what went wrong both times, and what only the first time."""
    first = execute(command, clone, log)
    if not first:
        return None, None
    log.write(f"\n{first}; once more in {PAUSE // 60} minutes\n")
    log.flush()
    time.sleep(PAUSE)
    second = execute(command, clone, log)
    return (second, None) if second else (None, first)


def test(name, clone, commit, log):
    """Everything that fails on this commit, and everything that passed only at the second try, one line each."""
    run("git", "checkout", "--quiet", "--force", "--detach", commit, root=clone)
    run("git", "clean", "-fdq", root=clone)  # build files are ignored by git, so they stay
    failed, unsteady = [], []
    for command in [[sys.executable, ".dev/flow/packages.py", "fetch"], *TESTS[name]["steps"]]:
        problem, once = persistent(command, clone, log)
        shown = f"`{' '.join(command).replace(sys.executable, 'python3')}`"
        if problem:
            failed.append(f"{shown} {problem}")
            if "packages.py" in shown:
                break  # nothing can be tested without the packages
        elif once:
            unsteady.append(f"{shown} {once} at the first try")
    return failed, unsteady


def report(name, commit, state, description):
    api(f"repos/{ORG}/{name}/statuses/{commit}", "-X", "POST", "-f", f"state={state}", "-f", f"context={CONTEXT}", "-f", f"description={description.replace('`', '')[:140]}")


# What a runner of tests says about tests that pass.
QUIET = re.compile(r"(running \d+ tests?|[.i\d/ ]*|test result: ok\..*|\S+ +--> \d+/\d+|note: run with `RUST_BACKTRACE=1`.*)")


def telling(text, limit=12000):
    """The end of a log without the lines about tests that pass, so that each failure still fits."""
    lines = [line for line in text.splitlines() if line.strip() and not QUIET.fullmatch(line.strip())]
    return "\n".join(lines)[-limit:]


def issue(name, commit, failed, log):
    """Open an issue when `dev` fails, add to the open one, and close it when `dev` passes again."""
    address = f"repos/{ORG}/{name}/issues"
    number = next((entry["number"] for entry in api(f"{address}?state=open&per_page=100") if entry["title"] == TITLE), None)
    if not failed:
        if number:
            api(f"{address}/{number}/comments", "-X", "POST", "-f", f"body=`dev` passes again on macOS, at {commit}.")
            api(f"{address}/{number}", "-X", "PATCH", "-f", "state=closed")
        return
    end = telling(log.read_text("utf-8", "replace")).replace("```", "'''").replace(str(Path.home()), "~")
    body = f"`dev` at {commit}, tested by `flow/mac.py` of kovar-run/.github:\n\n" + "".join(f"- {line}\n" for line in failed) + f"\nWhat the output says about it:\n\n```text\n{end}\n```\n"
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
            for commit, number in wanted(name, clone, state):
                for source in [*SOURCES, *TESTS]:
                    clone_of(source)
                log = logs / f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{name}-{commit[:12]}.log"
                if number:  # taken off first, so that who asks again during the run gets another
                    api(f"repos/{ORG}/{name}/issues/{number}/labels/{CONTEXT}", "-X", "DELETE")
                report(name, commit, "pending", "the tests run")
                say(f"{name}: testing {f'pull request {number}' if number else 'dev'} at {commit[:12]}, {log.name}")
                with open(log, "w", encoding="utf-8") as output:
                    failed, unsteady = test(name, clone, commit, output)
                result = "; ".join(failed) or "; ".join(["all tests pass", *unsteady])
                say(f"{name}: {result}")
                report(name, commit, "failure" if failed else "success", result)
                if not number:
                    issue(name, commit, failed, log)
                    state[name] = commit
                    memory.write_text(json.dumps(state, indent=2) + "\n", "utf-8")
                tidy(clone, logs)
    return 0


def agent():
    """What launchd reads."""
    log = str(BASE / "look.log")
    system = ["/usr/bin", "/bin", "/usr/sbin", "/sbin"]  # last: the python3 of macOS is too old
    tools = [sys.executable, *map(shutil.which, ("python3", "gh", "cargo", "openssl", "git"))]
    places = [str(Path(tool).parent) for tool in tools if tool]
    path = list(dict.fromkeys([*(place for place in places if place not in system), *system]))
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

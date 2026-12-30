#!/usr/bin/env python3
"""Whose turn it is with every open pull request, in the order to take them.

    python3 flow/lanes.py                              all repositories, one line each
    python3 flow/lanes.py --role builder std spec      the work of a builder
    python3 flow/lanes.py --role tester kovar          the work of a tester

The rules are in policies/builders-and-testers.md. It changes nothing. Needs `gh`.
"""

import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

HOME = Path(__file__).resolve().parent.parent
ORG = "kovar-run"
FULL = 15  # open pull requests, above which a builder finishes one for each new one
FIELDS = "number,title,isDraft,mergeable,labels,body,updatedAt"


def waits_for(request, repository, still_open):
    """The open pull requests that the lines `After:` of the text name."""
    named = []
    for line in re.findall(r"^After:(.*)$", request["body"] or "", re.M):
        for owner, name, number in re.findall(r"(?:([\w.-]+)/([\w.-]+))?#(\d+)", line):
            if owner in ("", ORG):
                named.append((name or repository, int(number)))
    return [f"{name}#{number}" for name, number in named if (name, number) in still_open]


def lanes(repository, requests, still_open):
    """The queue of the builder and that of the tester: pairs of a request and what to know about it."""
    builder, tester = [], []
    for request in sorted(requests, key=lambda it: it["number"]):
        waits = waits_for(request, repository, still_open)
        notes = ["conflict with dev"] * (request["mergeable"] == "CONFLICTING")
        notes += [f"after {', '.join(waits)}"] * bool(waits)
        returned = any(label["name"] == "returned" for label in request["labels"])
        # Returned first, then what waits for nothing, then the oldest.
        rank = (not returned, bool(waits), request["number"])
        notes = ["RETURNED"] * returned + notes
        (builder if request["isDraft"] or returned else tester).append((rank, request, notes))
    return [[(request, notes) for _, request, notes in sorted(lane, key=lambda it: it[0])] for lane in (builder, tester)]


def requests_of(repository):
    done = subprocess.run(
        ["gh", "pr", "list", "-R", f"{ORG}/{repository}", "--state", "open", "--limit", "500", "--json", FIELDS],
        capture_output=True, text=True,
    )
    if done.returncode:
        raise SystemExit(f"{repository}: {done.stderr.strip()}")
    return json.loads(done.stdout)


def shown(repository, lane):
    return [f"  {repository}#{request['number']} {request['title']}" + (f" ({'; '.join(notes)})" if notes else "") for request, notes in lane]


def main(argv=None):
    known = list(tomllib.loads((HOME / "flow/repositories.toml").read_text("utf-8")))
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("repositories", nargs="*", metavar="REPOSITORY")
    parser.add_argument("--role", choices=("builder", "tester"))
    options = parser.parse_args(argv)
    if unknown := set(options.repositories) - set(known):
        parser.error(f"no repository {', '.join(sorted(unknown))}; there are {', '.join(known)}")
    # All are read, because one may wait for another.
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        requests = dict(zip(known, pool.map(requests_of, known)))
    still_open = {(name, request["number"]) for name, found in requests.items() for request in found}
    for name in options.repositories or known:
        builder, tester = lanes(name, requests[name], still_open)
        count = len(requests[name])
        room = "new work is welcome" if count <= FULL else "full: finish one for each new one"
        print(f"{name}: {len(builder)} with the builder, {len(tester)} with the tester; {room}")
        for role, lane in (("builder", builder), ("tester", tester)):
            if options.role == role:
                print("\n".join(shown(name, lane)) or "  nothing: take the next open package in .tasks/" * (role == "builder") or "  nothing")
    return 0


if __name__ == "__main__":
    sys.exit(main())

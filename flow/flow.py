#!/usr/bin/env python3
"""The shared check runner of the kovar-run repositories.

`./check` runs the shared checks, then the steps listed in `.dev/flow.toml`.
Shared file: change it in kovar-run/.github `flow/`, then run `flow/sync.py`.
Needs Python 3.11 or newer and git; no packages.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import packages  # noqa: E402
import readme  # noqa: E402

ORG_URL = re.compile(r"https://github\.com/kovar-run/([\w.-]+)/(?:blob|tree)/(?:dev|main)(?:/([^#?]*))?(?:\?[^#]*)?(?:#(.*))?$")
REQUIRED = [
    "README.md", "AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md", "SECURITY.md",
    ".docs/testing.md", ".docs/documentation.md", ".tasks/board.md", ".dev/setup.md",
]
STATE = re.compile(r"^(todo|(in-progress|review|done|blocked) \(.+\))$")
PACKAGE = re.compile(r"\bWP-(\d+)\.(\d+)([a-z]?)")
SUBJECT = re.compile(r"^(feat|fix|spec|book|docs|model|test|chore|release|hotfix|refactor|perf|ci|build|revert)(\([\w./-]+\))?!?: \S")
SECRETS = {
    "private key": re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{60,})"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "Google API key": re.compile(r"\bAIza[\w-]{35}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[\w-]{20,}"),
    "Anthropic key": re.compile(r"\bsk-ant-[\w-]{30,}"),
}
# A new binary file that is larger than this is a dump or a build more often than something to keep.
LARGE = 1_000_000


class Repo:
    """A repository on disk: its files, its settings and its parsed Markdown."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        settings = self.root / ".dev/flow.toml"
        self.settings = tomllib.loads(settings.read_text("utf-8")) if settings.is_file() else {}
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=self.root, check=True, capture_output=True,
        ).stdout.decode("utf-8")
        self.files = sorted({f for f in listed.split("\0") if f and (self.root / f).is_file()})
        self.skip = self.settings.get("docs", {}).get("skip", [])
        self._pages = {}

    @property
    def name(self):
        return self.settings.get("repo", self.root.name)

    def markdown(self):
        return [f for f in self.files if f.endswith(".md") and not any(fnmatch.fnmatch(f, p) for p in self.skip)]

    def text(self, path):
        return (self.root / path).read_text("utf-8")

    def page(self, path):
        if path not in self._pages:
            self._pages[path] = Page(self.text(path))
        return self._pages[path]


class Page:
    """The links, anchors and code fences of one Markdown file."""

    def __init__(self, text):
        self.links, self.anchors, self.untagged, self.misnamed, self.open_fence = [], set(), [], [], None
        fence, seen, prose = None, {}, []
        for number, line in enumerate(text.splitlines(), 1):
            marker = re.match(r"^[ >]*(?:(?:[-*+]|\d+[.)]) +)?(`{3,}|~{3,})\s*([^`]*)$", line)
            if fence:
                if marker and marker[1][0] == fence[0][0] and len(marker[1]) >= len(fence[0]) and not marker[2].strip():
                    fence = None
                prose.append("")
                continue
            if marker:
                fence = (marker[1], number)
                if not marker[2].strip():
                    self.untagged.append(number)
                elif marker[2].split()[0] == "kovar":
                    self.misnamed.append(number)
                prose.append("")
                continue
            prose.append(line)
            heading = re.match(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$", line)
            if heading:
                slug = slugify(heading[1])
                count = seen.get(slug, 0)
                seen[slug] = count + 1
                self.anchors.add(f"{slug}-{count}" if count else slug)
            self.anchors.update(re.findall(r"<[^>]*\b(?:id|name)=\"([^\"]+)\"", line))
        if fence:
            self.open_fence = fence[1]
        clean = re.sub(r"<!--.*?-->", lambda m: "\n" * m[0].count("\n"), "\n".join(prose), flags=re.S)
        clean = re.sub(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", lambda m: "\n" * m[0].count("\n") + "`", clean)
        for pattern in (
            r"\]\(\s*<?([^\s)<>]+(?:\([^\s)]*\)[^\s)<>]*)?)>?(?:\s+[\"'(][^\n]*?[\"')])?\s*\)",
            r"^ {0,3}\[[^\]^][^\]]*\]:\s*<?(\S+?)>?(?:\s|$)",
            r"<(?:a|img|source)\b[^>]*?\b(?:href|src|srcset)=\"([^\"\s]+)",
        ):
            for match in re.finditer(pattern, clean, re.M):
                self.links.append((clean.count("\n", 0, match.start(1)) + 1, match[1]))


def slugify(heading):
    """The anchor GitHub gives a heading."""
    heading = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    heading = re.sub(r"</?[a-zA-Z][^>]*>", "", heading)
    heading = re.sub(r"(?<!\w)([*_]{1,3})(\S(?:.*?\S)?)\1(?!\w)", r"\2", heading)
    return re.sub(r"[^\w\- ]", "", heading.lower()).strip().replace(" ", "-")


def check_files(repo, _org):
    """The files every repository must have are there."""
    missing = [f"{path}: missing" for path in REQUIRED if not (repo.root / path).is_file()]
    readme = repo.text("README.md") if (repo.root / "README.md").is_file() else ""
    if ".docs/testing.md" not in readme:
        missing.append("README.md: does not link .docs/testing.md")
    return missing


def check_links(repo, org):
    """Relative links, anchors and links between kovar-run repositories resolve."""
    problems, others = [], {}
    for path in repo.markdown():
        for line, link in repo.page(path).links:
            target_repo, target, anchor = repo, None, ""
            url = ORG_URL.match(link)
            if url:
                if url[1] != repo.name:
                    clone = org / url[1] if org else None
                    if not clone or not (clone / ".git").exists():
                        continue
                    target_repo = others.setdefault(url[1], None) or Repo(clone)
                    others[url[1]] = target_repo
                target, anchor = (url[2] or "").strip("/"), url[3] or ""
                target = unquote(target)
            elif re.match(r"^[a-zA-Z][\w+.-]*:|^//", link):
                continue
            else:
                name, _, anchor = link.partition("#")
                name = unquote(name.partition("?")[0])
                if name.startswith("/"):
                    target = name.lstrip("/")
                else:
                    target = os.path.normpath(os.path.join(os.path.dirname(path), name)) if name else path
                if target.startswith(".."):
                    # GitHub also serves ../../issues and similar pages from here.
                    if not re.match(r"^(\.\./)+(issues|pulls|security|discussions|actions)\b", target):
                        problems.append(f"{path}:{line}: {link} leaves the repository; use a github.com/kovar-run link")
                    continue
            place = target_repo.root / target
            if not place.exists():
                problems.append(f"{path}:{line}: {link} does not exist")
            elif anchor and place.suffix == ".md" and not re.match(r"^L\d+", anchor):
                if unquote(anchor) not in target_repo.page(target).anchors:
                    problems.append(f"{path}:{line}: {link} has no such heading")
    return problems


def check_fences(repo, _org):
    """Code blocks are closed and name their language."""
    problems = []
    for path in repo.markdown():
        page = repo.page(path)
        if page.open_fence:
            problems.append(f"{path}:{page.open_fence}: code block is never closed")
        problems += [f"{path}:{line}: code block has no language (use `text` for plain text)" for line in page.untagged]
        problems += [f"{path}:{line}: Kovar code blocks are named `kov`, not `kovar`" for line in page.misnamed]
    return problems


def check_layout(repo, _org):
    """The Layout section of AGENTS.md matches the folders on disk."""
    if "AGENTS.md" not in repo.files:
        return []
    section = re.search(r"^## Layout\n(.*?)(?=^## |\Z)", repo.text("AGENTS.md"), re.M | re.S)
    if not section:
        return ["AGENTS.md: has no '## Layout' section"]
    problems, listed = [], set()
    for bullet in re.findall(r"^- .*", section[1], re.M):
        for name in re.findall(r"`([^`\s]*/[^`\s]*)`", bullet):
            if name.startswith(("@", "http")):
                continue
            # `packages/<name>/` stands for the folder that holds them.
            for path in expand_braces(name.split("<")[0]):
                listed.add(path.split("/")[0])
                if not (repo.root / path).exists() and not path.startswith(".tasks/items"):
                    problems.append(f"AGENTS.md: layout lists `{path}`, which does not exist")
    folders = {f.split("/")[0] for f in repo.files if "/" in f and not f.startswith(".")}
    return problems + [f"AGENTS.md: layout does not mention `{folder}/`" for folder in sorted(folders - listed)]


def expand_braces(path):
    group = re.search(r"\{([^{}]*)\}", path)
    if not group:
        return [path]
    return [full for part in group[1].split(",") for full in expand_braces(path[:group.start()] + part + path[group.end():])]


def check_data(repo, _org):
    """JSON and TOML files parse."""
    problems, skip = [], repo.settings.get("data", {}).get("skip", [])
    for path in repo.files:
        parse = {".json": json.loads, ".toml": tomllib.loads}.get(Path(path).suffix)
        if not parse or any(fnmatch.fnmatch(path, pattern) for pattern in skip):
            continue
        try:
            parse(repo.text(path))
        except ValueError as error:
            problems.append(f"{path}: {error}")
    return problems


def named(package):
    """WP-09.4b as numbers and a letter, however many zeros it is written with."""
    return int(package[1]), int(package[2]), package[3]


def finished(state):
    return state.startswith("done")


def check_tasks(repo, _org):
    """Task states are valid, and the board and the plan agree with the streams."""
    problems, known, states = [], set(), {}
    for path in repo.files:
        if path.startswith(".tasks/streams/"):
            for line, text in enumerate(repo.text(path).splitlines(), 1):
                cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", text)[1:-1]]
                if cells and (package := PACKAGE.match(cells[0])):
                    known.add((int(package[1]), int(package[2])))
                    states.setdefault(named(package), (cells[-1], f"{path}:{line}"))
                    if not STATE.match(cells[-1]):
                        problems.append(f"{path}:{line}: state '{cells[-1]}' is not one of the policy's states")
        elif path.startswith(".tasks/items/") and path.endswith(".md"):
            if not re.fullmatch(r"WP-\d+\.\d+[a-z]?-[a-z0-9-]+\.md", Path(path).name):
                problems.append(f"{path}: name must be WP-<stream>.<stage>-<slug>.md")
            state = re.search(r"^State: *(.*)$", repo.text(path), re.M)
            if not state or not STATE.match(state[1].strip()):
                problems.append(f"{path}: needs a 'State:' line with one of the policy's states")
    for (stream, stage, letter), (state, place) in states.items():
        if letter and not finished(state) and finished(states.get((stream, stage, ""), ("",))[0]):
            problems.append(f"{place}: this row is not done, but its package is")
    for board in (path for path in (".tasks/board.md", ".tasks/plan.md") if path in repo.files):
        for line, text in enumerate(repo.text(board).splitlines(), 1):
            box = re.match(r"\s*- \[([ xX])\] ", text)
            package = PACKAGE.match(text, box.end()) if box and board.endswith("board.md") else None
            state = states.get(named(package)) if package else None
            if state and (box[1] != " ") != finished(state[0]):
                problems.append(f"{board}:{line}: {package[0]} is {'open' if box[1] == ' ' else 'ticked'} here and '{state[0]}' in {state[1]}")
            for package in PACKAGE.finditer(text):
                if (int(package[1]), int(package[2])) not in known:
                    problems.append(f"{board}:{line}: {package[0]} is in no file under .tasks/streams/")
    return problems


def check_secrets(repo, _org):
    """No file holds a key or a token, and no binary file does."""
    return [problem for path in repo.files for problem in secrets_in(path, (repo.root / path).read_bytes())]


def is_binary(data):
    return b"\0" in data[:8192]


def secrets_in(path, data):
    """Where something looks like a secret, and never what it is."""
    if is_binary(data):
        # Each byte is one character here, so nothing in the file is lost.
        text = data.decode("latin-1")
        return [f"{path}: looks like a {kind}, in a binary file" for kind, pattern in SECRETS.items() if pattern.search(text)]
    lines = enumerate(data.decode("utf-8", "replace").splitlines(), 1)
    return [f"{path}:{line}: looks like a {kind}" for line, text in lines for kind, pattern in SECRETS.items() if pattern.search(text)]


def check_shared(repo, _org):
    """Files copied from kovar-run/.github were not edited here."""
    manifest = repo.root / ".dev/flow/shared.sha256"
    if not manifest.is_file():
        return [".dev/flow/shared.sha256: missing; run flow/sync.py from kovar-run/.github"]
    problems = []
    for entry in manifest.read_text("utf-8").splitlines():
        digest, path = entry.split("  ", 1)
        file = repo.root / path
        if not file.is_file():
            problems.append(f"{path}: shared file is missing")
        elif hashlib.sha256(file.read_bytes()).hexdigest() != digest:
            problems.append(f"{path}: shared file was changed here; change it in kovar-run/.github and sync")
    return problems


def repositories():
    """Which repository holds what: repositories.toml, beside this file."""
    return tomllib.loads((Path(__file__).resolve().parent / "repositories.toml").read_text("utf-8"))


def check_places(repo, _org):
    """Every file is in the repository that owns its kind (repositories policy)."""
    known = repositories()
    mine = known.get(repo.name)
    if mine is None:
        return [f"{repo.name}: not in .dev/flow/repositories.toml"]
    policy = "see .docs/policies/repositories-policy.md"
    leaving = tuple(mine.get("leaving", {}))
    places = {place.split("/")[0] for place in (*mine["holds"], *leaving)}
    problems = [
        f"{folder}/: not a folder of kovar-run/{repo.name}; {policy}"
        for folder in sorted({f.split("/")[0] for f in repo.files if "/" in f and not f.startswith(".")} - places)
    ]
    for path in repo.files:
        if path.startswith((".", *leaving)):
            continue
        if path.endswith(".kov") and not any(fnmatch.fnmatchcase(path, pattern) for pattern in mine.get("kovar", [])):
            problems.append(f"{path}: Kovar source does not belong here; std is in kovar-run/std, `@kovar/` packages are in kovar-run/batteries; {policy}")
        if not mine.get("battery") and Path(path).name == "kovar.toml" and "/fixtures/" not in f"/{path}":
            try:
                name = str(tomllib.loads(repo.text(path)).get("package", {}).get("name", ""))
            except ValueError:
                continue  # `data` reports it
            if name.startswith("@kovar/"):
                problems.append(f"{path}: `{name}` belongs in kovar-run/batteries or kovar-run/frameworks; {policy}")
    return problems


def check_pins(repo, _org):
    """What the repository publishes and uses is declared and pinned."""
    owners = {package: name for name, entry in repositories().items() for package in entry.get("packages", [])}
    return packages.problems_in(repo.root, owners)


def check_readme(repo, _org):
    """The README lists the repositories, and those that this one needs."""
    known = repositories()
    if repo.name not in known:
        return []  # `places` reports it
    return [f"{page}: the list of repositories is out of date; run python3 .dev/flow/readme.py"
            for page in readme.out_of_date(repo.root, repo.name, known)]


def fetch_packages(repo):
    """Bring the pinned packages of other repositories."""
    try:
        packages.fetch(repo.root)
    except packages.Problem as problem:
        return [str(problem)]
    return []


def check_rule(repo, _org):
    """AGENTS.md, which every agent reads first, holds the hard rule word for word."""
    if "AGENTS.md" not in repo.files:
        return []
    rule = (Path(__file__).resolve().parent / "hard-rule.txt").read_text("utf-8")
    return [] if rule in repo.text("AGENTS.md") else ["AGENTS.md: the hard rule is missing or changed; run `flow/sync.py` of kovar-run/.github"]


SHARED = {
    "files": check_files, "links": check_links, "fences": check_fences,
    "layout": check_layout, "places": check_places, "pins": check_pins, "readme": check_readme, "rule": check_rule,
    "data": check_data, "tasks": check_tasks, "secrets": check_secrets, "shared": check_shared,
}


# Who commits, signs off and is a co-author: this name only (Avaye, 27 December 2026).
OWNER = "Procaseycash <19539984+Procaseycash@users.noreply.github.com>"
CREDIT = re.compile(r"^\W*(?:(?:signed-off|co-authored|assisted|generated)-by: *(.*)|claude-session:.*|.*\bgenerated (?:with|by)\b.*\bclaude\b.*|https://claude\.ai/code/session_.*)$", re.I)


def credits(text):
    """The lines of a commit message that name anybody but the owner as its maker."""
    found = ((line.strip(), CREDIT.match(line)) for line in text.splitlines())
    return [line for line, match in found if match and (match[1] or "").strip() != OWNER]


def check_commits(repo, base):
    """Commits since `base` are the owner's and signed off, follow Conventional Commits and say what they do to speed."""
    log = subprocess.run(
        ["git", "log", "--no-merges", "--format=%h%x00%s%x00%an <%ae>%x00%cn <%ce>%x00%B%x00%(trailers:key=Signed-off-by,valueonly,separator=%x2C)%x01", f"{base}..HEAD"],
        cwd=repo.root, check=True, capture_output=True, text=True,
    ).stdout
    problems = []
    for entry in filter(None, (part.strip() for part in log.split("\1"))):
        commit, subject, author, committer, text, signed = entry.split("\0")
        problems += [f"{commit}: {problem}" for problem in check_subject(subject)]
        if not signed.strip():
            problems.append(f"{commit}: no Signed-off-by line (git commit -s)")
        if {author, committer} != {OWNER}:
            problems.append(f"{commit}: by {author}, committed by {committer}; only {OWNER} may be there (.docs/policies/development-policy.md)")
        problems += [f"{commit}: take out '{line}'; only {OWNER} is named" for line in credits(text)]
    problems += check_contents(repo, base)
    problems += check_speed(repo, base)
    title = os.environ.get("PR_TITLE")
    if title:
        problems += [f"pull request title: {problem}" for problem in check_subject(title)]
    return problems


def check_contents(repo, base, merges=False):
    """No commit since `base` brings a secret or a large new binary file, also if a later one takes it out: GitHub keeps both.

    With `merges` it looks at the merge commits instead, at each file that is not as in one of their parents."""
    def git(*arguments, text=None):
        return subprocess.run(["git", *arguments], cwd=repo.root, check=True, capture_output=True, input=text).stdout

    allowed = repo.settings.get("files", {}).get("large", [])
    # Every commit with its files: `:<modes> <old> <new> <state>`, then the path.
    kind = ["--merges", "-c"] if merges else ["--no-merges", "--diff-filter=AMT"]
    log = git("log", *kind, "--format=%x01%h", "--raw", "--no-abbrev", "--no-renames", "-z", f"{base}..HEAD")
    problems = []
    for entry in log.decode("utf-8", "surrogateescape").split("\1")[1:]:
        commit, *parts = (part.strip("\n") for part in entry.split("\0"))
        commit = commit[:10]
        parts = [part for part in parts if part]
        for about, path in zip(parts[::2], parts[1::2]):
            # One mode and one id for each parent (`::` for two), then those of the commit.
            fields = about.split()
            parents = len(fields[0]) - len(fields[0].lstrip(":"))
            mode, blob, state = fields[parents], fields[2 * parents + 1], fields[-1]
            if mode == "160000" or not blob.strip("0"):
                continue  # a commit of another repository, or a file that is gone
            data = git("cat-file", "blob", blob)
            problems += [f"{commit}: {problem}; replace it where it came from, and do not push this commit" for problem in secrets_in(path, data)]
            if set(state) == {"A"} and len(data) > LARGE and is_binary(data) and not any(fnmatch.fnmatch(path, pattern) for pattern in allowed):
                problems.append(f"{commit}: {path}: a new binary file of {len(data) / 1e6:.1f} MB; if it has to be here, name it in `[files] large` of .dev/flow.toml")
    return problems


def check_speed(repo, base):
    """A branch that changes code under `[speed] paths` says in a commit what was measured."""
    patterns = repo.settings.get("speed", {}).get("paths", [])

    def git(*arguments):
        return subprocess.run(["git", *arguments], cwd=repo.root, check=True, capture_output=True, text=True).stdout

    changed = git("diff", "--name-only", "-z", f"{base}...HEAD").split("\0")
    fast = [path for path in changed if any(fnmatch.fnmatch(path, pattern) for pattern in patterns)]
    if not fast or re.search(r"^Speed: \S", git("log", "--format=%B", f"{base}..HEAD"), re.M):
        return []
    return [f"{fast[0]} has to be fast, and no commit has a 'Speed: ' line with what was measured (.docs/policies/performance-policy.md)"]


def check_subject(subject):
    problems = [] if SUBJECT.match(subject) else [f"'{subject}' is not 'type(scope): summary'"]
    # A squash merge appends the pull request number, which does not count.
    if len(re.sub(r" \(#\d+\)$", "", subject)) > 72:
        problems.append("longer than 72 characters")
    return problems


def only_ignored(repo, step, base):
    """Whether the branch, with what is not committed yet, changes nothing but files that `ignore` of a step names."""
    def git(*arguments):
        return subprocess.run(["git", *arguments], cwd=repo.root, check=True, capture_output=True, text=True).stdout

    if not step.get("ignore"):
        return False
    start = git("merge-base", base, "HEAD").strip()
    # Without renames, so that a file which moved away counts too.
    listed = git("diff", "--name-only", "--no-renames", "-z", start) + git("ls-files", "--others", "--exclude-standard", "-z")
    changed = [path for path in listed.split("\0") if path]
    return bool(changed) and all(any(fnmatch.fnmatch(path, pattern) for pattern in step["ignore"]) for path in changed)


def run_step(repo, step):
    """Run one step of `.dev/flow.toml`; its output goes straight to the terminal."""
    for tool in step.get("needs", []):
        if not shutil.which(tool):
            return [f"needs `{tool}`, which is not installed (see .dev/setup.md)"]
    code = subprocess.run(step["run"], shell=True, cwd=repo.root).returncode
    return [f"`{step['run']}` exited with {code}"] if code else []


def main(argv=None):
    parser = argparse.ArgumentParser(prog="./check", description="Run this repository's checks. With no names, run them all.")
    parser.add_argument("names", nargs="*", help="checks or steps to run (see --list)")
    parser.add_argument("--list", action="store_true", help="list the checks and steps")
    parser.add_argument("--org", type=Path, metavar="DIR", help="folder with clones of the other repositories, to check links into them")
    parser.add_argument("--commits", metavar="BASE", help="also check the commits since BASE, for example origin/dev")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help=argparse.SUPPRESS)
    options = parser.parse_args(argv)

    repo = Repo(options.root)
    steps = {step["name"]: step for step in repo.settings.get("step", [])}
    if options.list:
        for name, check in SHARED.items():
            print(f"{name:<12} {check.__doc__}")
        for name, step in steps.items():
            print(f"{name:<12} {step.get('about', step['run'])}")
        return 0
    unknown = [name for name in options.names if name not in SHARED and name not in steps]
    if unknown:
        parser.error(f"unknown check: {', '.join(unknown)} (see --list)")

    jobs = [(name, lambda check=check: check(repo, options.org)) for name, check in SHARED.items()]
    if options.commits:
        jobs.append(("commits", lambda: check_commits(repo, options.commits)))
    # A step may read them, also when it runs alone.
    if packages.settings(repo.root).get("use") and (not options.names or set(options.names) & set(steps)):
        jobs.append(("fetch", lambda: fetch_packages(repo)))
    jobs += [(name, lambda step=step: run_step(repo, step)) for name, step in steps.items()]
    failed = []
    for name, job in jobs:
        if options.names and name not in options.names and name not in ("commits", "fetch"):
            continue
        if options.commits and name in steps and name not in options.names and only_ignored(repo, steps[name], options.commits):
            print(f"skip {name} (nothing that it tests has changed)", flush=True)
            continue
        start = time.monotonic()
        problems = job()
        print(f"{'FAIL' if problems else 'ok':<5}{name} ({time.monotonic() - start:.1f}s)", flush=True)
        for problem in problems:
            print(f"     {problem}")
        if problems:
            failed.append(name)
    print(f"\n{'failed: ' + ', '.join(failed) if failed else 'all checks passed'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

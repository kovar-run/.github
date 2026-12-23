#!/usr/bin/env python3
"""The list of the kovar-run repositories in every README.

    python3 .dev/flow/readme.py            write the list in this repository
    python3 .dev/flow/readme.py --check    fail when it is out of date

`repositories.toml`, beside this file, says what each repository is for (`about`) and which others
it needs (`needs`). The list stands between two comments, and `./check` compares it.
Shared file: change it in kovar-run/.github `flow/`, then run `flow/sync.py`.
"""

import sys
import tomllib
from pathlib import Path

START = "<!-- repositories: written by .dev/flow/readme.py -->"
END = "<!-- /repositories -->"
PROFILE = "profile/README.md"


def link(name):
    return f"[`{name}`](https://github.com/kovar-run/{name})"


def sentence(text):
    return text[0].upper() + text[1:]


def everything(known):
    """All repositories, what each is for, and what it needs."""
    rows = [f"| {link(name)} | {sentence(entry['about'])} | {', '.join(map(link, entry.get('needs', {}))) or 'none'} |"
            for name, entry in known.items()]
    return ["| Repository | What it is for | Needs |", "|---|---|---|", *rows]


def section(name, known):
    """The part of the README of one repository."""
    needs = known[name].get("needs", {})
    users = [other for other, entry in known.items() if name in entry.get("needs", {})]
    lines = ["## The Kovar repositories", ""]
    if needs:
        lines += [f"`{name}` needs these:", "", "| Repository | What for |", "|---|---|",
                  *(f"| {link(other)} | {sentence(reason)} |" for other, reason in needs.items()), ""]
    else:
        lines += [f"`{name}` needs no other repository.", ""]
    if users:
        lines += [f"These need `{name}`: {', '.join(map(link, users))}.", ""]
    return [*lines, "All of them:", "", *everything(known), "",
            "Code is written in the repository that owns it, and the others take it as a package"
            " ([repositories policy](.docs/policies/repositories-policy.md))."]


def pages(name):
    return ["README.md", PROFILE] if name == ".github" else ["README.md"]


def updated(text, page, name, known):
    """The page with the list as it should be."""
    lines = everything(known) if page == PROFILE else section(name, known)
    block = "\n".join([START, "", *lines, "", END])
    if START in text and END in text:
        return text[:text.index(START)] + block + text[text.index(END) + len(END):]
    before, licence, after = text.partition("\n## Licence\n")
    return f"{before.rstrip()}\n\n{block}\n{licence}{after}"


def out_of_date(root, name, known, write=False):
    """The pages of a repository whose list is missing or old."""
    old = []
    for page in pages(name):
        path = Path(root) / page
        text = path.read_text("utf-8") if path.is_file() else ""
        if (new := updated(text, page, name, known)) != text:
            old.append(page)
            if write:
                path.write_text(new, "utf-8")
    return old


def repositories():
    return tomllib.loads((Path(__file__).resolve().parent / "repositories.toml").read_text("utf-8"))


def main():
    root = Path.cwd()
    settings = root / ".dev/flow.toml"
    name = (tomllib.loads(settings.read_text("utf-8")) if settings.is_file() else {}).get("repo", root.name)
    check = sys.argv[1:] == ["--check"]
    if sys.argv[1:] and not check:
        sys.exit(__doc__)
    old = out_of_date(root, name, repositories(), write=not check)
    print(f"{'out of date' if check else 'written'}: {', '.join(old)}" if old else "up to date")
    sys.exit(1 if check and old else 0)


if __name__ == "__main__":
    main()

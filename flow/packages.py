#!/usr/bin/env python3
"""Code that one kovar-run repository gives to another, as packages in GitHub Packages.

    python3 .dev/flow/packages.py fetch                    get the pinned packages this repository uses
    python3 .dev/flow/packages.py fetch std                only this one
    python3 .dev/flow/packages.py update                   pin the newest of every package it uses
    python3 .dev/flow/packages.py update std               only this one
    python3 .dev/flow/packages.py update std --from ../std from this clone; the default is the one beside this repository
    python3 .dev/flow/packages.py link std ../std          use the working tree of a clone, to change both together
    python3 .dev/flow/packages.py pack std out.kovpkg      write the archive of a package of this repository
    python3 .dev/flow/packages.py publish                  publish what changed (CI does this after a merge)

`.dev/packages.toml` says what the repository publishes and uses, and `.dev/packages.lock` pins
what it uses. A package comes from a clone beside this one if that has the pinned commit, else
from ghcr.io, and only with the pinned digest. It lands in `.packages/<name>/`, which git ignores.
A `local` package is never uploaded: it comes from a clone only. One with `build` is made there
from the pinned commit, once for each commit, and kept in ~/.cache/kovar/packages.
Shared file: change it in kovar-run/.github `flow/`, then run `flow/sync.py`.
Needs Python 3.11 or newer and git; no packages.
"""

import argparse
import base64
import contextlib
import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ORG = "kovar-run"
HOST = "ghcr.io"
MANIFEST = "application/vnd.oci.image.manifest.v1+json"
ARCHIVE = "application/vnd.kovar.package.v1+tar"
EMPTY = b"{}"
SETTINGS = ".dev/packages.toml"
LOCK = ".dev/packages.lock"
NAME = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")


class Problem(Exception):
    """Something the person has to know, without a stack trace."""


def git(root, *arguments, data=None):
    done = subprocess.run(["git", "-C", str(root), *arguments], input=data, capture_output=True)
    if done.returncode:
        raise Problem(f"git {arguments[0]} in {root}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout


def settings(root):
    path = root / SETTINGS
    return tomllib.loads(path.read_text("utf-8")) if path.is_file() else {}


def lock(root):
    path = root / LOCK
    return json.loads(path.read_text("utf-8")) if path.is_file() else {}


# Archives


def archive(files):
    """The one tar file for these files (REGISTRY.md REG-052), so that equal files have an equal digest."""
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for path, data in sorted(files.items(), key=lambda file: file[0].encode()):
            entry = tarfile.TarInfo(path)
            entry.size, entry.mode = len(data), 0o644
            tar.addfile(entry, io.BytesIO(data))
        end = tar.offset + 2 * tarfile.BLOCKSIZE
    return out.getvalue()[:end]


def digest_of(data):
    return hashlib.sha256(data).hexdigest()


def package_at(root, name, commit):
    """What a commit says about a package."""
    text = git(root, "show", f"{commit}:{SETTINGS}").decode("utf-8")
    package = next((entry for entry in tomllib.loads(text).get("publish", []) if entry["name"] == name), None)
    if not package:
        raise Problem(f"{root} at {commit} publishes no package `{name}`")
    return package


def pack(root, name, commit="HEAD"):
    """The archive of a package as it is in a commit, never as it is on disk."""
    package = package_at(root, name, commit)
    base = package.get("root", "").strip("/")
    names, objects = [], []
    for entry in git(root, "ls-tree", "-r", "-z", commit).decode("utf-8").split("\0"):
        if not entry:
            continue
        about, path = entry.split("\t", 1)
        mode, _, sha = about.split(" ")
        if mode in ("100644", "100755") and any(fnmatch.fnmatchcase(path, pattern) for pattern in package["files"]):
            names.append(path.removeprefix(base + "/") if base else path)
            objects.append(sha)
    return archive(dict(zip(names, blobs(root, objects), strict=True)))


def blobs(root, objects):
    """What is in these git objects. `git archive` would change line ends on some systems."""
    output = io.BytesIO(git(root, "cat-file", "--batch", data="".join(sha + "\n" for sha in objects).encode()))
    for _ in objects:
        size = int(output.readline().split()[2])
        yield output.read(size)
        output.read(1)


def source_digest(root, name, commit):
    """The digest of what a `build` package is made from: its `sources`, or every file of the commit, and the command."""
    package = package_at(root, name, commit)
    entries = git(root, "ls-tree", "-r", "-z", commit).decode("utf-8").split("\0")
    patterns = package.get("sources", ["*"])
    entries = [entry for entry in entries if entry and any(fnmatch.fnmatchcase(entry.split("\t", 1)[1], pattern) for pattern in patterns)]
    return digest_of(json.dumps([package["build"], package["files"], entries]).encode())


def build(clone, name, pin):
    """The folder with a `build` package. Its source is a clone of the clone, so nothing changes where people work."""
    store = Path(os.environ.get("KOVAR_PACKAGE_CACHE", Path.home() / ".cache/kovar/packages"))
    done, source = store / name / pin["digest"], store / name / "source"
    if done.is_dir():
        return done
    package = package_at(clone, name, pin["commit"])
    print(f"{name}: building {pin['version']}, once for this commit", flush=True)
    if not source.is_dir():
        store.mkdir(parents=True, exist_ok=True)
        git(clone, "clone", "--quiet", "--no-checkout", str(clone.resolve()), str(source.resolve()))
    git(source, "fetch", "--quiet", str(clone.resolve()), pin["commit"])
    git(source, "checkout", "--quiet", "--force", "--detach", pin["commit"])
    # What the source needs itself is beside the clone, not beside the copy.
    environment = {**os.environ, "KOVAR_CLONES": str(clone.resolve().parent)}
    if subprocess.run(package["build"], shell=True, cwd=source, env=environment).returncode:
        raise Problem(f"`{package['build']}` failed in {source}")
    with tempfile.TemporaryDirectory(dir=store / name) as folder:
        made = Path(folder) / "made"
        made.mkdir()
        for pattern in package["files"]:
            found = [path for path in source.glob(pattern) if path.is_file()]
            if not found:
                raise Problem(f"{name}: the build made no `{pattern}`")
            for path in found:
                shutil.copy2(path, made / path.name)
        try:
            made.rename(done)
        except OSError:
            if not done.is_dir():  # else another run was faster
                raise
    return done


def unpack(data, target):
    """Write the files of an archive. The digest was checked; the paths are checked too."""
    shutil.rmtree(target, ignore_errors=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        for entry in tar:
            parts = entry.name.split("/")
            if not entry.isfile() or any(part in ("", ".", "..") or "\\" in part or ":" in part for part in parts):
                raise Problem(f"the archive holds `{entry.name}`, which is not allowed")
            path = target.joinpath(*parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(tar.extractfile(entry).read())


def version_of(root, base, commit="HEAD"):
    """A pre-release of the coming version, with the number of commits up to this one."""
    if git(root, "rev-parse", "--is-shallow-repository").strip() == b"true":
        raise Problem(f"{root} does not have the whole history; run `git fetch --unshallow`")
    return f"{base}-dev.{git(root, 'rev-list', '--count', '--first-parent', commit).decode().strip()}"


# GitHub Packages, as a registry of OCI artifacts


class Registry:
    def __init__(self, name, write=False):
        self.path = f"{ORG}/{name}"
        self.url = f"https://{HOST}/v2/{self.path}"
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        query = urllib.parse.urlencode({"service": HOST, "scope": f"repository:{self.path}:{'pull,push' if write else 'pull'}"})
        headers = {}
        if token:
            headers["Authorization"] = "Basic " + base64.b64encode(f"x-access-token:{token}".encode()).decode()
        self.token = None
        _, body, _ = self.call("GET", f"https://{HOST}/token?{query}", headers=headers)
        self.token = json.loads(body)["token"]

    def call(self, method, url, data=None, headers=None, missing_is_fine=False):
        headers = dict(headers or {})
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        request = urllib.request.Request(url, data=data, method=method, headers=headers)
        # A blob is served from another host, which must not see the token.
        opener = urllib.request.build_opener(NoTokenElsewhere)
        try:
            with opener.open(request, timeout=60) as answer:
                return answer.status, answer.read(), answer.headers
        except urllib.error.HTTPError as error:
            if missing_is_fine and error.code == 404:
                return 404, b"", error.headers
            if error.code in (401, 403, 404):
                raise Problem(
                    f"{HOST}/{self.path}: {error.code}. The package does not exist yet, or this repository may not read it: "
                    f"an owner adds the repository under 'Manage Actions access' on "
                    f"https://github.com/orgs/{ORG}/packages/container/{self.path.split('/')[1]}/settings"
                ) from None
            raise Problem(f"{method} {url.split('?')[0]}: {error.code} {error.read()[:300].decode('utf-8', 'replace')}") from None
        except urllib.error.URLError as error:
            raise Problem(f"{HOST} cannot be reached: {error.reason}") from None

    def manifest(self, tag, missing_is_fine=False):
        status, body, _ = self.call("GET", f"{self.url}/manifests/{tag}", headers={"Accept": MANIFEST}, missing_is_fine=missing_is_fine)
        return None if status == 404 else json.loads(body)

    def blob(self, digest):
        return self.call("GET", f"{self.url}/blobs/sha256:{digest}")[1]

    def upload(self, data):
        digest = f"sha256:{digest_of(data)}"
        if self.call("HEAD", f"{self.url}/blobs/{digest}", missing_is_fine=True)[0] == 404:
            _, _, headers = self.call("POST", f"{self.url}/blobs/uploads/", data=b"")
            place = urllib.parse.urljoin(self.url, headers["Location"])
            place += ("&" if "?" in place else "?") + urllib.parse.urlencode({"digest": digest})
            self.call("PUT", place, data=data, headers={"Content-Type": "application/octet-stream"})
        return {"digest": digest, "size": len(data)}

    def put_manifest(self, tag, manifest):
        self.call("PUT", f"{self.url}/manifests/{tag}", data=json.dumps(manifest).encode(), headers={"Content-Type": MANIFEST})


class NoTokenElsewhere(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, *arguments):
        new = super().redirect_request(request, *arguments)
        if new and new.host != request.host:
            new.remove_header("Authorization")
        return new


def pin_of(manifest):
    """What `.dev/packages.lock` keeps of a published package."""
    notes = manifest["annotations"]
    return {
        "repository": notes["org.opencontainers.image.source"].rsplit("/", 1)[1],
        "version": notes["org.opencontainers.image.version"],
        "commit": notes["org.opencontainers.image.revision"],
        "digest": manifest["layers"][0]["digest"].removeprefix("sha256:"),
    }


# Commands


def publish(root, names, folder=None):
    """Publish each package whose files changed since the newest one. One that is `built` comes from a folder."""
    repository = settings_name(root)
    if folder and len(names) != 1:
        raise Problem("--folder needs the name of one package")
    for package in settings(root).get("publish", []):
        name = package["name"]
        if names and name not in names:
            continue
        if package.get("local") or package.get("built") and not folder:
            continue
        data = archive({p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}) if folder else pack(root, name)
        if len(data) == 2 * tarfile.BLOCKSIZE:
            print(f"{name}: has no files yet")
            continue
        registry, version = Registry(name, write=True), version_of(root, package["version"])
        newest = registry.manifest("dev", missing_is_fine=True)
        if newest and pin_of(newest)["digest"] == digest_of(data):
            print(f"{name}: unchanged since {pin_of(newest)['version']}")
            continue
        if registry.manifest(version, missing_is_fine=True):
            if folder:
                print(f"{name}: {version} was built before")
                continue
            raise Problem(f"{name} {version} exists with other files; a version never changes")
        manifest = {
            "schemaVersion": 2,
            "mediaType": MANIFEST,
            "artifactType": ARCHIVE,
            "config": {"mediaType": "application/vnd.oci.empty.v1+json", **registry.upload(EMPTY)},
            "layers": [{"mediaType": ARCHIVE, **registry.upload(data), "annotations": {"org.opencontainers.image.title": f"{name}-{version}.kovpkg"}}],
            "annotations": {
                "org.opencontainers.image.source": f"https://github.com/{ORG}/{repository}",
                "org.opencontainers.image.version": version,
                "org.opencontainers.image.revision": git(root, "rev-parse", "HEAD").decode().strip(),
                "org.opencontainers.image.description": package.get("about", ""),
            },
        }
        registry.put_manifest(version, manifest)
        registry.put_manifest("dev", manifest)
        back = Registry(name)
        if digest_of(back.blob(pin_of(back.manifest(version))["digest"])) != digest_of(data):
            raise Problem(f"{name} {version} came back with other bytes")
        print(f"{name}: published {version}, {len(data):,} bytes, sha256 {digest_of(data)}")


def settings_name(root):
    flow = root / ".dev/flow.toml"
    return tomllib.loads(flow.read_text("utf-8")).get("repo", root.name) if flow.is_file() else root.name


def from_clone(clone, name, pin):
    """The archive from a clone, if it has the pinned commit and gives the pinned digest."""
    if not (clone / ".git").exists():
        return None
    try:
        data = pack(clone, name, pin["commit"])
    except Problem:
        return None
    return data if digest_of(data) == pin["digest"] else None


def source_is(clone, name, pin):
    """Whether a clone has the source that is pinned."""
    try:
        return (clone / ".git").exists() and source_digest(clone, name, pin["commit"]) == pin["digest"]
    except Problem:
        return False


def fetch(root, names=()):
    """Bring `.packages/` to what the lock says; nothing is loaded when it is there already."""
    pins, folder = lock(root), root / ".packages"
    for use in settings(root).get("use", []):
        name = use["name"]
        if names and name not in names:
            continue
        pin, target, stamp = pins.get(name), folder / name, folder / f"{name}.digest"
        if not pin:
            raise Problem(f"`{name}` is in {SETTINGS} but not pinned; run `python3 .dev/flow/packages.py update {name}`")
        if target.is_symlink():
            print(f"{name}: linked to {target.resolve()}, not the pinned {pin['version']}")
            continue
        if target.is_dir() and stamp.is_file() and stamp.read_text("utf-8") == pin["digest"]:
            continue
        clone = Path(os.environ.get("KOVAR_CLONES", root.parent)) / pin["repository"]
        if pin.get("built"):
            made = build(clone, name, pin) if source_is(clone, name, pin) else None
            data = None
        else:
            made, data = None, from_clone(clone, name, pin)
        if data is None and made is None and pin.get("local"):
            raise Problem(f"{name} {pin['version']} comes from a clone only: {clone} has to have commit {pin['commit'][:12]}; clone it, or `git fetch` there")
        if data is None and made is None:
            try:
                data = Registry(name).blob(pin["digest"])
            except Problem as problem:
                raise Problem(f"{problem}\n     A clone in {clone} that has commit {pin['commit'][:12]} works too: clone it, or `git fetch` there.") from None
        if made is None and digest_of(data) != pin["digest"]:
            raise Problem(f"{name} {pin['version']}: the digest is not the pinned one")
        folder.mkdir(exist_ok=True)
        (folder / ".gitignore").write_text("*\n", "utf-8")
        stamp.unlink(missing_ok=True)
        if made:
            shutil.rmtree(target, ignore_errors=True)
            shutil.copytree(made, target)
        else:
            unpack(data, target)
        for pattern in use.get("executable", []):
            for path in target.glob(pattern):
                path.chmod(0o755)
        stamp.write_text(pin["digest"], "utf-8")
        print(f"{name}: {pin['version']} is in {target.relative_to(root)}")


def newest(clone, name):
    """The newest commit in origin/dev that changed the package: only that one is sure to be published."""
    with contextlib.suppress(Problem):  # without a network, what was fetched before
        git(clone, "fetch", "--quiet", "origin", "dev")
    package = package_at(clone, name, "origin/dev")
    if package.get("build"):
        paths = [*package["sources"], SETTINGS] if "sources" in package else ["."]
    else:
        paths = [*package["files"], SETTINGS]
    commit = git(clone, "log", "-1", "--format=%H", "origin/dev", "--", *paths).decode().strip()
    return package_at(clone, name, commit), commit


def beside(root, name):
    """The clone that gives this package, if there is one beside this repository."""
    owners = tomllib.loads((Path(__file__).resolve().parent / "repositories.toml").read_text("utf-8"))
    owner = next((repo for repo, about in owners.items() if name in about.get("packages", [])), None)
    clone = Path(os.environ.get("KOVAR_CLONES", root.parent)) / (owner or "")
    return clone if owner and (clone / ".git").exists() else None


def update(root, names, clone):
    used = [use["name"] for use in settings(root).get("use", [])]
    for name in names or used:
        if name not in used:
            raise Problem(f"add `[[use]]` with `name = \"{name}\"` to {SETTINGS} first")
        update_one(root, name, clone or beside(root, name))


def update_one(root, name, clone):
    if clone:
        package, commit = newest(clone, name)
        pin = {
            "repository": settings_name(clone), "version": version_of(clone, package["version"], commit),
            "commit": commit, "digest": source_digest(clone, name, commit) if package.get("build") else digest_of(pack(clone, name, commit)),
        }
        pin |= {"local": True} if package.get("local") else {}
        pin |= {"built": True} if package.get("build") else {}
    else:
        pin = pin_of(Registry(name).manifest("dev"))
    pins = lock(root)
    if pins.get(name, {}).get("digest") == pin["digest"]:
        print(f"{name}: {pins[name]['version']} is the newest")
    else:
        pins[name] = pin
        (root / LOCK).write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n", "utf-8")
        print(f"{name}: pinned {pin['version']}")
    unlink(root / ".packages" / name)
    fetch(root, [name])


def unlink(target):
    if target.is_symlink():
        target.unlink()


def link(root, name, clone):
    package = next((entry for entry in settings(clone).get("publish", []) if entry["name"] == name), None)
    if not package:
        raise Problem(f"{clone} publishes no package `{name}`")
    if package.get("build"):
        raise Problem(f"`{name}` is built and cannot be linked; pin a commit with `update {name} --from {clone}`")
    target = root / ".packages" / name
    target.parent.mkdir(exist_ok=True)
    (target.parent / ".gitignore").write_text("*\n", "utf-8")
    unlink(target)
    shutil.rmtree(target, ignore_errors=True)
    target.symlink_to(clone.resolve() / package.get("root", ""), target_is_directory=True)
    print(f"{name}: {target} is now {target.resolve()}; `update {name}` ends that")


def problems_in(root, owners):
    """What is wrong with the settings and the lock. `owners` maps a package to the repository that may publish it."""
    problems, own, pins, me = [], settings(root), lock(root), settings_name(root)
    for package in own.get("publish", []):
        name = package.get("name", "")
        if not NAME.fullmatch(name) or bool(package.get("files")) == bool(package.get("built")) or not re.fullmatch(r"\d+\.\d+\.\d+", package.get("version", "")):
            problems.append(f"{SETTINGS}: package `{name}` needs a name in lower case, `files` or `built = true`, and a `version` such as 0.3.0")
        elif package.get("build") and not package.get("local"):
            problems.append(f"{SETTINGS}: `{name}` has `build`, so it needs `local = true`")
        elif owners.get(name) != me:
            problems.append(f"{SETTINGS}: `{name}` is not a package of this repository in .dev/flow/repositories.toml")
    uses = [use.get("name", "") for use in own.get("use", [])]
    for name in uses:
        pin = pins.get(name)
        if name not in owners:
            problems.append(f"{SETTINGS}: no repository publishes `{name}`")
        elif not pin:
            problems.append(f"{LOCK}: `{name}` is not pinned; run `python3 .dev/flow/packages.py update {name}`")
        elif pin["repository"] != owners[name] or not re.fullmatch(r"[0-9a-f]{64}", pin["digest"]):
            problems.append(f"{LOCK}: the pin of `{name}` is not one that `update` wrote")
    problems += [f"{LOCK}: `{name}` is pinned but not used" for name in sorted(pins.keys() - set(uses))]
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path.cwd(), help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("fetch", "publish"):
        commands.add_parser(command).add_argument("names", nargs="*")
        if command == "publish":
            commands.choices[command].add_argument("--folder", type=Path, help="the files of a package that is `built`")
    one = commands.add_parser("update")
    one.add_argument("names", nargs="*")
    one.add_argument("--from", dest="clone", type=Path)
    one = commands.add_parser("link")
    one.add_argument("name")
    one.add_argument("clone", type=Path)
    one = commands.add_parser("pack")
    one.add_argument("name")
    one.add_argument("out", type=Path)
    options = parser.parse_args(argv)
    root = options.root.resolve()
    try:
        if options.command == "fetch":
            fetch(root, options.names)
        elif options.command == "publish":
            publish(root, options.names, options.folder)
        elif options.command == "update":
            update(root, options.names, options.clone)
        elif options.command == "link":
            link(root, options.name, options.clone)
        else:
            options.out.write_bytes(pack(root, options.name))
    except Problem as problem:
        print(problem, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

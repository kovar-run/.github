# Repositories policy

Which code goes into which repository, and how the repositories use each other's code. Avaye decided on 23 December 2026 that code is written in the repository that owns it and not all in `kovar`, and that the repositories share it as packages, for now through GitHub Packages.

The map is [`repositories.toml`](https://github.com/kovar-run/.github/blob/dev/flow/repositories.toml), in every repository as `.dev/flow/repositories.toml`. `./check` reads it: a new folder that is not in the map, Kovar source outside its places and an `@kovar/` package outside `batteries` and `frameworks` fail. The map also says which repositories each one needs. `python3 .dev/flow/readme.py` writes that list into the README, and `./check` compares it.

## Where code goes

Take the first line that fits.

| What you write | Repository |
|---|---|
| a rule of the language, the grammar, a table of codes or laws, the reference parser | `spec` |
| a program or test that holds for every compiler | `conformance` |
| a model or a proof | `verification` |
| a module of `std.*` | `std` |
| an `@kovar/…` package that is not a framework, or a provider for one | `batteries` |
| `@kovar/app`, `server`, `ui`, `webapp`, `mobile`, `desktop` | `frameworks` |
| the service that keeps packages, its index and mirror | `registry` |
| a program whose speed is measured | `benchmarks` |
| a program for people to read | `examples`; the short ones that the guide of the `kovar` command runs stay beside it |
| a grammar, theme or extension for an editor | `editors`; the language server is in `kovar` |
| text of a book | `book` |
| kovar.run | `website` |
| a logo or drawing | `brand` |
| a policy, or a file that every repository has | `.github` |
| a compiler, the runtime, a tool behind the `kovar` command, a test of what is private to one of them | `kovar` |

`kovar` is last on purpose: code goes there only when no other line fits. If a task needs a change in two repositories, it makes two pull requests.

## How a repository uses another one

1. **A repository never holds the source of another one.** It uses a package, pinned by its SHA-256 digest.
2. **The owner publishes, and the user pins.** `[[publish]]` and `[[use]]` in `.dev/packages.toml` say what; `.dev/packages.lock` holds the pins and is written only by the tool. After a merge into `dev`, CI of the owner publishes what changed as `<next version>-dev.<number of commits>`. A version never changes.
3. **An update is a pull request in the repository that uses the package.** So a change in one repository never breaks another one's `dev`.
   A package that only our own machines need is `local = true`: nothing is uploaded, and no repository needs read access for it. It comes from a clone beside the repository, pinned by commit and digest like every other one. That is the normal kind. Uploaded are only those that a workflow on GitHub uses.
4. **`.packages/` is not committed.** `./check` fills it before the steps run. It takes a package from a clone beside the repository when that has the pinned commit, and from `ghcr.io` otherwise, so people and agents with clones need no token for packages.
5. **Dependencies go one way:**

   ```text
   spec ──► conformance ──► kovar, std, batteries, frameworks, editors
   std ───► kovar ──► batteries ──► frameworks
   benchmarks (programs) ──► kovar        brand ──► book ──► website
   benchmarks (results) ───► website
   toolchain of kovar ──► conformance, benchmarks, examples, book and the tests of std
   ```

   The toolchain that tests a repository is an older, pinned one, so this is no circle.

The kinds of package:

| Kind | In `[[publish]]` | Examples |
|---|---|---|
| files, uploaded | `files` | `std`, `spec-tools`, `conformance` |
| files, from a clone only | `files`, `local = true` | `spec-text`, `std-docs`: the text that the books and the website are made from |
| a program, built from the pinned commit | `build`, `files`, `local = true` | `toolchain`: the `kovar` command. It is built once for each commit and kept in `~/.cache/kovar/packages` |

A test never reaches into `../kovar` or another clone by itself: what it finds there is whatever somebody left. It uses `.packages/`.

The commands, with `std` as the example:

```sh
python3 .dev/flow/packages.py update             # pin the newest merged version of every package it uses
python3 .dev/flow/packages.py update std         # only this one
python3 .dev/flow/packages.py link std ../std    # use your clone of std while you change both
python3 .dev/flow/packages.py update std --from ../std   # from this clone; the default is the one beside the repository
```

## A change that needs two repositories

Most often this is `std` and the compiler. Each step is a pull request that is green on its own:

1. **The one that is used first.** If std needs a new intrinsic, `kovar` learns it and still accepts the std that is pinned. If the compiler needs a new function of std, `std` gets it.
2. **Then the user.** Work on both with `link`; after the first merge, `update` and merge the second.
3. **Then take away** what nobody uses any more.

To ask another repository for something, see [repository leads](repository-leads.md).

## Code that is in the wrong place

The map lists it under `leaving`, with its new home. It may change until it moves, so that running work does not stop. The task that owns it moves it when its open pull requests are merged:

1. Add it in the new repository, with its tests, in one pull request that changes nothing else, and publish it.
2. In the old one, use the package, delete the copy, and delete the line under `leaving` in the map.

Nobody else moves it, and nobody starts a second copy.

## GitHub Packages, for now

- GitHub Packages knows npm, Maven, Gradle, NuGet, RubyGems and containers, but not Kovar. The packages are therefore OCI artifacts in the container registry, `ghcr.io/kovar-run/<name>`. Their one file is the archive of [REGISTRY.md §10](https://github.com/kovar-run/spec/blob/dev/spec/REGISTRY.md), so digests stay the same when Kovar's own registry takes over (stage 6 of the build plan).
- They are private while the repositories are. The workflow of another private repository may read one only after an owner adds that repository under **Manage Actions access** in the settings of the package. No API does this. Public packages need nothing.
- `@kovar/…` packages use the same way from their first release, and `kovar.toml` names them as it will with the registry.

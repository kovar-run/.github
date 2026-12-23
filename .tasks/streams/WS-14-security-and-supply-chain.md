# WS-14 Security and supply chain

**Lives in (build plan wording):** all repositories, `kovar-infra`
**Components:** signing, TUF, SBOM, advisories, hardening, audits

**Purpose:** Safe by default and verifiable from source to binary.

**Done when:** Signed and reproducible releases; advisories handled on time; external audits passed.

| Package | Stage · release | Milestone | Work | State |
|---|---|---|---|---|
| WP-14.1 | 1 · Gate 0 | M1 Executable language foundation | threat model; SECURITY.md and disclosure policy | in-progress (claude) |
| WP-14.2 | 2 · 0.1 | M1 Executable language foundation | parser fuzzing; no network in `check` | todo |
| WP-14.4 | 4 · 0.3 | M2 Safe native language | lockfile digests; reproducible builds; no build scripts or install hooks | todo |
| WP-14.6 | 6 · 0.5 Beta | M3 Concurrent infrastructure language | offline-root key ceremony; signed toolchain; TUF roles; SBOM; hardened binaries (L-69); package signing (L-15) | todo |
| WP-14.7 | 7 · 0.6 | M3 Concurrent infrastructure language | security review of `std.tls`, `std.http`, `fs.Root`, decoders | todo |
| WP-14.10 | 10 · 0.9 (release candidate line) | M5 Kovar 1.0 | external audit of compiler, runtime, std and registry; CRA-oriented vulnerability handling live: `security.txt`, disclosure policy, advisory response times (TOOLING-RELEASE §4a) | todo |
| WP-14.11 | 11 · 1.0 | M5 Kovar 1.0 | CVE process; 72-hour fixes for Core batteries | todo |
| WP-14.13 | 13 · 1.2 | M6 Application frameworks | diverse double-compiling in CI | todo |
| WP-14.14 | 14 · 1.3 | M6 Application frameworks | DDC on independent builders for every release | todo |
| WP-14.16 | 16 · every release after (continuous) | — | yearly audit; key rotation drills | todo |

Stage 0 (design baseline) is done. Update the State column as packages move; detail goes in `.tasks/items/`.

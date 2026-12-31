# WS-21 Community, governance and adoption

**Lives in (build plan wording):** `kovar` (GOVERNANCE.md)
**Components:** RFCs, contributors, studies, stewardship

**Purpose:** Make Kovar a project others can trust and join.

**Done when:** Public process for every change; adoption goals (TOOLING §7) measured.

| Package | Stage · release | Milestone | Work | State |
|---|---|---|---|---|
| WP-21.1 | 1 · Gate 0 | M1 Executable language foundation | CONTRIBUTING, code of conduct, RFC process, governance document; licence files (`MIT OR Apache-2.0`, CC BY 4.0 for spec and books), DCO check, trademark policy draft (KD-141) | done (2026-12-23) |
| WP-21.3 | 3 · 0.2 Preview | M2 Safe native language | first people from outside: their issues, `accepted` by a person, and the first new members of the team | todo |
| WP-21.3a | 3 · 0.2 Preview | M2 Safe native language | macOS tests of `kovar` and `conformance` on a Mac of the project (`flow/mac.py`) | done (2026-12-24) |
| WP-21.3b | 3 · 0.2 Preview | M2 Safe native language | every new task and feature has its row, held up by `./check tasks` and `merge.py` | done (2026-12-24) |
| WP-21.3c | 3 · 0.2 Preview | M2 Safe native language | builders and testers with two queues over all repositories (`flow/lanes.py`) | done (2026-12-30) |
| WP-21.3d | 3 · 0.2 Preview | M2 Safe native language | known faults before new tasks: `flow/lanes.py` shows builders the issues that nobody has, by their labels | done (2026-12-30) |
| WP-21.3e | 3 · 0.2 Preview | M2 Safe native language | outside contributions are issues, with code in them if wanted; only the team opens pull requests; how to join; the same guide in every repository | in-progress (Procaseycash) |
| WP-21.3f | 3 · 0.2 Preview | M2 Safe native language | each round over the repositories also shows left branches, settled issues that are open, and too many pull requests (`flow/round.py`) | done (2026-12-31) |
| WP-21.6 | 6 · 0.5 Beta | M3 Concurrent infrastructure language | adoption study with 20 or more developers; `!` comprehension test (KD-35) | todo |
| WP-21.10 | 10 · 0.9 (release candidate line) | M5 Kovar 1.0 | 1.0 readiness review | todo |
| WP-21.11 | 11 · 1.0 | M5 Kovar 1.0 | compatibility promise and editions policy; trademark policy final and the *Kovar-compatible* conformance programme; commercial offerings described around the open core, never inside it (GOVERNANCE §2) | todo |
| WP-21.12 | 12 · 1.1 | M6 Application frameworks | community battery programme (Incubating tier) | todo |
| WP-21.16 | 16 · every release after (continuous) | — | steering group or foundation; yearly survey | todo |

Stage 0 (design baseline) is done. Update the State column as packages move; detail goes in `.tasks/items/`.

# 2026-12-23 · claude · the hard rule

**Goal:** "faster than Rust, with C and Go measured beside it, and nothing safe or secure given up" is a hard rule for all repositories and agents (Avaye, 23 December 2026).

**Changed:** `flow/hard-rule.txt` stands at the top of every `AGENTS.md`; `sync.py` writes it and `./check rule` compares it. The performance policy, the agent policy, the contribution guide and the pull request template say the same.

**Checked:** `./check`.

**Next:** copy it to all repositories; C and Go programs in `benchmarks`.

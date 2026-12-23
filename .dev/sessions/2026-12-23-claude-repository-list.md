# 2026-12-23 · claude · WP-21.1

**Goal:** the front page of the organisation and every README list the repositories, and say which others each one needs (Avaye, 23 December 2026).

**Changed:** `flow/repositories.toml` has `needs`; `flow/readme.py` writes the list, `sync.py` runs it, and `./check readme` compares it. The front page no longer says that nothing is built.

**Checked:** `./check`, and `./check readme` in all 15 repositories.

**Next:** sync to the other repositories.

# Agent setup

Every agent reads `AGENTS.md` at the repository root; the files here only add what is specific to one tool.

| Agent | File | Entry point it loads |
|---|---|---|
| Claude Code | [claude.md](claude.md) | `CLAUDE.md` (imports `AGENTS.md`) |
| OpenAI Codex | [codex.md](codex.md) | `AGENTS.md` |
| Cursor | [cursor.md](cursor.md) | `AGENTS.md` (via project rules) |
| Gemini CLI | [gemini.md](gemini.md) | `AGENTS.md` (configure `contextFileName`) |

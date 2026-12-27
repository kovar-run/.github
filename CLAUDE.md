# CLAUDE.md

@AGENTS.md

## Claude Code notes

- Follow `AGENTS.md` above; it is the single source of instructions. Claude-specific setup is in `.dev/agents/claude.md`.
- Start from `dev`: `git switch dev && git pull`, then `git switch -c <type>/<topic>`.
- Use plan mode for anything touching more than one register or more than five files.
- Commit, push and merge only as Procaseycash (see Rules in `AGENTS.md`). No `Co-Authored-By:` or `Claude-Session:` trailer and no "Generated with Claude Code" line; `.claude/settings.json` turns them off.

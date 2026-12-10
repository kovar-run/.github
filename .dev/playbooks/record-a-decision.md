# Record a design decision

1. Find the register (design policy table) and the next free id.
2. Add the entry with status **Draft**: decision, reason, alternatives, date, who.
3. Change every affected text in the same branch (spec, book, fixtures backlog, models).
4. Open the pull request; a maintainer marks it **Decided** on merge.
5. Open follow-up tasks in the other repositories that must change.

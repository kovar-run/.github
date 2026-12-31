# 2026-12-31: the package with the text of the books

Avaye decided on 31 December that the PDFs and the built pages leave `book`, and that `website` makes them (book #108).

- `book` gives the package `book-text`; `website` needs `conformance` too, for the Spec Tracker.
- Synced into `book` and `website`. The other repositories get it with the next sync.
- Later, when nothing uses `book-site` any more: remove it, and move the needs of the Reference and the Tracker from `[book.needs]` to `[website.needs]`.

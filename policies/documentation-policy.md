# Documentation policy

- **Plain, exact English.** Short sentences, active voice, full sentences in prose. Define a term the first time it appears.
- **The spec wins.** Normative text lives only in `spec`; books teach it and link to it. A difference is a gap, not a choice.
- **Every teaching chapter** ends with Edge cases (indexed in Appendix C), Coming from… notes and Exercises.
- **Every code example** is complete enough to compile once the toolchain exists, and will be doc-tested against a pinned toolchain.
- **Status honesty.** Unimplemented features say so; plans are labelled as plans; numbers are targets until measured.
- **Per-repository docs** live in `.docs/` (working documents that support the repo's plan) or in the repository's published folders (`docs/`, `learn-kovar/`, `spec/`). `.docs/` is for contributors and agents; published folders are for readers.
- **Every repository says how it is tested and documented** in `.docs/testing.md` and `.docs/documentation.md`, both linked from its README.
- **Generated files** (`*.html` pages, `workplan.json`) are never edited by hand; change the generator and rerun it.
- **Large files stay out of git.** The private Google Drive folder [Kovar](https://drive.google.com/drive/folders/1CxoqtOYwRZJU1qQGTVtJgzB3DdgR4c4g) keeps the newest PDFs of the books ("Books (PDF)") and a backup of the project files ("Project files"). Only the owner can open it. GitHub stays the source of truth, and no keys or passwords go into the folder.

## How a documentation change moves

1. **Same pull request.** A change to behaviour, a format, a command or a layout updates its documentation in the same pull request. The pull request template asks for it.
2. **One home.** Each fact has one home, and other places link to it: rules in `spec`, teaching in `book`, a module or package's design in its own repository's `docs/`, contributor notes in `.docs/`.
3. **Checked.** `./check` proves that links and anchors resolve, that code blocks are closed and name their language, and that tables agree with the files they describe. Use `kov` for Kovar code: `tools/check_blocks.py` in [spec](https://github.com/kovar-run/spec) parses those blocks, and a second word on the fence (`lines`, `tokens`, `error E0104`, `no-parse`) says how. Use `text` for output and diagrams.
4. **Published.** The text of the books is in `book`; `website` makes the pages and PDFs of the books and of the reference from it, and shows them on kovar.run. From 0.3, API reference pages come from doc comments through `kovar doc`; until then the design documents in `docs/` are the reference.
5. **Local decisions.** A choice about tooling or layout that is not a language decision is an ADR in `.docs/adr/`.

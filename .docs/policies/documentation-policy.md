# Documentation policy

- **Plain, exact English.** Short sentences, active voice, full sentences in prose. Define a term the first time it appears.
- **The spec wins.** Normative text lives only in `spec`; books teach it and link to it. A difference is a gap, not a choice.
- **Every teaching chapter** ends with Edge cases (indexed in Appendix C), Coming from… notes and Exercises.
- **Every code example** is complete enough to compile once the toolchain exists, and will be doc-tested against a pinned toolchain.
- **Status honesty.** Unimplemented features say so; plans are labelled as plans; numbers are targets until measured.
- **Per-repository docs** live in `.docs/` (working documents that support the repo's plan) or in the repository's published folders (`docs/`, `learn-kovar/`, `spec/`). `.docs/` is for contributors and agents; published folders are for readers.
- **Generated files** (`*.html` pages, `workplan.json`) are never edited by hand; change the generator and rerun it.

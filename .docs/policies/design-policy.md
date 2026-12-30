# Design policy

Kovar is designed before it is built. The design is the product until Gate 0; it must stay consistent, traceable and honest.

## Principles every design choice is tested against

1. **Simple and idiomatic.** Syntax inspired by TypeScript, Java, Rust, Go, Swift and Zig, without their accidental complexity. One obvious way to do common things.
2. **Visible costs.** Allocation, copying, borrowing (`&T`, `&mut T`), failure (`!`, `Result`) and effects are visible in the source.
3. **Safety by default.** Core laws are always on; Default laws are on with an audited opt-out; Opt-in laws are few.
4. **No runtime magic.** No runtime reflection or DI container; wiring and derives are generated at compile time.
5. **Self-hosting.** std, runtime and all first-party libraries are written in Kovar; the compiler becomes self-hosting at 1.3 (KD-101).
6. **Fast by design.** A proposal says what it costs at run time, also for those who do not use it, and that cost is nothing (KD-237, [performance policy](performance-policy.md)).
7. **Evidence before claims.** No unmeasured numbers in public; comparisons name the other side's version and check date.

## Names

- `camelCase` for functions, `PascalCase` for types, whole words (KD-34; std `docs/00-overview.md` has what `from`, `into`, `as` and `to` mean).
- **One spelling for one thing, in every type and package.** Where JavaScript, TypeScript and Java write a name in the same way, Kovar takes that: it is what people and models write first, and a wrong guess costs another round.
- So upper and lower case are `toUpperCase`, `toLowerCase`, `isUpperCase`, `isLowerCase`, `toAsciiUpperCase` and `toAsciiLowerCase`, never `…Uppercase` or `…Lowercase`.
- A name that has to change stays for one release as `@deprecated` with `@migrate`, so `kovar fix --migrations` changes the programs (STB-014).

## How a decision is made and recorded

| Kind | Register | Id |
|---|---|---|
| Language, std, tooling, ecosystem | spec `DECISIONS.md` | `KD-nn` |
| Gaps and inconsistencies found | spec `GAPS.md` | `GP-nn`, `IC-nn` |
| Laws | spec/VERIFICATION, `laws.toml` | `L-nn` |
| Frameworks | book `learn-kovar-frameworks/DECISIONS.md` | `FD-nn` |
| Frameworks language gaps | book `learn-kovar-frameworks/GAPS.md` | `GF-nn` |
| Brand | website `.docs/brand/DECISIONS.md` | `BR-nn` |
| Edge cases | book Appendix C | `EC-nnn` |

- Ids are never reused or renumbered. Take the next free id from the register.
- Each entry states the decision, who decided (Avaye, or the editor under delegation), the date, the reason and the alternatives rejected.
- A decision lands with everything it touches in the same change set: spec text, book text, a conformance fixture (or its backlog entry), and a TLA+/Lean model when it concerns concurrency, resources or protocols.
- Text that is an assumption without a source is marked **(guess)**.

## Change process (RFC-light)

1. Open an issue in `spec` (or `book` for frameworks) describing the problem and options.
2. Draft the change on a `spec/…` branch; add the register entry with status Draft.
3. Review; on acceptance mark it Decided and open the follow-up tasks in the affected repos (`.tasks/`).
4. Model-check where relevant (`verification`), add fixtures (`conformance`), update the books (`book`).

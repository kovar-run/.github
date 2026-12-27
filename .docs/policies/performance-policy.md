# Performance policy

Kovar is to be faster than Rust and the other languages it learned from, and as safe and secure as its rules say (Avaye, 23 December 2026; KD-237, KD-261). This holds for everything written here: both compilers, the runtime, `std`, the batteries, the frameworks and the tools. The normative rules, the targets of each release and the limits are in [`spec/PERFORMANCE.md`](https://github.com/kovar-run/spec/blob/dev/spec/PERFORMANCE.md). This page says how we work so that they come true.

## The rule

1. **Faster than Rust, not equal to it.** Each language feature, `std` function, battery, tool and compiler stage is measured beside Rust, and beside C and Go where they can do the same.
2. **Nothing is traded away for speed:** no check that was not proved useless, no undefined behaviour in safe code, no wrong answer, no weaker protection against an attacker, no broken standard. Work on secrets takes the same time for every secret.
3. **Done means measured and ahead.** Equal is done only when the measurement also shows that the machine is the limit, such as one instruction or one call of the system. "As fast as Rust" is not reported as won.
4. **Few tokens is a goal too** (Avaye, 27 December 2026). People and AI agents pay for each token of a program that they read or write. A program in Kovar needs no more tokens than the same program in Rust, Go, C, C++, Zig or Java, on average over the benchmarks, and becomes shorter without hiding what it costs or giving up a check. Memory is counted in the same way: the most that a program uses, and how often it asks for more.
5. **Each stage of the build plan proves it** for what it adds before it ends. What is still behind comes before new work of the next stage.

The same text, shorter, stands in the `AGENTS.md` of every repository, and `./check rule` keeps it there. An argument that something "should be fast" is where the work starts, never where it ends.

## Write it

1. **Look before you write.** Find out how the best implementations do it: the standard libraries of Rust, C, C++, Zig and Go, the fastest library for the task in any language, and papers. Try at least one way that Rust does not use. Name the way you follow and the one you want to beat, in the design document or the task.
2. **Choose by numbers.** With two reasonable ways, measure both with real sizes: a few, many, and too many for the cache. Keep the faster one, and write down what was tried.
3. **Costs are part of the interface.** Each public item says how its time grows and whether it allocates. There is a form that writes into a buffer of the caller, and one that reads without a copy, where the data allow it.
4. **New interfaces are welcome** when they make a program faster or better, also where an established standard exists. The standard is still followed in full, its test suite still passes, and the addition is marked as ours.
5. **Bold ways are welcome, with their reason.** A way that no other language takes stands beside why it is safe: a rule of the spec, a model in `verification`, or a test. A benchmark with a wrong answer has no result.
6. **A language feature brings its cost.** Its entry in `data/costs.toml` of `spec` says what it costs, what Rust, C and Go need, and how Kovar gets ahead ([COSTS.md](https://github.com/kovar-run/spec/blob/dev/spec/COSTS.md)).

## Measure it

1. **A feature is done when its speed is known.** What runs often has a program in [`benchmarks`](https://github.com/kovar-run/benchmarks), beside programs that do the same work in Rust, C and Go, or a fixture in `perf/` of `conformance`.
2. **Fair in every direction,** or the numbers do not count (Avaye, 27 December 2026):
   - The same work and the same output in each language, which the runner checks.
   - Each program is written the way a good programmer of that language writes it, with what its standard library has. Who knows a better way for the other language uses it there.
   - The usual release settings for each, and the wide vectors of the processor for all when Kovar uses them by itself.
   - No program of Kovar is tuned to look better, and no compiler treats a benchmark in a special way.
   - What is lost is shown beside what is won.
   - The better idea of one Kovar compiler goes into the other as well.
3. **Compare before and after.** For a change in the compiler, the runtime or the library:

   ```sh
   python3 ../benchmarks/harness/changed.py <old kovar> <new kovar>   # instructions; the same on every machine
   python3 ../benchmarks/harness/gaps.py <folder of drafts>           # where Kovar is behind, the largest loss first
   python3 ../benchmarks/harness/gaps.py <folder of drafts> --std ../std   # each std module against Rust
   ```

4. **A slower program stops the change:** more than 2% in one program or 0.5% over all of them. If it has to be, the pull request says why, what was gained and who agreed.
5. **A gap is a bug.** Where Kovar is not ahead of Rust in time, or needs more time or memory than C, C++, Zig or Go, it gets a task with the number. The task closes with a new measurement, and never with an explanation.
6. **Count the tokens.** `python3 ../benchmarks/harness/tokens.py` counts each program beside the other languages. A program that needs more tokens than the one in Rust gets a task: first the program is written with what `std` has, then `std` gets what is missing, and only then is the language changed. The frameworks count their tutorial apps in the same way.
7. **Numbers from a shared machine are drafts.** They guide the work and are not published (GOVERNANCE §3).

## Say it

A branch that changes code that has to be fast says in a commit message what was measured:

```text
Speed: text -63% instructions, others unchanged (changed.py); 0.82 of the time of Rust (draft)
Speed: no change (changed.py)
Speed: none, only error messages changed
```

`./check --commits origin/dev` asks for one such line when a branch touches a path under `[speed]` in `.dev/flow.toml`. The pull request repeats it. Write what you saw. "Not measured, because …" is an honest line, and the reviewer decides whether it is enough.

## Before there is code

`std` and the batteries are designed before they are built. Their documents already say what each operation costs, what it allocates, what Rust, C and Go need for the same, how Kovar gets ahead, and which program will show it.

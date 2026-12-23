# Performance policy

Kovar is meant to be as fast and as small as a program in C++ or Rust, and faster where it can be (Avaye, 23 December 2026; KD-237). This holds for everything written here: both compilers, the runtime, `std`, the batteries, the frameworks and the tools. The normative rules, the targets of each release and the limits are in [`spec/PERFORMANCE.md`](https://github.com/kovar-run/spec/blob/dev/spec/PERFORMANCE.md). This page says how we work so that they come true.

## The rule

**The fastest known way that is safe and correct, shown by a measurement.** An argument that something "should be fast" is where the work starts, never where it ends.

## Write it

1. **Look before you write.** Find out how the best implementations do it: the standard libraries of Rust, C++, Zig and Go, and the fastest library for the task. Name the one you follow and the one you want to beat, in the design document or the task.
2. **Choose by numbers.** With two reasonable ways, measure both with real sizes: a few, many, and too many for the cache. Keep the faster one, and write down what was tried.
3. **Costs are part of the interface.** Each public item says how its time grows and whether it allocates. There is a form that writes into a buffer of the caller, and one that reads without a copy, where the data allow it.
4. **New interfaces are welcome** when they make a program faster or better, also where an established standard exists. The standard is still followed in full, its test suite still passes, and the addition is marked as ours.
5. **Nothing is traded away for speed:** not safety, not a correct answer, not a standard. A benchmark with a wrong answer has no result.

## Measure it

1. **A feature is done when its speed is known.** What runs often has a program in [`benchmarks`](https://github.com/kovar-run/benchmarks), beside programs that do the same work in the other languages, or a fixture in `perf/` of `conformance`.
2. **Fair in both directions.** The same work, the same output, the usual release settings, and the best way that each language has. The better idea of one compiler goes into the other as well.
3. **Compare before and after.** For a change in the compiler, the runtime or the library:

   ```sh
   python3 ../benchmarks/harness/changed.py <old kovar> <new kovar>   # instructions; the same on every machine
   python3 ../benchmarks/harness/gaps.py <folder of drafts>           # where Kovar is behind, the largest loss first
   ```

4. **A slower program stops the change:** more than 2% in one program or 0.5% over all of them. If it has to be, the pull request says why, what was gained and who agreed.
5. **A gap is a bug.** Where Kovar is slower or needs more memory than Rust, C++, Zig or Go, it gets a task with the number. The task closes with a new measurement, and never with an explanation.
6. **Numbers from a shared machine are drafts.** They guide the work and are not published (GOVERNANCE §3).

## Say it

A branch that changes code that has to be fast says in a commit message what was measured:

```text
Speed: text -63% instructions, others unchanged (changed.py)
Speed: no change (changed.py)
Speed: none, only error messages changed
```

`./check --commits origin/dev` asks for one such line when a branch touches a path under `[speed]` in `.dev/flow.toml`. The pull request repeats it. Write what you saw. "Not measured, because …" is an honest line, and the reviewer decides whether it is enough.

## Before there is code

`std` and the batteries are designed before they are built. Their documents already say what each operation costs, what it allocates, which implementation it has to beat, and which program will show it.

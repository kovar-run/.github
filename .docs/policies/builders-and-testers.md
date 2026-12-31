# Builders and testers

How agents keep building while others test. Avaye decided on 30 December 2026 that nobody who builds waits for a test, and that whoever tests also repairs and merges. It adds to the [repository leads policy](repository-leads.md); every other rule stays.

## The roles

| Role | Does | Never does |
|---|---|---|
| **Coordinator** (one) | starts the others, gives each its repositories, sets the order between repositories, starts an agent again when its round is over, reports | long work of its own that would hold up the others |
| **Builder** | takes the next piece of work, writes code, tests and texts, pushes, hands over, takes the next one at once | wait for a test, merge, hold the test machine |
| **Tester** (one for each repository or group) | reads each change, tests it, repairs what fails, measures, merges | start new features, loosen a test |

The groups are those of the [leads](https://github.com/kovar-run/kovar/blob/dev/plan/10-repository-leads.md): `kovar` alone; `spec`, `conformance`, `verification`, `std` and `batteries`; all others.

## GitHub holds the state

It outlives an agent, a session and a restart. No other list says whose turn it is.

| Pull request | Whose turn |
|---|---|
| draft | the builder's: the text says what is missing |
| draft with the label `returned` | the builder's, before anything else: the last comment says why |
| ready | the tester's. The builder does not push to it any more |

A line `After: kovar-run/<repository>#<number>` in the text names what has to be merged first. `python3 flow/lanes.py` in `.github` shows both queues of every repository in the order to take them, and `--role builder` or `--role tester` with names of repositories shows one agent its own work.

## A builder

1. Take the first that there is, in this order: a returned pull request, a draft that can be finished, an issue that nobody has, the next open package in `.tasks/plan.md` and `.tasks/streams/`. **Known faults go before new tasks:** what exists has to be right and fast before more is built on it.
2. Claim it first: the stream row says `in-progress`, and a draft pull request is open, before the work is long. One task has one owner.
3. Group small tasks that touch the same files into one pull request. Keep apart what can fail for different reasons.
4. Hand over when the new tests have compiled and run once, the text says what was and was not checked, and `dev` is merged in. A change of the compiler is in both compilers.
5. **While a repository has more than 15 open pull requests, open one new one only for each that you finished.** **(guess)** Above that, more pull requests only make more conflicts, and nothing is merged sooner.

## Issues

An issue from outside waits until a person of the team has given it the label `accepted` ([CONTRIBUTING.md](https://github.com/kovar-run/.github/blob/dev/CONTRIBUTING.md)); `flow/lanes.py` leaves it out until then.

What an agent notices beside its work becomes an issue in the repository where the repair belongs, with the program or number that shows it. It is not kept in a report or a session. One label says when it is taken:

| Label | What | Order |
|---|---|---|
| `safety` | reads or writes wrong memory, lets a stranger stop or misuse a program | first |
| `bug` | a wrong result, a wrong refusal, a rule that is not enforced | second |
| `speed` | slower or larger than the best of the others, with the number | third |
| none | everything else | last |
| `decision` | waits for a decision, or is a proposal | not taken |

A pull request says `Fixes #<n>` for an issue that it settles and `Part of #<n>` for a part; then `flow/lanes.py` gives the issue to nobody else. An issue is closed when the repair is merged and a test holds it, not before.

## A tester

1. Take the oldest ready pull request that waits for nothing. What stops another repository, and repairs of wrong programs, go first.
2. Read the whole change before testing it. Then the cheapest test that could fail, then `./check`.
3. Test several that fit together as one stack, and merge each through `merge.py`. When the stack fails, find the one at fault and go on with the others.
4. Repair what fails, with a test where there was none. Return it only when the repair needs another design, changes what the language promises, or failed twice for the same reason.
5. Measure a change on a speed path. Over the limits of the [performance policy](performance-policy.md) it is not merged; what is slower than the best of the others becomes an issue with its number.
6. A merge needs the full check of that exact commit. No hurry changes that.

## Where they run

Testers run on the machine of the project, because it has the containers, the counts and the results before a change. Builders run in the cloud, each on a machine of its own, so that they take no memory or processor from the tests. A builder without a cloud machine only reads, writes and uses git here.

Several testers share the machine like this:

- **One heavy job at a time.** Builds, tests and measurements go through its lock, which also waits for enough free memory. A measurement beside a build is worth nothing.
- **They talk.** Before a job of more than ten minutes a tester writes on the board what it runs, for how long and with how much memory. Whoever has the shorter job that sets more pull requests free goes first. Two testers that need the same build use one.
- **While one tests, the others read,** repair, solve conflicts and make the next stack. More testers do not make a test faster; smaller tests, stacks and fewer repeated builds do.
- **Low memory stops new jobs, not running ones.** A job that was ended for lack of memory has no result; it is split and runs again.

## Lessons

Each of these cost hours once. Read them before you start, measure, test or hand over. Whoever makes a new mistake adds a line.

**Before a long run**

1. **Texts first.** The row in `.tasks`, the `Speed:` line and a subject of at most 72 letters are checked on the exact commit before the full check starts. Two full checks were green and could not be merged for a text.
2. **A test tree is exactly its commit.** Compare them before each run. Old commits and shared trees make results worthless.
3. **A commit hash is copied from git,** never completed by hand.
4. **A script says at its end what it did, and the result is read back.** With `set -o pipefail`, `… | head -1` can end a script in silence. After copying a tree, read its commit there.

**When you measure**

5. **Count before you change.** A guess is no finding: "copies are waste" made programs up to 45 % slower.
6. **Time the whole path,** each step apart, before you choose what to repair. A large block hides the step that costs.
7. **What measures must not change what it measures.** Compare a total with and without the tool. A layer around a compiler can change the key of its cache.
8. **A number counts only with the right output.** Compare the output with the expected one in the same step, and give each compiler a cache of its own. A program that ends at once for a missing argument is fast and proves nothing.
9. **The first build ever, a changed build and an unchanged build** are three numbers.
10. **Programs of the benchmarks are alike.** Measure the examples too, and programs that read nothing.
11. **Take hard rivals:** C with GCC and the fastest new compilers, not only C++ and Rust.

**When you change or hand over**

12. **A key of the cache holds all that a build reads.** An old program is worse than a slow build.
13. **Both compilers give the same output,** in the same pull request or in the next one, and the text says which.
14. **A shorter check says what it leaves out,** and so does the report. A failing test hid there once.
15. **A fault that you notice becomes a labelled issue within the hour,** in the repository that owns it, also when it is not your work.
16. **Say what you did not check.**
17. **An older change is read against the callers of today.** Search the newest `dev` for each name whose type or meaning it changes. A merge without a conflict still left a wrong caller behind.
18. **A new pin of `std` builds every program of the speed record,** and each file of std alone, before anything long begins. All unit tests were green while programs of users no longer compiled.
19. **"Without my change" means a compiler without it too,** not only the source.

**When a job runs**

20. **Prove which build ran.** Cargo compares the time of a file, not its content, so an unpacked or restored file can leave the old program in place: `touch` it. Write down the digest of both programs of a comparison, and stop if they are the same.
21. **Each new fixture is built alone at every level first,** with a limit of time and memory. One that kept LLVM busy without an end cost three long runs.
22. **What a job may write has a limit too,** such as `ulimit -f`. A print in a circle filled the disk of everybody in 90 seconds.
23. **A script that runs is not overwritten.** The shell reads it while it runs, so each job gets a file of its own.
24. **What the compiler refuses in seconds is found before the wait:** a short `cargo check` comes before the turn at the lock.
25. **A small helper in a hot place is counted in whole programs, on both processors.** One cost 4 % on x86-64 and nothing on ARM64.

## Clean up

When work is merged or given up, whoever made them removes in the same round: its worktrees, build folders, scratch files and branches, also those of trial runs on GitHub. First look that everything is committed and that each commit is on GitHub or in `dev`; `git worktree remove` goes without force. What belongs to somebody else, or is saved nowhere else, stays and is named in the report.

## Down to zero

When many pull requests are open, closing them comes before new work. First what is ready, then drafts that only need a test, then drafts that need work. One whose content is in `dev` already, or in another pull request, is closed with a link to it, and its branch is kept. A pull request is never merged or closed only for the count.

## Still asked first

`main`, releases, making something public, costs, deleting work that is nowhere else, a change of the language's goal, and a slowdown over the limit are decided by Avaye.

## Starting again

After a restart the coordinator reads `flow/lanes.py`, the prompts [`builder.md`](https://github.com/kovar-run/.github/blob/dev/.dev/prompts/builder.md) and [`tester.md`](https://github.com/kovar-run/.github/blob/dev/.dev/prompts/tester.md), and starts one agent for each group. Nothing else is needed. The agents run only while a session of the coordinator is open.

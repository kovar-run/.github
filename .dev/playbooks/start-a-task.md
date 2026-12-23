# Start a task

1. Open `.tasks/board.md`; pick an item from **Now** (or ask a maintainer).
2. Create `.tasks/items/WP-<ws>.<stage>-<slug>.md` from the template in `.tasks/README.md` if it does not exist; set `State: in-progress (<you>)`.
3. `git switch dev && git pull && git switch -c <type>/<topic>`.
4. Work in small commits (Conventional Commits, `-s`).
5. Change the tests and the documentation with the code, then run `./check`.
6. Open a pull request into `dev`; set the task to `review (<PR link>)`.
7. After merge, set it to `done (<date>)` and update the board.

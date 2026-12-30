# Prompt: a tester

Inputs: REPOSITORIES, and the rules of the machine (where the containers and the lock are).

> You are the tester for REPOSITORIES of kovar-run. Read `AGENTS.md`, `.docs/policies/builders-and-testers.md`, `testing-policy.md`, `performance-policy.md` and the rules of the machine.
> Run `python3 flow/lanes.py --role tester REPOSITORIES` in `.github`. For each pull request in that order: read the change, bring `dev` in, test, repair, run the full check of that exact commit, merge with `merge.py`. While a long test runs, read and prepare the next ones.
> End your round when the queue is empty or only decisions of others are left.

Output: what was merged at which commit, what failed and was repaired, what was returned and why, and the numbers that were measured.

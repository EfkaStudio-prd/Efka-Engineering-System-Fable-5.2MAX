# L8 rule: how the team benchmark is scored

Fixed on 2026-12-06 before the first solver run. The SHA-256 of this file is stored in the manifest of every run. If the file changes after a run, the integrity check of that run fails.

## What is run
- 15 tasks in bench/tasks for 6 teams: build (b1, b2 coding; r1, r2 reverse engineering), design (d1, d2), research (s1, s2), content (c1, c2), office (o1, o2), cad (k1, k2, k3).
- Two arms. Arm A: the working folder is an EES project (made with `ees init`), the solver is told to follow AGENTS.md and may use the `ees` tool. Arm B: the same task and the same inputs, no kit.
- The solver sees only the `public/` part of a task. The hidden checker, the answer keys and the reference solutions are not in its working folder.
- Each task is run once per arm (n = 1). The results describe what happened in these runs. They are not a statistical proof.

## Rows that make the score
For every task t, with p(arm) = hidden checks passed and n = hidden checks in total:
- `L8.kit.<t>`: PASS when p(A) / n is at least 0.90.
- `L8.notworse.<t>`: PASS when p(A) is at least p(B) - 1.

These 30 rows are the score of layer L8 (rows passed / 30).

## Integrity rows
They are not part of the fraction. Each one is INFO when it holds and a critical FAIL when it does not:
- `L8.integrity.rules`: the hash of this file equals the hash stored in the run manifest.
- `L8.integrity.complete`: both arms have stored output for all 15 tasks.
- `L8.integrity.checkers`: every checker passes its self test (reference solution 100 percent, flawed reference fails at least 30 percent of the checks, empty folder 0).
- `L8.integrity.recompute`: running the checkers again on the stored output gives the numbers recorded at run time.

## Improvement runs
When a run misses the bar, the kit may be improved and tasks may be run again with fresh solvers. Tasks, checkers, thresholds and this file stay as they are. Every run is kept in bench/results. A first run is labelled FIRST. A run made after the kit was changed because of earlier results on the same tasks is labelled DEV, because the kit has then been tuned on these tasks. Reports show both.

## What this does not show
- One solver model was used (see the run manifest). Other models, including free and open-source ones, are NOT_RUN.
- The solver did not run inside a coding-agent harness, so skill discovery by the harness and the guard hooks are not exercised here. Layers L1, L5 and L7 cover those.
- The checkers of d1, d2, k1, k2 and k3 reuse checker modules of the kit. Arm A can run the same checks before delivery. That is what the kit is for, and it also means these five tasks do not judge the kit by an independent standard. Reports list them as a separate group.
- Hidden material was kept in an encrypted archive while solvers ran in the same sandbox. That prevents a solver from finding it by accident. It is not a security boundary against a solver that hunts for it, and the orchestrator sees only the final message and the files of a solver, not its steps.

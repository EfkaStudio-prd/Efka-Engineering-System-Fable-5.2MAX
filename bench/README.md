# Team benchmark

15 tasks, two arms (A: a project set up with the kit, B: no kit) and hidden checkers. The scoring rule is in
[RULES.md](RULES.md), the corrections made to checkers in [ERRATA.md](ERRATA.md), results and limits in
[../docs/BENCHMARK.md](../docs/BENCHMARK.md).

## Layout

- `tasks/<task>/public/`: what a solver sees (`task.md` and input).
- `tasks/<task>/hidden/`: `check.py` (frozen), `check_orig.py` where a checker was corrected, keys, `ref_good/`, `ref_bad/`.
- `results/<run>/`: `MANIFEST.json`, the stored output of each arm (`A/`, `B/`), `rows/`, `prompts/`.
- `results/LATEST`: the run that layer L8 scores.

## Commands

```bash
python3 bench/bench.py selftest                      # every checker: reference good 100%, reference bad at most 70%, empty 0
python3 bench/bench.py score                         # check the stored output of the LATEST run again and print the L8 rows
python3 bench/bench.py score --run 2026-12-06-first  # the same for an earlier run
```

## A run with another model or harness

1. Put the hidden parts out of the solver's reach (another machine, or an archive the solver cannot open). Copy only the
   public parts: `for t in bench/tasks/*/; do cp -r "$t/public" "<pub>/$(basename "$t")"; done`.
2. `python3 bench/bench.py open --run <name> --label DEV --solver "<harness, model, settings>"`. This stores the hashes of
   the checkers and of the kit files.
3. `python3 bench/bench.py prepare --arena <folder> --arm A --public <pub>` and the same with `--arm B`. Arm A folders
   get the kit through `ees init`.
4. Give each solver its prompt (`results/2026-12-06-dev1/prompts/`). Run arm A first and move its folders away before
   arm B starts.
5. `python3 bench/bench.py collect --arena <folder> --arm A --run <name>`, the same for B.
6. `python3 bench/bench.py score --run <name> --record`, then write `<name>` into `results/LATEST` if this run is to be scored.

Do not change a checker after a run was opened: `score` reports a critical failure when a checker differs from the stored
hash. A run with a real coding-agent harness or with a free or open-source model has not been done (NOT_RUN).

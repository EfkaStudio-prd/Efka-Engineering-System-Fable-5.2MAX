# Rules for benchmark task authors

You write tasks for a benchmark that measures an engineering kit for coding agents. Later, OTHER AI agents ("solvers") attempt each task from the public statement only. A hidden checker then scores what they produced. Two groups of solvers run every task: one group has the kit (skills plus the `ees` command-line tools), the other group has nothing extra. The benchmark must therefore be fair to both groups: every requirement that the checker tests must be stated, in plain words, in the public task statement. The checker must not test secret conventions.

## Folder layout (one folder per task)

    /home/user/work/bench_src/<task-id>/
      public/task.md        the full statement the solver sees
      public/input/...      input files the solver gets (may be empty)
      hidden/check.py       the checker
      hidden/key/...        answer keys and hidden test inputs
      hidden/ref_good/      a reference solution that passes every check
      hidden/ref_bad/       a plausible but flawed solution (typical shortcuts of a rushed agent)
      hidden/NOTES.md       one line per check: what it verifies and why; known weak points

The solver receives a copy of `public/` as its working folder: `task.md`, `input/`. It writes deliverables into that same folder at the paths the statement names. It never sees `hidden/`.

## public/task.md

- English, self-contained, 250 to 600 words. Sections: Goal, Inputs, Deliverables (exact file names and formats), Requirements (numbered, objective), Limits.
- State every acceptance requirement that the checker will test, as a requirement, not as a hint. Do not state HOW to reach it and do not name any tool of the kit.
- Tools the solver may use: Python 3.12 with the standard library plus python-docx, python-pptx, openpyxl, Pillow, numpy, shapely; LibreOffice (`soffice`), gcc, objdump, readelf, strings, nm. No internet for the task itself, no pip install.
- Limits: work only inside the working folder; do not read other folders under /home/user/work.

## hidden/check.py

- Python 3.12. Standard library, plus python-docx, python-pptx and openpyxl where the task is about those formats, plus the kit's checker modules when useful: `sys.path.insert(0, "/home/user/work/ees/lib")` then `from eesx import dxf, gcode, stl, web, diagram, office, prose, cite` (functions `check_dxf(path, opts)`, `check_gcode`, `check_stl`, `check_web`, `check_diagram`, `check_doc`, `check_prose`, `check_cite`, each returns a Report with `.rows`, `.facts`, `.ids("FAIL")`; `dxf.parse_dxf`, `dxf.contours`, `dxf.bbox` are helpers; read the module source before use).
- Command line: `python3 check.py --work <solver_folder> --out <rows.json>`.
- Output file, exactly: `{"task": "<task-id>", "rows": [{"id": "<task-id>.<check>", "name": "<what is verified>", "status": "PASS" or "FAIL", "detail": "<measured value or reason>"}], "passed": <int>, "total": <int>}`. Also print one summary line to stdout.
- 14 to 24 checks per task. Each check is objective, independent and deterministic: a number, a structure, a behaviour, a fact from the answer key. No style opinions, no checks that depend on wording unless the statement fixes the wording.
- Check outcomes, not methods. Never require that a certain tool was used.
- Mix easy and hard checks: about one third basic deliverable checks (file exists, parses, required parts present), two thirds correctness checks that a careless solution fails (exact geometry, hidden test inputs, edge cases, totals, facts, traps).
- The checker never crashes: missing or broken solver output turns the affected checks into FAIL rows with a reason. Wrap each check. Total run time under 60 seconds. When the checker runs solver code, use `subprocess.run(..., timeout=20)` with the solver folder as cwd and never pass shell=True with solver text.
- No randomness without a fixed seed. No network. No writes outside a temp folder and `--out`.

## Validation you must do and report

For each task run the checker three times and report `passed/total`:
1. on `hidden/ref_good` (must be 100%),
2. on `hidden/ref_bad` (must fail at least 30% of the checks),
3. on an empty folder (must be 0 passed, no crash).

`ref_good` and `ref_bad` are complete solver folders (as if a solver had worked in a copy of `public/`).

## Text hygiene for every file you write

ASCII where possible. Never the characters U+2014 or U+2013. LF line endings, one final newline, no tabs in Python. No secret-shaped strings. Lines at most 150 characters in Python files.

## If a kit checker module misbehaves

Do not edit anything under /home/user/work/ees. Describe the defect in your final message (input, expected, actual) and work around it in your checker.

## Final message

For each task: the folder path, the three validation results, the list of check ids, and known weak points of the checker. Then a short list of any kit-module defects you found.

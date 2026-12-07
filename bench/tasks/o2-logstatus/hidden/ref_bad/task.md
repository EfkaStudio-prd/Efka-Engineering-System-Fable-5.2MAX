# Goal
Turn the supplied deterministic build and test log into a short, reliable status report for a new project session. Ignore noise and warnings, count a test by its final outcome, and treat a retry that passes as flaky rather than failed.

# Inputs
Read `input/build.log`, which contains build messages, test results, timestamps, durations, warnings, retries, and three repeated root-cause labels. The log is complete and deterministic. Do not use outside information.

# Deliverables
Write `STATUS.md` and `status.json` in the working folder. `status.json` must be valid JSON with exactly these fields: `total`, `passed`, `failed`, `skipped`, `failing_test_ids`, `flaky_test_ids`, `first_failure_time`, `slowest_test`, and `root_causes`. The first four values are integers. The two test-id fields are lists. `first_failure_time` is the exact timestamp of the earliest failed attempt. `slowest_test` is an object with exactly `id` and `duration_seconds`. `root_causes` is an object mapping each root-cause label to its list of failing test ids.

# Requirements
1. Count each of the 100 test ids once using its final result: passed, failed, or skipped. A retry that eventually passes counts as passed and must also appear in `flaky_test_ids`.
2. Report all failing test ids, all flaky test ids, the exact first failure timestamp, and the slowest test and duration from the log.
3. Group every failing test id under the exact root-cause label shown in the log. Include all three root-cause groups and no other groups.
4. `STATUS.md` first line must start exactly with `Overall: FAILED`. After that line, provide a short Markdown table of failing tests grouped by root-cause label, with each failing id in the appropriate group.
5. Keep `STATUS.md` at or below 180 whitespace-separated words. It must state the four counts and must not list a flaky id as a failing id.
6. Both deliverables must end with one newline. Keep JSON field names and value types exactly as specified.

# Limits
Work only inside the supplied working folder. Use Python 3.12 and the standard library only; do not install packages, use the internet, or read other folders under `/home/user/work`.

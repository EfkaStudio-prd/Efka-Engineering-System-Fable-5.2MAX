log_exists: verifies input/build.log exists and is readable.
log_size: verifies the deterministic input log has 6000 lines.
status_exists: verifies STATUS.md exists and is readable.
json_parse: verifies status.json parses as JSON.
json_fields: verifies status.json has exactly the nine required fields.
count_total: verifies total equals the key.
count_passed: verifies passed equals the key and counts eventual retry passes.
count_failed: verifies failed equals the key.
count_skipped: verifies skipped equals the key.
failing_test_ids: verifies the exact failing test id list.
flaky_test_ids: verifies the exact flaky test id list.
first_failure_time: verifies the exact earliest failed-attempt timestamp.
slowest_test: verifies the exact slowest test id and duration.
root_causes: verifies all three exact root-cause groups and ids.
status_first_line: verifies STATUS begins with Overall: FAILED.
status_table_header: verifies the required Markdown table header.
status_groups: verifies each root cause has its failing ids in the table.
status_failing_ids: verifies every failing id appears in STATUS.
status_counts: verifies STATUS states total, passed, failed, and skipped counts.
status_flaky_separation: verifies flaky ids are not table-listed as failures.
status_word_limit: verifies STATUS is at most 180 words.
final_newlines: verifies both deliverables end with one newline.
Validation: ref_good 22/22; ref_bad 15/22; empty 0/22.
Known weak point: flaky separation is checked in the failing table, so explanatory prose may mention flaky ids but cannot make them table failures.

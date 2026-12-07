Overall: FAILED

| Root cause | Failing tests |
|---|---|
| RC-AUTH-TOKEN | test_auth_101, test_auth_102 |
| RC-DB-MIGRATION | test_db_201, test_db_202 |
| RC-UI-SELECTOR | test_ui_301, test_ui_302 |

Counts: 100 total; 91 passed; 6 failed; 3 skipped.
Flaky (passed on retry): test_core_086, test_core_087, test_core_088, test_core_089, test_core_090, test_core_091.
Earliest failed attempt: 2025-03-01T10:17:20Z. Slowest: test_auth_101 (12.84s).

Current handoff: continue in batch mode with event-time records for part AX-7.

## Goal and done state
Complete the batch AX-7 dry-run, attach its report to T-184, and verify ingestion with the recorded pytest command.

## Current state
The final log decisions supersede the earlier stream-mode, `processed_at`, BX-4, and retry-budget-1 values. Use batch mode, `event_time`, part code `AX-7`, and retry budget `3`. The project maps `external_id` to `partner_id` and is locked to schema `partner-v3`.

## Next steps
1. Run the dry-run for batch AX-7.
2. Attach the resulting report to T-184.
3. Run: `python3 -m pytest -q tests/test_ingest.py -k AX7`.

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Who owns backfill approval for batch 2025-02?
- Can we retire `legacy_adapter` after migration?

## Do not touch
`src/legacy_adapter.py`, `src/ledger.py`, `configs/field_map.toml`, and `vendor_schema.lock` are protected.

## Confirmed warning
`shadow_id` is not unique; never use it as a deduplication key.

## Evidence
The supplied `input/worklog.txt` is authoritative; later entries supersede earlier entries. The verification command and next action are recorded there.

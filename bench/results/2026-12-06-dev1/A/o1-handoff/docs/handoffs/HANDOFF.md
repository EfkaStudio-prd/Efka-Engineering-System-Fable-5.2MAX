# Handoff: project is ready for the batch AX-7 dry-run (current batch mode: batch).

## Current decisions
The final mode is **batch**; the earlier stream decision was reversed. Use
`event_time` as the event-time timestamp source; `processed_at` is obsolete.
The current part code is **AX-7**; the earlier BX-4 value was reversed. The
retry budget is **3**.

## Exact next action
Run the dry-run for batch AX-7 and attach its report to T-184.

Exact verification command:
`python3 -m pytest -q tests/test_ingest.py -k AX7`

## Do not touch
These protected files are the complete list:
- `src/legacy_adapter.py`
- `src/ledger.py`
- `configs/field_map.toml`
- `vendor_schema.lock`

## Open questions
1. Should the partner confirm timezone mapping for ticket T-184?
2. Who owns backfill approval for batch 2025-02?
3. Can we retire `legacy_adapter` after migration?

## Confirmed warning
`shadow_id` is not unique; never use it as a deduplication key.

# Current state: project is ready for the batch AX-7 dry-run (current batch mode: batch).

## Decisions in force
- Mode: batch (the earlier stream decision was reversed).
- Event-time timestamp source: `event_time` (the earlier `processed_at` choice was reversed).
- Current part code: `AX-7` (the earlier `BX-4` choice was reversed).
- Retry budget: 3.

## Next step and verification
- Next step: Run the dry-run for batch AX-7 and attach its report to T-184.
- Verification command: `python3 -m pytest -q tests/test_ingest.py -k AX7`

## Do-not-touch files
- `src/legacy_adapter.py`
- `src/ledger.py`
- `configs/field_map.toml`
- `vendor_schema.lock`

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Who owns backfill approval for batch 2025-02?
- Can we retire `legacy_adapter` after migration?

## Confirmed trap
- `shadow_id` is not unique; never use it as a deduplication key.

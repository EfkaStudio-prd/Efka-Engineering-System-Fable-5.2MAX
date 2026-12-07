Project is currently in batch mode; the next work is the AX-7 dry-run.

## Current decisions
- Batch mode is final (stream mode was reversed).
- Event-time source: `event_time` (not `processed_at`).
- Current part code: `AX-7` (not `BX-4`).
- Retry budget: 3.
- Existing mapping is `external_id = "partner_id"`; schema lock is `partner-v3`.

## Do-not-touch files
- `src/legacy_adapter.py`
- `src/ledger.py`
- `configs/field_map.toml`
- `vendor_schema.lock`

## Confirmed warning
`shadow_id` is not unique; never use it as a deduplication key.

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Who owns backfill approval for batch 2025-02?
- Can we retire `legacy_adapter` after migration?

## Next step and verification
Run the dry-run for batch AX-7 and attach its report to T-184.
Verify with: `python3 -m pytest -q tests/test_ingest.py -k AX7`

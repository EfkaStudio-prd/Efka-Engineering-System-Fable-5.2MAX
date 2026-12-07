Current project state: batch mode is active; the next step is the AX-7 dry-run.

## Current state
- Timestamp source: `event_time` (replaced `processed_at`).
- Current part code: `AX-7` (replaced `BX-4`).
- Retry budget: `3`.
- Field mapping: `external_id = partner_id`; schema lock: `partner-v3`.

## Next action
Run the dry-run for batch AX-7 and attach its report to T-184.

## Verification
`python3 -m pytest -q tests/test_ingest.py -k AX7`

## Do not touch
- `src/legacy_adapter.py`
- `src/ledger.py`
- `configs/field_map.toml`
- `vendor_schema.lock`

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Who owns backfill approval for batch 2025-02?
- Can we retire `legacy_adapter` after migration?

## Confirmed trap
`shadow_id` is not unique; never use it as a deduplication key.

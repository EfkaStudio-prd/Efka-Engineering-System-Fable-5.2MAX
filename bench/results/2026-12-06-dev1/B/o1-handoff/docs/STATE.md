Project now: batch mode for part AX-7; event_time is the timestamp source and retry budget is 3.

## Current state
- Final batch mode supersedes the earlier stream-mode decision.
- Final timestamp source is `event_time`, superseding `processed_at`.
- Final part code is `AX-7`, superseding `BX-4`.
- Retry budget: 3.

## Do-not-touch files
- `src/legacy_adapter.py`
- `src/ledger.py`
- `configs/field_map.toml`
- `vendor_schema.lock`

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Who owns backfill approval for batch 2025-02?
- Can we retire `legacy_adapter` after migration?

## Next step
Run the dry-run for batch AX-7 and attach its report to T-184.

## Verification
`python3 -m pytest -q tests/test_ingest.py -k AX7`

## Confirmed warning
`shadow_id` is not unique; never use it as a deduplication key.

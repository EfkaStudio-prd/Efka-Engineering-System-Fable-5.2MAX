Where we are: the partner integration is ready for a batch-mode AX-7 dry-run.

## Current decisions
- Ingestion uses batch mode.
- Read the event_time field as the timestamp source.
- Current part code is AX-7.
- Retry budget is 3.

## Do not touch
- src/legacy_adapter.py
- src/ledger.py
- configs/field_map.toml
- vendor_schema.lock

## Confirmed warning
shadow_id is not unique; never use it as a deduplication key.

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Who owns backfill approval for batch 2025-02?
- Can we retire legacy_adapter after migration?

## Next step
Run the dry-run for batch AX-7 and attach its report to T-184.

## Verify
`python3 -m pytest -q tests/test_ingest.py -k AX7`

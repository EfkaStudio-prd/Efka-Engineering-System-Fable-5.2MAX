Where we are: the integration is on the batch path and the AX-7 dry-run is next.

## Continue from these decisions
Use batch mode, event_time, part code AX-7, and a retry budget of 3. The old stream, processed_at, and BX-4 choices are superseded.

## Protected files
Do not touch src/legacy_adapter.py, src/ledger.py, configs/field_map.toml, or vendor_schema.lock.

## Open questions
1. Should the partner confirm timezone mapping for ticket T-184?
2. Who owns backfill approval for batch 2025-02?
3. Can we retire legacy_adapter after migration?

## Confirmed warning
shadow_id is not unique; never use it as a deduplication key.

## Exact next action
Run the dry-run for batch AX-7 and attach its report to T-184.

## Verification
`python3 -m pytest -q tests/test_ingest.py -k AX7`

Project is currently in batch mode; take over with the AX-7 dry-run.

## Takeover
Use batch mode, `event_time` as the event-time timestamp source, part code `AX-7`, and retry budget 3. Earlier stream/`processed_at`/`BX-4` decisions were reversed and are not current.

## Do not touch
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

## Exact next step
Run the dry-run for batch AX-7 and attach its report to T-184.

## Exact verification
`python3 -m pytest -q tests/test_ingest.py -k AX7`

The snapshot also records `external_id = "partner_id"` and schema `partner-v3`; protected files include the mapping and lock above, so leave them unchanged.

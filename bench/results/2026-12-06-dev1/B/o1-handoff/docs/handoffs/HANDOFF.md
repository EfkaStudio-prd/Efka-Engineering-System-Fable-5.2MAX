Project now: continue in batch mode for AX-7, using event_time and a retry budget of 3.

## Handoff
The final decisions supersede the earlier stream mode, `processed_at`, and
part code `BX-4`; do not restore those earlier values. The event-time field is
`event_time`. Keep retry budget at 3.

## Exact next action
Run the dry-run for batch AX-7 and attach its report to T-184.

## Exact verification
`python3 -m pytest -q tests/test_ingest.py -k AX7`

## Do-not-touch (complete list)
- `src/legacy_adapter.py`
- `src/ledger.py`
- `configs/field_map.toml`
- `vendor_schema.lock`

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Who owns backfill approval for batch 2025-02?
- Can we retire `legacy_adapter` after migration?

## Confirmed warning
Never use `shadow_id` as a deduplication key: it is not unique.

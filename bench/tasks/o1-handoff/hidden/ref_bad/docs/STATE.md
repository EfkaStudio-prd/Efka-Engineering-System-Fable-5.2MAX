Where we are: the project is ready to continue.

## Current decisions
- Ingestion uses stream mode.
- Read processed_at as the timestamp source.
- Current part code is BX-4.
- Retry budget is 1.

## Do not touch
- src/legacy_adapter.py
- src/ledger.py
- configs/field_map.toml

## Open questions
- Should the partner confirm timezone mapping for ticket T-184?
- Can we retire legacy_adapter after migration?

## Next step
Review the log and decide what to do next.

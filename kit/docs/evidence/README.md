# Evidence
One folder per slug. Files: verify-<YYYYMMDD-HHMM>.md, review-<YYYYMMDD>.md, screenshots, logs.

Rules
- Evidence is produced by running something, never by reading code.
- Each file states: date, commit hash, environment, command, result (PASS, FAIL, NOT_RUN), key output.
- A fixture test is not proof that the real host works. Name the environment the result comes from.
- Redact secrets and personal data before saving.

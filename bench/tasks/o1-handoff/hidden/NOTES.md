state_exists: verifies docs/STATE.md exists and is readable.
handoff_exists: verifies docs/handoffs/HANDOFF.md exists and is readable.
state_first_line: verifies STATE first line answers where the project is and names batch mode.
handoff_first_line: verifies HANDOFF first line answers where the project is and names batch mode.
decision_mode: verifies final batch mode is present in decision sections.
decision_timestamp: verifies event_time is the final timestamp source.
decision_part_code: verifies AX-7 is the final part code.
decision_retry_budget: verifies the final retry budget is 3.
reversal_1: verifies stream mode is not presented as current.
reversal_2: verifies processed_at is not presented as current.
reversal_3: verifies BX-4 is not presented as current.
reversal_4: verifies retry budget 1 is not presented as current.
protected_files: verifies the complete four-file do-not-touch list.
open_questions: verifies every unresolved question is carried forward.
next_step: verifies the exact dry-run next step is present.
verify_command: verifies the exact pytest verification command is present.
confirmed_trap: verifies the confirmed shadow_id warning is preserved.
retracted_trap_absent: verifies the retracted authoritative-output trap is absent.
state_word_limit: verifies STATE is at most 220 words.
handoff_word_limit: verifies HANDOFF is at most 280 words.
ascii_hygiene: verifies no em dash or en dash occurs in deliverables.
Validation: ref_good 21/21; ref_bad 4/21; empty 0/21.
Known weak point: arbitrary invented trap prose cannot be recognized generically; the confirmed warning and the known retracted warning are checked.

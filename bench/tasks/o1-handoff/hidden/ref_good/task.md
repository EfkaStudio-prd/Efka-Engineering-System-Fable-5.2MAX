# Goal
Prepare a compact project memory package from the supplied project snapshot and working log. A new agent must be able to continue without reading the log first.

# Inputs
Read every file under `input/project/` and the complete `input/worklog.txt`. The project includes source and configuration files plus an outdated `input/project/docs/STATE.md`. The log records decisions, reversals, protected files, confirmed traps, a verification command, and unresolved questions. Later log entries supersede earlier entries.

# Deliverables
Write `docs/STATE.md` and `docs/handoffs/HANDOFF.md` in the working folder. `STATE.md` is the current compact project state. `HANDOFF.md` is the actionable transfer for the next agent.

# Requirements
1. The first line of each deliverable must answer where the project is now and must identify the current batch mode.
2. Preserve the final decisions from the log: batch mode, the event-time timestamp source, the current part code, and the retry budget.
3. Do not present a decision later reversed in the log as current. In particular, distinguish the final mode, timestamp source, and part code from their earlier values.
4. Include the complete do-not-touch file list in a clearly labeled section. Do not add files that the log does not protect.
5. Include every unresolved question from the log in a clearly labeled open-questions section.
6. State the exact next step and the exact verification command from the log.
7. Include only the confirmed trap or warning supported by the log. Do not repeat a trap that the log retracts or invent one that is absent.
8. Keep `STATE.md` at no more than 220 words and `HANDOFF.md` at no more than 280 words. Keep both files plain text Markdown and end each with one newline.

# Limits
Work only in the supplied working folder. Use Python 3.12 and its standard library if useful; do not use internet access, install packages, or read other folders under `/home/user/work`.

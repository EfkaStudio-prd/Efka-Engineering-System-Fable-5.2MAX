---
name: ees-memory
description: Gate G8 and the memory protocol. Read and write the project's human-readable memory (state, glossary, decisions, handoffs). Use at session start, when a term or decision settles, when status changes, and when a session ends or moves to another agent.
---
# Memory protocol

Read at session start: docs/STATE.md, docs/GLOSSARY.md, the latest file in docs/handoffs/, and the decisions that touch the area you will change.

Write the moment something settles, not in a batch at the end:
- A term is resolved or corrected: GLOSSARY.md (term, definition, synonyms to avoid).
- A hard-to-reverse trade-off is decided: propose an ADR (context, decision, consequences, status). Show the text; write it only after the user says yes.
- Status, version or an open question changes: the STATE.md row and the "Now" section. The "Now" section is injected into every new session, so keep it short and current.
- The session ends or switches agent (G8): docs/handoffs/<YYYY-MM-DD>-<slug>.md with goal, done (with evidence paths), not done, next three actions, gotchas.

Rules
- Memory files hold facts and decisions, not chat logs. Every claim carries a date and a source path.
- Harness auto memory and memory tools are suggestions until copied here.
- If AGENTS.md names an external memory of record and it disagrees with the repo, the external one wins. Flag the conflict to the user.
- Never store secrets, credentials, customer data or raw production logs.

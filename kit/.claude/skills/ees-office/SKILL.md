---
name: ees-office
description: Office team. Keep work continuous and cheap with project memory that survives a new session, short answer-first updates, handoffs another agent can continue cold, and digests of files too large to read. Use at the start and end of a session, when context is filling up, or when the user asks for a status, summary or handoff.
argument-hint: "[status, handoff or file]"
---
# Office team

A new session knows nothing. Whatever is not in a file is lost, and whatever sits in a long file will not be read. So keep few files, keep them short and current, and write the moment something settles.

## The files (authoritative, human readable)
- docs/STATE.md: what is true now. The status table, Now (active task and the next three actions), Do not touch (files or behaviour that must stay as they are, and why), Traps (things that already wasted time).
- docs/decisions/NNNN-title.md: one page per choice that is hard to reverse.
- docs/handoffs/<date>-<topic>.md: a snapshot for whoever continues.
- docs/GLOSSARY.md: the project's own words, one meaning each.
The `ees-memory` skill holds the writing rules for these files. Automatic memory features are a convenience. When they disagree with these files, the files win. Say so.

## Start of session
Read docs/STATE.md, then the newest handoff. Say in two lines what you understand the state to be and what you will do next. If the files disagree with the code or with each other, stop and report the conflict before working.

## While working
Update STATE.md when a step finishes, a decision is made or a trap is found. Not at the end, because sessions end without warning. When a decision is reversed, state the current value and that it replaced the old one, with the date: a reader must never have to guess which of two values is live.

## Handoff (pause, context nearly full, or another agent continues)
Write the handoff file so that a reader with no context can continue:
1. Goal in one sentence, and the definition of done.
2. State: what is finished (with evidence path or commit), what is half done (exact file and line), what is not started.
3. The next three steps, as commands or edits, in order.
4. Decisions made and the reason for each; options that were rejected and why.
5. Do not touch, and traps.
6. How to verify: the exact command and the expected result.
Test it with one question: could someone answer "what do I do first, and what must I not change" from this file alone?

## Answer first (every reply to the user)
The first sentence is the verdict or the answer. Then the evidence path or the number. Then the single next action, or the one decision you need. Cut greetings, restating the request, and summaries of what you just said. A status update fits in about 100 words. If it does not, the detail goes in a file and the reply links to it. One ask per message. In a status drawn from a log, name each root cause once with the line number where it first appears, and leave out errors that a retry already fixed.

## Large files
Do not read a large log, export or data file whole. Run `ees pack <file>` to get an outline with line numbers, repeated lines collapsed and counted, then open only the ranges you need. The signal list at the end of a log outline is where the real failures are; the frequent patterns above it are mostly noise. Use `ees pack <file> --grep <pattern>` for a targeted view. Quote line numbers in your answer so the user can check.

## End of session
STATE.md is current, a handoff exists if work is unfinished, and the last reply says what is done, what is not, and where the evidence is.

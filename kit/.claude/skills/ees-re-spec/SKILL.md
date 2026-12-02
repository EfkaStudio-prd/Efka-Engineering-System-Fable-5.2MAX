---
name: ees-re-spec
description: Gates R4 and R5. Optional approved runtime observation, then a behaviour and format specification that can be implemented without the original. Use after the evidence and hypothesis ledgers exist.
argument-hint: "[case id]"
---
# R4 Runtime trace (optional), R5 Specification

R4 needs the user's approval each time. Run the target only in an isolated VM snapshot with no credentials and restricted network, or capture the user's own traffic with secrets redacted. Keep runtime evidence separate from static evidence.

R5: write cases/<id>/SPEC.md so that someone can implement it without seeing the original.
- Behaviour: inputs to outputs, rules, state machine, error cases. Each statement links to evidence IDs.
- Formats: field tables (offset, size, type, endianness, meaning, confidence). Express binary layouts as Kaitai Struct (.ksy) where possible. Describe text dialects as a grammar with examples.
- Golden vectors: sample inputs with the outputs captured from the original. Hash each file.
- Unknowns and assumptions, clearly labelled.

Exit evidence: SPEC.md and fixtures/ with hashes. No claim without an evidence ID or an explicit ASSUMPTION label.

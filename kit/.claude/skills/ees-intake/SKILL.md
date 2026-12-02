---
name: ees-intake
description: Gate G0. Turn a raw idea or request into a one-page brief (problem, user, outcome, constraints, non-goals, open questions). Use when the user describes something new to build or change, before any spec or code.
argument-hint: "[slug] [idea in one line]"
---
# G0 Intake

Goal: a brief that a stranger could read and know what done means.

1. Read docs/STATE.md and docs/GLOSSARY.md. Use the existing terms.
2. Interview the user in short numbered rounds, at most five questions per round, in their language. Look facts up yourself; ask the user only for decisions.
3. Cover: who uses it and when; the one outcome that matters; inputs and outputs with one real example; what it must never do; platform (web, desktop, CLI); data that must persist; size or time limits; what already exists (reuse before build).
4. Write docs/specs/<slug>/brief.md from docs/specs/_template/brief.md. Mark every unknown as OPEN. Never guess silently.
5. Add a row for the slug in docs/STATE.md (gate G0, status, date).
6. Exit evidence: brief.md exists, has no unlabeled assumption, and the user replied "OK brief".

Stop here. Do not design or code in this skill.

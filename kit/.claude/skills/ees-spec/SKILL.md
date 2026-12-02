---
name: ees-spec
description: Gate G1. Write the product spec with testable acceptance criteria from an approved brief. Use after G0 and before planning or coding.
argument-hint: "[slug]"
---
# G1 Spec

1. Input: docs/specs/<slug>/brief.md marked "OK brief". If it is missing, use ees-intake first.
2. Write spec.md from docs/specs/_template/spec.md: scope in and out; user flows as numbered steps; acceptance criteria as Given, When, Then with IDs (AC-01, AC-02, ...); data model sketch; error cases; non-functional needs (speed, offline use, file sizes).
3. Every AC must be checkable by a command, a test, or an observable screen state. Rewrite any AC that is not.
4. For machine output (G-code, CAM, firmware files) add ACs for bounds, units, coordinate origin and a golden file from a real job.
5. List the risks, and for each the cheapest experiment that would kill it.
6. Exit evidence: spec.md with the approval recorded at the top (date and "APPROVED by <user>"). No approval, no G2.

Do not start design or code in this skill.

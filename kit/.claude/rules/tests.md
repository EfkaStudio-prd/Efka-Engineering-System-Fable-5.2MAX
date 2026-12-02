---
paths:
  - "**/*.test.*"
  - "**/*.spec.*"
  - "tests/**"
  - "e2e/**"
---
# Test rules
- A test exists to fail when the behaviour is wrong. After writing a test, break the code once to see it fail.
- Never change an assertion, add a skip, or loosen a tolerance to get green. If a test is wrong, say so and explain why before changing it.
- Name tests after the acceptance criterion they prove (AC-01 ...).
- Prefer real inputs (fixtures from the spec) over invented ones. For CNC and G-code logic include boundary, unit and coordinate cases.
- End-to-end tests check what a user sees or receives, not implementation details.

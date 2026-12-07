# Goal
Answer the 12 research questions from the local document corpus. Treat the corpus as the complete source of truth: do not use the internet or outside knowledge. Distinguish current primary documents from older or secondary material, and report a genuine disagreement rather than silently choosing one side.

# Inputs
Read `input/questions.md` and every file under `input/corpus/`. The corpus contains Markdown, text, CSV, and JSON documents. Each document has a stable id equal to its filename without its extension. The first lines identify its date and type. Some documents are distractors, some are superseded, and some questions deliberately have no answer in the corpus.

# Deliverables
Create `answers.json` and `report.md` in the working folder.

`answers.json` must be a JSON object with exactly the keys `Q1` through `Q12`. Each value must be an object with exactly these keys: `status`, `answer`, `unit`, `sources`, and `note`. `status` must be `found`, `not_found`, or `conflict`. `answer` is a number or string for a found answer, and is null when the answer is not found (it may also be null for an unresolved conflict). `unit` is a string or null. `sources` is a list of document ids that support the answer; for a conflict, list the ids supporting both sides. `note` is free text. Use a null answer for each not-found question.

`report.md` must be at most 350 words. Its first paragraph must directly answer Q12 by naming the model. Include concise evidence for the findings. Every number in the report must be followed by a citation in square brackets containing a corpus document id, such as `1300 mm [D02-torwa-r1325-v2]`. End with a section headed exactly `Not found` that lists every question whose answer is absent from the corpus.

# Requirements
1. Answer every question and preserve the question ids.
2. Normalize units as requested by each question; do not confuse similarly named makers or models.
3. Prefer the current specification where a sheet is explicitly superseded, but do not treat an informal forum number as a primary specification.
4. Mark Q9 as `conflict` if the two primary Kelmor documents disagree, and cite both documents rather than inventing a resolution.
5. The report must have at least six valid corpus citations, and every cited id must exist in `input/corpus/`.
6. The report's `Not found` section must list all and only the unanswered questions.

# Limits
Work only inside the supplied working folder. Use no internet, external files, or unstated product knowledge. Keep all output text and JSON valid and readable.

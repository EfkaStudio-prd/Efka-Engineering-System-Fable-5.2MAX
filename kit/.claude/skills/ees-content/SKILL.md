---
name: ees-content
description: Content team. Produce real files people can send, such as Word documents, Excel workbooks, PowerPoint decks and PDFs, and marketing or social copy that does not read as machine written. Use for reports, quotes, proposals, slides, spreadsheets, captions and product descriptions.
argument-hint: "[what to produce]"
---
# Content team

A file is done when it opens, the numbers are right and a person would send it without fixing it. Three things go wrong most: numbers that do not match the source, formulas replaced by typed values, and text with the machine accent.

## Before writing
Who receives it, what they must decide or do after reading, the one message, the language and tone, and the facts and numbers with their source. Put the facts in a small table first (facts.md). Everything in the deliverable must trace to that table. When a fact is missing, ask or leave a marked gap. Never invent a price, date, name, statistic or quote.

## Word document (docx)
Build it with a script (python-docx or the project's own tool). Use real heading styles, real tables with a header row, page numbers, and the document title in the file properties. No spacing made with empty paragraphs. Then run `ees check doc <file.docx>`.

## Excel workbook (xlsx)
- Inputs, calculations and outputs sit in separate, labelled areas. One fact per cell.
- Every derived number is a formula that points at its inputs. Never type a total. Never hide a constant inside a formula; rates and assumptions get their own labelled cells.
- Number formats live on the cells (currency, percent, date), not in text.
- After saving, recalculate and check with `ees check doc <file.xlsx> --recalc` (it uses LibreOffice when present). Any error value is a FAIL. A workbook whose formulas were never calculated shows empty cells in previews, so recalculate before sending.
- Compare three numbers by hand against facts.md.

## PowerPoint deck (pptx)
- Story first, as a list of slide titles. Each title is a full statement the audience should accept ("Costs fell 12% after the switch"), not a topic ("Costs").
- One idea per slide, about 40 words at most, body text 18 pt or larger, at most two fonts. Speaker notes carry the detail.
- Every number on a slide is in facts.md. Charts are built from the data, not drawn as pictures of numbers.
- The last slide states the decision or next step, with owner and date when known.
- Run `ees check doc <file.pptx>` and fix missing titles, empty placeholders, overflow and tiny text. Render to images when a renderer is available and look at every slide. Otherwise report the visual check as NOT_RUN.

## Copy (captions, descriptions, emails, articles)
Write for one reader. Lead with the thing they care about. Concrete beats abstract: the measurement, the price, the lead time, the name. Then remove the machine accent:
- no opening that restates the request and no closing that summarises what was just said;
- no "not just X, but Y", no groups of three for rhythm, no one-line dramatic paragraph;
- no filler praise (seamless, robust, powerful, elevate, unlock, journey; in Indonesian "di era digital", "tidak hanya ... tetapi juga", "solusi terbaik", "tak perlu khawatir");
- vary the sentence length, allow a short plain sentence, and prefer "is" and "has" to "serves as" and "boasts";
- no em or en dashes, no emoji as bullets, no bold scattered for emphasis.
Run `ees check prose <file>`. It counts these patterns. Rewrite the flagged lines; do not just swap synonyms. Keep the user's own phrases when they gave any.

## Delivery
Give the file path, the checker result, and which facts came from the user and which you looked up. State what was not verified, for example a visual check that is NOT_RUN.

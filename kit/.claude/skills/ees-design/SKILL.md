---
name: ees-design
description: Design team. Build or review a web page, app screen, dashboard or diagram so it looks deliberate, reads well and passes accessibility checks. Use for any UI, landing page, HTML and CSS, design system, design review or diagram task.
argument-hint: "[what to design or review]"
---
# Design team

Two things go wrong. Pages that look generated (the same purple gradient, three identical cards, emoji as icons). And pages that look fine but cannot be used (low contrast, no focus ring, broken on a phone). The first needs decisions made before code. The second needs a checker.

## Route
- New page or screen: Build flow.
- Existing page: Review flow.
- Diagram: Diagram flow.

## Build flow
1. Brief in five lines before any code: who uses it, the one action they must be able to do, the content you actually have (real text and real numbers, no lorem ipsum), the tone in three words, the device most users have.
2. Decide the system first and write it as CSS custom properties: one neutral scale, one accent colour (two at most), a type scale with a ratio of at least 1.2 between steps, a spacing scale on a 4 or 8 px base, one radius, one shadow. At most two font families; system fonts are fine. Colours go through the tokens, not as literals scattered in rules.
3. Lay out from the content, not from a template. Decide what the reader must see first, second and third and give those different visual weight. If three blocks look identical, ask whether they are really equal.
4. Write one self-contained file unless the project already has a framework: no CDN scripts, fonts or icon kits, so it works offline. Icons are inline SVG, never emoji.
5. Every interactive element has a visible :focus-visible style, a label, a hit area of at least 44 px, and hover and disabled states. Forms: a label tied to each input, the correct input type, error text next to the field.
6. Responsive by default: viewport meta without a zoom lock, fluid widths, at least one breakpoint, no horizontal scroll at 360 px.
7. Use motion only when it explains something, and wrap it in prefers-reduced-motion.
8. Run `ees check web <file>`. Fix every FAIL and read every WARN. Then look at the page at 360 and 1280 px wide with a browser or screenshot tool when the harness has one. If you cannot render it, report the visual check as NOT_RUN.

## Review flow
Run `ees check web` first, then read the page as the user in the brief. Report findings as a table: severity (BLOCKER, MAJOR, MINOR), where, what is wrong, evidence (checker line or measured value), fix. Order of questions: can they do the main action, can they read it (contrast 4.5 to 1 for body text, 3 to 1 for large text and controls), does it hold on a phone, does it look deliberate. Praise is not a finding.

## Diagram flow
1. List nodes and edges as a table first: id, label, group; from, to, label. The picture is drawn from the table, so nothing is forgotten.
2. Output a standalone SVG with a viewBox, role="img", a title and a desc. Put positions on a grid (multiples of 8). Size boxes to their text: width at least 0.6 x font size x characters plus 24 px of padding. Font size 12 px or more.
3. Edges are straight or right-angled, enter a box at the middle of a side, never pass through another box, and carry their label beside the line, not on a box. One direction of flow, left to right or top to bottom.
4. Each node is a group `<g data-node="<id>">` that holds its shape and its text. Each edge carries `data-edge="<from>-><to>"` and an arrowhead (`marker-end`). This lets the drawing be checked against the table.
5. Run `ees check diagram <file.svg> --nodes A,B,C --edges "A->B,B->C"` with the ids from your table, and fix missing items, overlaps, edges through boxes and text that does not fit.

## Signs of a generated page (fix before delivery)
Purple or blue-to-pink gradients as the main idea. Gradient text. Three equal cards with icon, title and one line. Emoji as icons. Every section centred. Headings that could sit on any site. Fake numbers, fake logos, fake testimonials. More than two font families. Glass blur and glow everywhere. When real content is missing, leave a clearly marked gap and tell the user. Never invent it.

Exit evidence: the file, the saved checker output, and what was and was not visually verified.

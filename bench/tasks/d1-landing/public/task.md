# Goal
Create a polished, accessible landing page for the fictional Indonesian CNC signage workshop Bengkel Rupa CNC.

# Inputs
Read `input/brief.md`, which contains the approved Indonesian copy, service names, prices, contact details, testimonials, and contact-form specification. Treat its facts and wording as the source of truth.

# Deliverables
Write exactly one deliverable, `index.html`. It must be a complete, self-contained HTML page that can be opened directly from the task folder.

# Requirements
1. Set `lang="id"`, use a non-empty page title, and include a usable viewport meta tag.
2. Use exactly one `h1` and do not skip heading levels.
3. Include semantic `header`, `nav`, `main`, and `footer` landmarks.
4. Make the page a convincing, good-looking landing page rather than a plain text dump.
5. Include the brief tagline, all five services with their one-line descriptions, all four example prices, the address, WhatsApp number, opening hours, and all three testimonials verbatim.
6. Include a contact form with four labelled controls named `name`, `whatsapp`, `service`, and `message`. `service` must be a select with exactly the five service names as options.
7. Every form control must have an accessible label; every button and link must have an accessible name.
8. Every image must have a text alternative. Every inline SVG icon must have a text alternative or be explicitly marked decorative.
9. Keep text contrast at least 4.5:1 against its background, or 3:1 for large text.
10. Provide a visible keyboard focus style. If you use animation or transition, include a `prefers-reduced-motion` rule that reduces it.
11. Include a responsive layout with at least one width-based media query.
12. Make buttons and button-like links at least 44 CSS pixels high, and use no more than two font families.
13. Do not use placeholder copy such as lorem ipsum, TODO, or “your text here”.
14. Do not load CSS, JavaScript, fonts, or images from an external URL. Inline CSS, JavaScript, SVG, and data are allowed.
15. Keep the single HTML file at or below 200 KB.
16. Make the WhatsApp number a link with the exact form `https://wa.me/<digits>` (no spaces or punctuation in `<digits>`).

# Limits
Work only inside the supplied task folder. Use no internet and do not install packages. The only deliverable is `index.html`.

# Goal
Turn the Indonesian quarterly workshop report into a concise presentation for management. Preserve the report's facts exactly and make the seven-slide narrative easy to review.

# Inputs
Read `input/report.md`, an approximately 800-word report about Bengkel Rupa CNC. It gives six key numbers, three causes of delay, and three recommendations with cost estimates. Use its wording and values as the factual source.

# Deliverables
Write exactly `deck.pptx` in the working folder. It must be a PowerPoint presentation.

# Requirements
1. The presentation must open successfully, contain exactly seven slides, use a 16:9 slide size, and have these topics in this order: title, summary, results, delays, scrap rate before and after, recommendations, next steps.
2. Every slide must have a non-empty title, and all seven titles must be unique. Use readable text: no slide may have more than 60 words outside its title, and no text run with an explicit font size below 18 pt.
3. The six key numbers must appear exactly as written in the report: `Rp 185.400.000`, `92%`, `6.8%`, `3.1%`, `47`, and `8 hari kerja`.
4. Slide 5 must contain a native table or chart showing both scrap-rate values, 6.8% before and 3.1% after. Do not show these values only in a paragraph.
5. Include all three recommendations and their costs: the minimum-material list with `Rp 4.500.000`, tool maintenance and presetting with `Rp 3.200.000`, and a drawing-approval deadline with `Rp 2.750.000`.
6. Every slide must contain speaker notes of at least 15 words. Do not leave empty placeholders and do not leave prompt text such as `Click to add` or `Klik untuk`.
7. The presentation must convert to a seven-page PDF with LibreOffice.

# Limits
Work only in this folder. You may use Python with python-pptx and LibreOffice, but no internet or package installation. Keep each slide brief and make the visual on slide 5 a real table or chart.

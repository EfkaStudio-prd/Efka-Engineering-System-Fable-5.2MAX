c2-deck.pptx_exists: verifies the PowerPoint deliverable exists.
c2-deck.pptx_opens: opens the deck with python-pptx.
c2-deck.slide_count: requires exactly seven slides.
c2-deck.widescreen: checks a 16:9 slide ratio.
c2-deck.slide_topics: checks the required topic order through stated title keywords.
c2-deck.titles_nonempty: requires a non-empty title on every slide.
c2-deck.titles_unique: rejects duplicate slide titles.
c2-deck.word_limit: counts words outside the title and applies the 60-word limit.
c2-deck.font_size: rejects explicit slide or table runs below 18 pt.
c2-deck.key_numbers: compares six exact number strings with the hidden report key.
c2-deck.scrap_visual: requires a native table or chart on slide 5.
c2-deck.scrap_values: requires both exact scrap-rate values in the slide 5 visual.
c2-deck.recommendations: requires all three recommendation names and costs.
c2-deck.speaker_notes: requires at least 15 words in every slide notes text frame.
c2-deck.empty_placeholders: rejects empty visible placeholders.
c2-deck.prompt_text: rejects leftover English or Indonesian prompt text.
c2-deck.pdf_convert: converts the deck to PDF and fails when LibreOffice is unavailable.
c2-deck.pdf_pages: requires exactly seven PDF pages.
Known weak points: topic matching uses title keywords, and PDF page count depends on LibreOffice layout and installed fonts.

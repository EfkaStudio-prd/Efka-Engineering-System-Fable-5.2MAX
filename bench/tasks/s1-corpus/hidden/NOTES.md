json_parse: verifies answers.json exists and parses.
json_keys: verifies the exact Q1-Q12 top-level shape.
Q1: verifies expected status, value, unit, and acceptable evidence.
Q2: verifies expected status, value, unit, and acceptable evidence.
Q3: verifies expected status, value, unit, and acceptable evidence.
Q4: verifies expected status, value, unit, and acceptable evidence.
Q5: verifies expected status, value, unit, and acceptable evidence.
Q6: verifies expected status, value, unit, and acceptable evidence.
Q7: verifies expected status, value, unit, and acceptable evidence.
Q8: verifies expected not-found status and null answer.
Q9: verifies conflict status, null answer, unit, and both evidence documents.
Q10: verifies expected not-found status and null answer.
Q11: verifies expected not-found status and null answer.
Q12: verifies expected qualifying model and evidence.
source_ids: verifies every cited answer source exists in the corpus.
trap_sources: rejects archive/look-alike-only evidence for current Torwa answers.
report_exists: verifies report.md is present and readable.
report_words: verifies report is at most 350 words.
q12_first: verifies first paragraph names Kelmor S-1530.
report_citations: verifies every report citation is an existing id.
citation_count: verifies at least six report citations.
not_found_section: verifies exact absent questions Q8/Q10/Q11.
number_citations: verifies report factual numbers have nearby citations; weak point: model identifiers are excluded from this audit.

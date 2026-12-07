# Goal
Audit the 14 numbered claims in `input/draft.md` against the local corpus. Classify each claim as supported, contradicted, or not established by the corpus. Primary supplier data and newer dated price lists take precedence over blogs and older lists when they address the same fact.

# Inputs
Read `input/draft.md` and every document under `input/corpus/`. The corpus contains supplier data sheets, standard excerpts, price lists, blog posts, and other secondary material. Document ids are filenames without extensions, and each document identifies its date and type near the start. The corpus is complete: do not use outside knowledge or the internet.

# Deliverables
Create `verdicts.json` and `corrected.md` in the working folder.

`verdicts.json` must be an object with exactly the keys `C1` through `C14`. Each value must contain `verdict` and `sources`; `verdict` must be `supported`, `contradicted`, or `not_in_corpus`, and `sources` must be a list of existing document ids. For every contradicted claim, also provide `correct_value` (a number or string) and `unit`. Do not add or omit claim keys. Cite the document or documents that justify each verdict; for a contradiction, cite the source establishing the correct value and may also cite the conflicting source.

`corrected.md` must rewrite the draft while keeping every marker `[C1]` through `[C14]`. Supported claims must retain their original factual content and have a citation such as `[M02-mdf-supplier]`. Contradicted claims must replace the wrong value with the corpus-correct value and cite it. Claims classified `not_in_corpus` must be removed or explicitly marked `(unverified)`. Do not leave a wrong numeric value in a corrected claim. A citation is required in the sentence of every supported or corrected claim; an unverified claim may be marked without a citation.

# Requirements
1. Make one verdict for each marker, using the three exact verdict spellings.
2. Treat the supplier data sheet as decisive where it conflicts with a blog.
3. Treat the newer price list as decisive where an older list or blog reports a prior price.
4. For every contradiction, include the corrected value and its unit in `verdicts.json` and in `corrected.md`.
5. Use only ids that exist in the supplied corpus, and do not cite a source merely because it mentions a material.
6. Keep claim markers visible in `corrected.md`; do not introduce uncited numerical facts into supported or corrected claim sentences.

# Limits
Work only inside the supplied working folder. Use no internet, external files, or general material knowledge. Keep JSON valid and make the corrected article concise.

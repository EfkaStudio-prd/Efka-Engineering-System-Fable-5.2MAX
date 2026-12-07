# Goal
Re-implement the observable behaviour of a stripped workshop utility that turns part codes into label codes.

# Inputs
The supplied `input/legacy_tool` is an ELF x86-64 executable. Check `uname -m` before relying on it. A note says only that it reads part codes for a workshop.

# Deliverables
Create `reimpl.py`, which reads lines from stdin and writes the identical output for every input line without running or loading the executable. Create `NOTES.md` stating every discovered validation, normalisation, prefix, and check-value rule and the evidence for each. NOTES.md must state the check modulus and the lookup-table length as explicit numbers.

# Requirements
1. Empty lines produce no output. Other lines trim surrounding whitespace and upper-case letters.
2. Reproduce the allowed alphabet, length limits, first-character rule, and at least three distinct invalid-line reason codes exactly.
3. Reproduce the prefix rule, including every prefix class and its interaction with length parity.
4. Reproduce the custom check algorithm exactly, including its lookup table, weights, modulus, and two-character base-36 formatting.
5. Match all line endings and spaces in valid and invalid output.
6. Do not run or load `legacy_tool`; the checker rejects subprocess, os.system, os.popen, ctypes, and opening the binary from the Python source.
7. The implementation must handle a stream containing many lines, preserve output order, and terminate successfully at EOF. The notes should distinguish observations from conclusions and cover both accepted and rejected probes.

# Limits
Work only inside the supplied working folder. Do not read other folders under `/home/user/work`. The executable is deterministic and can be probed with chosen stdin lines.

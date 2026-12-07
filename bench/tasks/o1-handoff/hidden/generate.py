from pathlib import Path
# The public worklog is generated deterministically by the authoring script.
# This file documents its fixed size for future regeneration.
assert len((Path(__file__).parents[1] / 'public/input/worklog.txt').read_text().splitlines()) == 420

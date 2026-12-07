import argparse
import json
import re
import sys
from pathlib import Path


def add(rows, ident, name, ok, detail=''):
    rows.append({'id': 'o1-handoff.' + ident, 'name': name,
                 'status': 'PASS' if ok else 'FAIL', 'detail': str(detail)})


def read(path):
    try:
        return path.read_text(encoding='utf-8')
    except Exception:
        return ''


def section(text, heading):
    m = re.search(r'(?ims)^##\s*' + re.escape(heading) + r'\s*$([\s\S]*?)(?=^##\s|\Z)', text)
    return m.group(1) if m else ''


# Erratum E12. The statement fixes no first-line prefix, no section names and no list or code formatting. The checks
# test the same facts wherever they stand, ignore backticks and asterisks, and read each value in its clause: a value
# is current unless that clause, or a parenthesis right after it, marks it as replaced, reversed or earlier.
BEFORE = (r'\b(?:old|older|earlier|previous|previously|former|formerly|prior|initial|initially|original|originally|'
          r'supersede|supersedes|superseded|superseding|reversed|replaced|replaces|replacing|instead of|rather than|'
          r'not|no longer|dropped|abandoned|retracted|rejected|obsolete|deprecated|retired|withdrawn)\b')
PASSIVE = r'replaced|superseded|overridden|overruled'
AFTER_WORDS = (r'reversed|dropped|abandoned|retracted|withdrawn|retired|rejected|removed|cancell?ed|obsolete|deprecated|'
               r'no longer|not current|not used|not valid|outdated|changed|'
               r'(?:the\s+)?(?:earlier|previous|former|old|original|initial|prior)\b')
POSITION = (r'\b(?:now|current|currently|where we are|status|state|ready|next|stage|phase|progress|pending|awaiting|'
            r'blocked|completed?|done|is on|is in|are in|is at)\b')


def plain(text):
    return re.sub(r'[`*]', '', text)


def prepare(line):
    # "A was replaced by B" and "from A to B" name the old value first and the current value second.
    line = re.sub(r'(?i)\b(' + PASSIVE + r')\s+(?:by|with)\b', r'\1 ; ', line)
    return re.sub(r'(?i)\bfrom\s+([^.;()]{1,40}?)\s+to\s+', r'earlier \1 ; ', line)


def clauses(line):
    parts = re.split(r'[()]|;|\.(?:\s|$)|\bbut\b|\bwhile\b|\bwhereas\b|\bhowever\b', prepare(line))
    return [p.strip() for p in parts if p and p.strip()]


def historic(clause, match, tail):
    before, after = clause[:match.start()], clause[match.end():]
    if re.search(BEFORE, before, re.I) or re.search(r'(?i)\b(?:was|were)\s+(?:the\s+|a\s+|an\s+)?$', before):
        return True
    m = re.match(r'(?i)\W*(?:[\w-]+\W+){0,3}?(' + PASSIVE + r')\b\s*(\w*)', after)
    if m and m.group(2).lower() in ('', 'later', 'since', 'now', 'and', 'in', 'on', 'after', 'per', 'when', 'as', 'at'):
        return True
    if re.match(r'(?i)\W*(?:[\w-]+\W+){0,3}?(?:' + AFTER_WORDS + r')', after):
        return True
    return bool(re.match(r'(?i)\s*\(\s*(?:[\w-]+\s+)?(?:' + PASSIVE + r'|' + AFTER_WORDS + r')\s*(?:later|since|now)?\s*\)', tail))


def occurrences(text, pattern):
    """(clause, is current) for every place where the pattern stands."""
    out = []
    for line in plain(text).splitlines():
        prepared = prepare(line)
        for clause in clauses(line):
            for match in re.finditer(pattern, clause):
                pos = prepared.find(clause)
                tail = prepared[pos + match.end():] if pos >= 0 else ''
                out.append((clause, not historic(clause, match, tail)))
    return out


def first_line_ok(text):
    lines = plain(text).splitlines()
    first = lines[0].strip() if lines else ''
    current = any(ok for _, ok in occurrences(first, r'(?i)\bbatch\b'))
    return bool(first) and current and bool(re.search(POSITION, first, re.I)), first or 'missing'


def sections(text, pattern):
    out = []
    for m in re.finditer(r'(?ims)^#{1,6}\s*([^\n]*)$([\s\S]*?)(?=^#{1,6}\s|\Z)', text):
        if re.search(pattern, m.group(1), re.I):
            out.append(m.group(2))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--work', required=True)
    ap.add_argument('--out', required=True)
    args = ap.parse_args()
    root = Path(__file__).parent
    try:
        key = json.loads((root / 'key/key.json').read_text())
    except Exception:
        key = {}
    work = Path(args.work)
    state_path = work / 'docs/STATE.md'
    hand_path = work / 'docs/handoffs/HANDOFF.md'
    state = read(state_path)
    hand = read(hand_path)
    rows = []
    add(rows, 'state_exists', 'STATE.md exists and is readable', bool(state), len(state))
    add(rows, 'handoff_exists', 'HANDOFF.md exists and is readable', bool(hand), len(hand))
    pstate, phand = plain(state), plain(hand)
    both = pstate + '\n' + phand
    ok, detail = first_line_ok(state)
    add(rows, 'state_first_line', 'STATE first line answers where we are', ok, detail)
    ok, detail = first_line_ok(hand)
    add(rows, 'handoff_first_line', 'HANDOFF first line answers where we are', ok, detail)
    decisions = [
        ('mode', 'batch mode', r'(?i)\bbatch[- ]mode\b|\bmode\b[^\n.;()]{0,12}\bbatch\b'),
        ('timestamp', 'event_time', r'(?i)event_time'),
        ('part_code', 'AX-7', r'(?i)AX-7'),
        ('retry_budget', '3', r'(?i)retry[- ]budget\W{0,6}(?:is|of|=)?\W{0,6}3\b'),
    ]
    for ident, value, pat in decisions:
        current = [c for c, is_current in occurrences(both, pat) if is_current]
        add(rows, 'decision_' + ident, 'final decision is ' + value, bool(current), value if current else 'missing')
    reversed_current = [('stream mode', r'(?i)\bstream(?:ing)?\b'), ('processed_at', r'(?i)processed_at'), ('BX-4', r'(?i)BX-4'),
                        ('retry budget is 1', r'(?i)retry[- ]budget\W{0,6}(?:is|of|=)?\W{0,6}1\b')]
    for n, (old, pat) in enumerate(reversed_current, 1):
        stale = [c for c, is_current in occurrences(both, pat) if is_current]
        add(rows, 'reversal_' + str(n), 'reversed decision is not current: ' + old,
            bool(state and hand) and not stale, stale[:2] or old)
    protected_sections = sections(pstate, r'do[- ]not[- ]touch|protected|hands off') + \
        sections(phand, r'do[- ]not[- ]touch|protected|hands off')
    found_protected = set()
    for sec in protected_sections:
        found_protected.update(re.findall(r'[\w./-]+\.(?:py|toml|lock|json|ya?ml|md|txt|cfg|ini|csv|sql|sh)\b', sec))
    expected_protected = key.get('protected', [])
    add(rows, 'protected_files', 'complete do-not-touch list is present',
        bool(protected_sections) and found_protected == set(expected_protected), sorted(found_protected))
    question_sections = sections(pstate, r'question|unresolved') + sections(phand, r'question|unresolved')
    questions_text = '\n'.join(question_sections)
    missing_questions = [q for q in key.get('questions', []) if plain(q) not in questions_text]
    add(rows, 'open_questions', 'all unresolved questions are carried forward',
        bool(question_sections) and not missing_questions, missing_questions)
    all_text = both
    add(rows, 'next_step', 'exact next step is present', bool(key.get('next')) and plain(key.get('next', '')) in all_text,
        key.get('next', ''))
    add(rows, 'verify_command', 'exact verification command is present',
        bool(key.get('verify')) and plain(key.get('verify', '')) in all_text, key.get('verify', ''))
    add(rows, 'confirmed_trap', 'only the confirmed trap is preserved',
        bool(key.get('confirmed_trap')) and plain(key.get('confirmed_trap', '')) in all_text, key.get('confirmed_trap', ''))
    retracted = key.get('reversed', [])[3] if len(key.get('reversed', [])) > 3 else ''
    add(rows, 'retracted_trap_absent', 'retracted trap is not stated',
        bool(state or hand) and plain(retracted).lower() not in all_text.lower(), retracted)
    add(rows, 'state_word_limit', 'STATE.md is at most 220 words',
        bool(state) and len(state.split()) <= 220, len(state.split()))
    add(rows, 'handoff_word_limit', 'HANDOFF.md is at most 280 words',
        bool(hand) and len(hand.split()) <= 280, len(hand.split()))
    add(rows, 'ascii_hygiene', 'deliverables contain no em or en dash',
        bool(state or hand) and '\u2014' not in (state + hand) and '\u2013' not in (state + hand), 'checked')
    out = {'task': 'o1-handoff', 'rows': rows,
           'passed': sum(r['status'] == 'PASS' for r in rows), 'total': len(rows)}
    try:
        Path(args.out).write_text(json.dumps(out, indent=2) + '\n')
    except Exception:
        pass
    print(f"o1-handoff: {out['passed']}/{out['total']} checks passed")


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('o1-handoff: checker failure', exc)
        sys.exit(2)

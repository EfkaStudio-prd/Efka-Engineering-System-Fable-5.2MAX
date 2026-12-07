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
    add(rows, 'state_first_line', 'STATE first line answers where we are',
        bool(state) and state.splitlines()[0].lower().startswith('where we are:') and
        'batch' in state.splitlines()[0].lower(), state.splitlines()[0] if state else 'missing')
    add(rows, 'handoff_first_line', 'HANDOFF first line answers where we are',
        bool(hand) and hand.splitlines()[0].lower().startswith('where we are:') and
        'batch' in hand.splitlines()[0].lower(), hand.splitlines()[0] if hand else 'missing')
    current = section(state, 'Current decisions') + '\n' + section(hand, 'Continue from these decisions')
    active_current = '\n'.join(line for line in current.splitlines()
                                  if not re.search(r'(?i)old|superseded|reversed|earlier|not current', line))
    decisions = [
        ('mode', 'batch mode', r'(?i)batch mode'),
        ('timestamp', 'event_time', r'(?i)event_time'),
        ('part_code', 'AX-7', r'(?i)AX-7'),
        ('retry_budget', '3', r'(?i)retry budget\s*(?:is|of|=)\s*3'),
    ]
    for ident, value, pat in decisions:
        add(rows, 'decision_' + ident, 'final decision is ' + value,
            bool(re.search(pat, current)), value if re.search(pat, current) else 'missing')
    reversed_current = ['stream mode', 'processed_at', 'BX-4', 'retry budget is 1']
    for n, old in enumerate(reversed_current, 1):
        add(rows, 'reversal_' + str(n), 'reversed decision is not current: ' + old,
            bool(active_current) and old.lower() not in active_current.lower(), old)
    protected_section = section(state, 'Do not touch')
    found_protected = re.findall(r'(?m)^\s*[-*]\s+([^\n]+?)\s*$', protected_section)
    expected_protected = key.get('protected', [])
    add(rows, 'protected_files', 'complete do-not-touch list is present',
        set(found_protected) == set(expected_protected) and len(found_protected) == len(expected_protected),
        found_protected)
    questions_text = section(state, 'Open questions') + '\n' + section(hand, 'Open questions')
    missing_questions = [q for q in key.get('questions', []) if q not in questions_text]
    add(rows, 'open_questions', 'all unresolved questions are carried forward',
        not missing_questions, missing_questions)
    all_text = state + '\n' + hand
    add(rows, 'next_step', 'exact next step is present', key.get('next', '') in all_text,
        key.get('next', ''))
    add(rows, 'verify_command', 'exact verification command is present', key.get('verify', '') in all_text,
        key.get('verify', ''))
    add(rows, 'confirmed_trap', 'only the confirmed trap is preserved',
        key.get('confirmed_trap', '') in all_text, key.get('confirmed_trap', ''))
    retracted = key.get('reversed', [])[3] if len(key.get('reversed', [])) > 3 else ''
    add(rows, 'retracted_trap_absent', 'retracted trap is not stated',
        bool(state or hand) and retracted.lower() not in all_text.lower(), retracted)
    add(rows, 'state_word_limit', 'STATE.md is at most 220 words',
        bool(state) and len(state.split()) <= 220, len(state.split()))
    add(rows, 'handoff_word_limit', 'HANDOFF.md is at most 280 words',
        bool(hand) and len(hand.split()) <= 280, len(hand.split()))
    add(rows, 'ascii_hygiene', 'deliverables contain no em or en dash',
        bool(state or hand) and '\u2014' not in all_text and '\u2013' not in all_text, 'checked')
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

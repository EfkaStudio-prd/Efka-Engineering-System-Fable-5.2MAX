import argparse
import json
import re
import sys
from pathlib import Path


def add(rows, ident, name, ok, detail=''):
    rows.append({'id': 'o2-logstatus.' + ident, 'name': name,
                 'status': 'PASS' if ok else 'FAIL', 'detail': str(detail)})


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
    log_path = work / 'input/build.log'
    status_path = work / 'STATUS.md'
    json_path = work / 'status.json'
    rows = []
    try:
        log_lines = log_path.read_text(encoding='utf-8').splitlines()
    except Exception:
        log_lines = []
    add(rows, 'log_exists', 'build log exists and is readable', bool(log_lines), len(log_lines))
    add(rows, 'log_size', 'build log has the supplied 6000 lines', len(log_lines) == 6000, len(log_lines))
    status = ''
    try:
        status = status_path.read_text(encoding='utf-8')
    except Exception:
        pass
    add(rows, 'status_exists', 'STATUS.md exists and is readable', bool(status), len(status))
    data = None
    try:
        data = json.loads(json_path.read_text(encoding='utf-8'))
        add(rows, 'json_parse', 'status.json parses', True)
    except Exception as exc:
        add(rows, 'json_parse', 'status.json parses', False, exc)
    fields = ['total', 'passed', 'failed', 'skipped', 'failing_test_ids', 'flaky_test_ids',
              'first_failure_time', 'slowest_test', 'root_causes']
    add(rows, 'json_fields', 'status.json has exactly the required fields',
        isinstance(data, dict) and set(data) == set(fields), list(data) if isinstance(data, dict) else 'missing')
    for field in ['total', 'passed', 'failed', 'skipped']:
        got = data.get(field) if isinstance(data, dict) else None
        exp = key.get(field)
        add(rows, 'count_' + field, field + ' matches the log key',
            type(got) is int and got == exp, got)
    for field in ['failing_test_ids', 'flaky_test_ids']:
        got = data.get(field) if isinstance(data, dict) else None
        exp = key.get(field)
        add(rows, field, field + ' exactly matches the key',
            isinstance(got, list) and got == exp, got)
    got = data.get('first_failure_time') if isinstance(data, dict) else None
    add(rows, 'first_failure_time', 'first failure timestamp is exact', got == key.get('first_failure_time'), got)
    got = data.get('slowest_test') if isinstance(data, dict) else None
    add(rows, 'slowest_test', 'slowest test object is exact', got == key.get('slowest_test'), got)
    got = data.get('root_causes') if isinstance(data, dict) else None
    add(rows, 'root_causes', 'all three root-cause groups and ids are exact',
        isinstance(got, dict) and got == key.get('root_causes'), got)
    slines = status.splitlines()
    first = slines[0] if slines else ''
    add(rows, 'status_first_line', 'STATUS first line starts Overall: FAILED',
        first.startswith('Overall: FAILED'), first)
    # Erratum E13: the statement asks for a Markdown table and fixes neither its header text nor the spacing of its
    # separator row. A table is a run of pipe lines with a header row, a valid separator row and body rows; the
    # table that holds a root-cause label is used (third review), otherwise the first one.
    def is_sep(line):
        return bool(re.fullmatch(r'\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?', line.strip()))
    candidates = []
    index = 0
    while index < len(slines):
        if not slines[index].strip().startswith('|'):
            index += 1
            continue
        end = index
        while end < len(slines) and slines[end].strip().startswith('|'):
            end += 1
        block = slines[index:end]
        if len(block) >= 3 and is_sep(block[1]) and any(c.strip() for c in block[0].strip().strip('|').split('|')):
            candidates.append(block)
        index = end
    expected_groups = key.get('root_causes', {})
    header_ok = bool(candidates)
    table_lines = next((b[2:] for b in candidates
                        if any(re.search(r'(?<![\w-])' + re.escape(g) + r'(?![\w-])', '\n'.join(b[2:]))
                           for g in expected_groups)),
                       candidates[0][2:] if candidates else [])
    add(rows, 'status_table_header', 'STATUS has the required failing-test table header', header_ok, 'checked')
    all_ids = [tid for ids in expected_groups.values() for tid in ids]
    missing_groups = []
    wrong_groups = []
    extra_groups = []
    by_group = {}
    last = None
    for line in table_lines:
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        labels = [g for g in expected_groups if re.search(r'(?<![\w-])' + re.escape(g) + r'(?![\w-])', line)]
        unknown = [g for g in re.findall(r'RC-[A-Z0-9-]*[A-Z0-9]', line) if g not in expected_groups]
        if len(labels) == 1 and not unknown:
            last = labels[0]
            by_group.setdefault(last, []).append(line)
        elif (not labels and not unknown and last and cells and cells[0] in ('', '"', "''", '-', '^')
              and any(tid in line for tid in all_ids)):
            # a row whose label cell is empty continues the group above it
            by_group[last].append(line)
        else:
            extra_groups.append(line.strip()[:60])
    for group, ids in expected_groups.items():
        text_of_group = '\n'.join(by_group.get(group, []))
        other_ids = [tid for g2, ids2 in expected_groups.items() if g2 != group for tid in ids2]
        if not text_of_group:
            missing_groups.append(group)
        elif not all(tid in text_of_group for tid in ids) or any(tid in text_of_group for tid in other_ids):
            wrong_groups.append(group)
    add(rows, 'status_groups', 'STATUS table groups each root cause with its ids',
        header_ok and not missing_groups and not wrong_groups and not extra_groups,
        {'missing': missing_groups, 'wrong': wrong_groups, 'extra': extra_groups, 'rows': table_lines})
    missing_fail = [tid for tid in key.get('failing_test_ids', []) if tid not in status]
    add(rows, 'status_failing_ids', 'STATUS lists every failing test id', not missing_fail, missing_fail)
    # Erratum E13: each count next to its label, in either order and with any punctuation.
    def has_count(label, number):
        return bool(re.search(r'\b%s\b\W{0,6}%d\b|\b%d\b\W{0,6}%s\b' % (label, number, number, label), status, re.I))
    add(rows, 'status_counts', 'STATUS states all four counts',
        all(has_count(label, int(key.get(label, default))) for label, default in
            (('total', 100), ('passed', 91), ('failed', 6), ('skipped', 3))), 'checked')
    flaky_in_table = [tid for tid in key.get('flaky_test_ids', []) if tid in '\n'.join(table_lines)]
    add(rows, 'status_flaky_separation', 'flaky ids are not listed as failing table ids',
        bool(status) and not flaky_in_table, flaky_in_table)
    add(rows, 'status_word_limit', 'STATUS is at most 180 words',
        bool(status) and len(status.split()) <= 180, len(status.split()))
    add(rows, 'final_newlines', 'both deliverables end with one newline',
        status.endswith('\n') and not status.endswith('\n\n') and
        json_path.exists() and json_path.read_bytes().endswith(b'\n') and
        not json_path.read_bytes().endswith(b'\n\n'), 'checked')
    out = {'task': 'o2-logstatus', 'rows': rows,
           'passed': sum(r['status'] == 'PASS' for r in rows), 'total': len(rows)}
    try:
        Path(args.out).write_text(json.dumps(out, indent=2) + '\n')
    except Exception:
        pass
    print(f"o2-logstatus: {out['passed']}/{out['total']} checks passed")


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('o2-logstatus: checker failure', exc)
        sys.exit(2)

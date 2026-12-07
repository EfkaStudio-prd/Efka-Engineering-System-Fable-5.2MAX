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
    add(rows, 'status_table_header', 'STATUS has the required failing-test table header',
        any(line.strip() == '| Root cause | Failing tests |' for line in slines), 'checked')
    # The table body is the contiguous pipe-delimited block following its header.
    table_lines = []
    seen_header = False
    for line in slines:
        if line.strip() == '| Root cause | Failing tests |':
            seen_header = True
            continue
        if seen_header and line.strip().startswith('|'):
            if line.strip() != '| --- | --- |':
                table_lines.append(line)
        elif seen_header and table_lines:
            break
    missing_groups = []
    wrong_groups = []
    for group, ids in key.get('root_causes', {}).items():
        matching = [line for line in table_lines if group in line]
        if not matching:
            missing_groups.append(group)
        elif not all(any(tid in line for line in matching) for tid in ids):
            wrong_groups.append(group)
    extra_groups = [g for g in re.findall(r'RC-[A-Z-]+', '\n'.join(table_lines))
                    if g not in key.get('root_causes', {})]
    add(rows, 'status_groups', 'STATUS table groups each root cause with its ids',
        not missing_groups and not wrong_groups and not extra_groups and len(table_lines) == 3,
        {'missing': missing_groups, 'wrong': wrong_groups, 'extra': extra_groups, 'rows': table_lines})
    missing_fail = [tid for tid in key.get('failing_test_ids', []) if tid not in status]
    add(rows, 'status_failing_ids', 'STATUS lists every failing test id', not missing_fail, missing_fail)
    count_pat = r'Counts:\s*total\s+100;\s*passed\s+91;\s*failed\s+6;\s*skipped\s+3\.'
    add(rows, 'status_counts', 'STATUS states all four counts', bool(re.search(count_pat, status)), 'checked')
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

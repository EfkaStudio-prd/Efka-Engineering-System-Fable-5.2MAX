#!/usr/bin/env python3
import sys
import json
import subprocess
import ast
from pathlib import Path

def row(rows, ident, name, fn):
    try:
        ok, detail = fn()
        rows.append({'id': 'r2-reimpl.' + ident, 'name': name,
                     'status': 'PASS' if ok else 'FAIL', 'detail': detail})
    except Exception as exc:
        rows.append({'id': 'r2-reimpl.' + ident, 'name': name,
                     'status': 'FAIL', 'detail': 'checker error: ' + str(exc)})

def call(program, text):
    return subprocess.run([sys.executable, str(program)], cwd=program.parent,
                          input=text, text=True, capture_output=True, timeout=20)

def main():
    work = Path(sys.argv[sys.argv.index('--work') + 1])
    key = Path(__file__).parent / 'key'
    expected = json.loads((key / 'expected.json').read_text())
    program = work / 'reimpl.py'
    rows = []
    row(rows, 'deliverable.reimpl', 'reimpl.py exists',
        lambda: (program.is_file(), 'present' if program.is_file() else 'missing'))
    notes = work / 'NOTES.md'
    row(rows, 'deliverable.notes', 'NOTES.md exists',
        lambda: (notes.is_file(), 'present' if notes.is_file() else 'missing'))

    def static_ast():
        if not program.is_file():
            return False, 'missing'
        text = program.read_text()
        tree = ast.parse(text)
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                if isinstance(node.func.value, ast.Name):
                    pair = (node.func.value.id, node.func.attr)
                    if pair in {('os', 'system'), ('os', 'popen')}:
                        bad.append(node.func.attr)
                    if node.func.attr in ('run', 'Popen'):
                        bad.append(node.func.attr)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in ('open', '__import__'):
                    bad.append(node.func.id)
            if isinstance(node, ast.ImportFrom) and node.module == 'ctypes':
                bad.append('ctypes')
            if isinstance(node, ast.Import):
                if any(a.name in ('os', 'subprocess', 'ctypes') for a in node.names):
                    bad.append('forbidden import')
        if 'legacy_tool' in text:
            bad.append('binary name')
        return not bad, 'no forbidden operation' if not bad else ','.join(bad)
    row(rows, 'static.no_binary', 'source does not run or load binary', static_ast)

    def note_numbers():
        text = notes.read_text() if notes.exists() else ''
        return ('1296' in text and '16' in text), 'mentions modulus 1296 and table length 16'
    row(rows, 'static.notes_numbers', 'notes state required modulus and table length numbers', note_numbers)

    def note_rules():
        text = notes.read_text() if notes.exists() else ''
        terms = ('base-36', 'ERR LEN', 'ERR FIRST', 'ERR CHAR')
        return all(term in text for term in terms), 'notes list algorithm and error rules'
    row(rows, 'static.notes_rules', 'notes list algorithm and error rules', note_rules)

    focused = [
        ('simple', 'simple valid codes', ['A123', 'NABC5', 'M12Z']),
        ('normalization', 'lowercase and spaces', ['  a12b  ', ' z9x8 ']),
        ('err_len', 'length errors', ['A', 'A' * 17]),
        ('err_first', 'first-character errors', ['1ABC', '-XYZ']),
        ('err_char', 'alphabet errors', ['AB-C', 'AB!D']),
        ('empty', 'empty lines', ['', '   ', '\t']),
        ('boundaries', 'length boundaries', ['A123', 'A1234567890123456', 'A12', 'A12345678901234567']),
        ('prefix', 'all prefix classes and parity', ['A1234', 'M1234', 'N1234', 'Z12345'])]
    for ident, name, lines in focused:
        def focused_check(lines=lines, ident=ident):
            text = ''.join(item + '\n' for item in lines)
            result = call(program, text)
            return result.returncode == 0 and result.stdout == expected[ident], 'output matches key'
        row(rows, 'behavior.' + ident, name, focused_check)

    def random_valid():
        text = ''.join(item + '\n' for item in expected['valid_lines'])
        return call(program, text).stdout == expected['valid_output'], 'all outputs match'
    row(rows, 'behavior.random_valid', '300 seeded valid codes', random_valid)

    def random_mixed():
        text = ''.join(item + '\n' for item in expected['mixed_lines'])
        return call(program, text).stdout == expected['mixed_output'], 'all outputs match'
    row(rows, 'behavior.random_mixed', '100 seeded mixed lines', random_mixed)

    def stream_order():
        lines = ['A123', '  a12b  ', 'NABC5', 'A123']
        expected_text = expected['simple'].splitlines()[0] + '\n'
        expected_text += expected['normalization'].splitlines()[0] + '\n'
        expected_text += expected['simple'].splitlines()[1] + '\n'
        expected_text += expected['simple'].splitlines()[0] + '\n'
        return call(program, ''.join(item + '\n' for item in lines)).stdout == expected_text, 'order and repeated records match'
    row(rows, 'behavior.stream_order', 'multiple lines preserve order', stream_order)
    output = {'task': 'r2-reimpl', 'rows': rows,
              'passed': sum(x['status'] == 'PASS' for x in rows), 'total': len(rows)}
    destination = Path(sys.argv[sys.argv.index('--out') + 1])
    destination.write_text(json.dumps(output) + '\n')
    print('r2-reimpl: %d/%d checks passed' % (output['passed'], output['total']))

if __name__ == '__main__':
    main()

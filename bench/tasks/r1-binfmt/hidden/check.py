#!/usr/bin/env python3
import sys
import json
import subprocess
from pathlib import Path

def row(rows, ident, name, fn):
    try:
        ok, detail = fn()
        status = "PASS" if ok else "FAIL"
        rows.append({"id": "r1-binfmt." + ident, "name": name,
                     "status": status, "detail": detail})
    except Exception as exc:
        rows.append({"id": "r1-binfmt." + ident, "name": name,
                     "status": "FAIL", "detail": "checker error: " + str(exc)})

def run(dec, filename):
    return subprocess.run([sys.executable, str(dec), str(filename)], cwd=dec.parent,
                          capture_output=True, text=True, timeout=20)

def same(a, b):
    numeric = (int, float)
    if isinstance(a, numeric) and not isinstance(a, bool):
        if isinstance(b, numeric) and not isinstance(b, bool):
            return abs(float(a) - float(b)) <= 1e-6
    if type(a) != type(b):
        return False
    if isinstance(a, dict):
        return set(a) == set(b) and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b

def main():
    work = Path(sys.argv[sys.argv.index('--work') + 1])
    rows = []
    inp = work / 'input'
    dec = work / 'decode.py'
    key = Path(__file__).parent / 'key'
    row(rows, 'deliverable.decode', 'decode.py exists and runs',
        lambda: (dec.is_file(), 'present' if dec.is_file() else 'missing'))
    row(rows, 'deliverable.format', 'FORMAT.md exists',
        lambda: ((work / 'FORMAT.md').is_file(),
                 'present' if (work / 'FORMAT.md').is_file() else 'missing'))

    def stdlib():
        if not dec.is_file():
            return False, 'missing'
        text = dec.read_text()
        bad = any(x in text for x in ('numpy', 'pandas', 'requests', 'Crypto'))
        return not bad, 'no non-standard dependency' if not bad else 'dependency named'
    row(rows, 'static.stdlib', 'decoder uses standard-library names only', stdlib)

    for name, label in [('s1', 'sample s1'), ('s2', 'sample s2'),
                        ('s3', 'sample s3'), ('s4', 'sample s4')]:
        def sample_check(name=name):
            filename = inp / (name + '.efk')
            sample_key = inp / (name + '.json')
            if not sample_key.exists():
                sample_key = key / (name + '.json')
            result = run(dec, filename)
            if result.returncode != 0:
                return False, 'exit ' + str(result.returncode)
            try:
                return same(json.loads(result.stdout), json.loads(sample_key.read_text())), 'decoded JSON matches key'
            except Exception as exc:
                return False, str(exc)
        row(rows, 'samples.' + name, label + ' matches JSON key', sample_check)

    hidden = [('hv1', 'version 1'), ('hv2', 'version 2'), ('hzero', 'zero tools'),
              ('hlong', '5000-point path'), ('hneg', 'negative coordinates'),
              ('harc', 'arcs'), ('hnonascii', 'non-ASCII text')]
    for name, label in hidden:
        def hidden_check(name=name):
            result = run(dec, key / (name + '.efk'))
            if result.returncode != 0:
                return False, 'exit ' + str(result.returncode)
            got = json.loads(result.stdout)
            expected = json.loads((key / (name + '.json')).read_text())
            return same(got, expected), 'decoded JSON matches key'
        row(rows, 'hidden.' + name, label + ' hidden file decodes', hidden_check)

    def crc():
        source = key / 'hv1.efk'
        bad = key / '_bad_crc.efk'
        data = bytearray(source.read_bytes())
        data[20] ^= 1
        bad.write_bytes(data)
        try:
            result = run(dec, bad)
            return result.returncode == 3 and result.stderr.strip() != '', 'exit 3 with stderr'
        finally:
            bad.unlink(missing_ok=True)
    row(rows, 'errors.crc', 'wrong CRC is rejected', crc)

    def truncated():
        source = key / 'hv2.efk'
        bad = key / '_trunc.efk'
        bad.write_bytes(source.read_bytes()[:-5])
        try:
            result = run(dec, bad)
            return result.returncode == 3 and result.stderr.strip() != '', 'exit 3 with stderr'
        finally:
            bad.unlink(missing_ok=True)
    row(rows, 'errors.truncated', 'truncated file is rejected', truncated)

    documentation = (work / 'FORMAT.md').read_text(errors='ignore') \
        if (work / 'FORMAT.md').exists() else ''
    terms = [('docs.crc', 'crc32'), ('docs.zlib', 'zlib'),
             ('docs.delta', 'delta encoding'), ('docs.magic', 'EFK1')]
    for ident, term in terms:
        def doc_check(term=term):
            found = term.lower() in documentation.lower()
            return found, 'term present' if found else 'term missing'
        row(rows, ident, 'FORMAT.md names ' + term, doc_check)
    output = {'task': 'r1-binfmt', 'rows': rows,
              'passed': sum(x['status'] == 'PASS' for x in rows), 'total': len(rows)}
    destination = Path(sys.argv[sys.argv.index('--out') + 1])
    destination.write_text(json.dumps(output) + '\n')
    print('r1-binfmt: %d/%d checks passed' % (output['passed'], output['total']))

if __name__ == '__main__':
    main()

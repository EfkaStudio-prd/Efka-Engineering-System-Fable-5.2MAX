from pathlib import Path

OUT = Path(__file__).parents[2] / 'public/input/build.log'
lines = []
lines.append('2025-03-01T10:00:00Z [INFO] build started')
lines.append('2025-03-01T10:00:01Z [INFO] compiling 19 modules')
# Deterministic noise before the test stream.
for i in range(1, 5701):
    if i % 17 == 0:
        lines.append(f'2025-03-01T10:{i // 60:02d}:{i % 60:02d}Z [WARN] cache miss for artifact-{i:04d}')
    elif i % 31 == 0:
        lines.append(f'2025-03-01T10:{i // 60:02d}:{i % 60:02d}Z [INFO] worker heartbeat {i:04d}')
    else:
        lines.append(f'2025-03-01T10:{i // 60:02d}:{i % 60:02d}Z [DEBUG] compiler noise line {i:04d}')
lines.append('2025-03-01T10:16:00Z [INFO] test phase started')
# 85 ordinary passing tests.
for i in range(1, 86):
    lines.append(f'2025-03-01T10:16:{i % 60:02d}Z [TEST] test_core_{i:03d} PASS duration={0.20 + i / 1000:.2f}s')
# Flaky tests fail once and pass on retry.
flaky = [('test_core_086', '10:17:20', '0.91'), ('test_core_087', '10:17:21', '1.02'),
         ('test_core_088', '10:17:22', '0.88'), ('test_core_089', '10:17:23', '1.15'),
         ('test_core_090', '10:17:24', '0.77'), ('test_core_091', '10:17:25', '1.31')]
for tid, tm, dur in flaky:
    lines.append(f'2025-03-01T{tm}Z [TEST] {tid} FAIL attempt=1 reason=transient')
    lines.append(f'2025-03-01T{tm}Z [RETRY] {tid} retrying')
    lines.append(f'2025-03-01T{tm}Z [TEST] {tid} PASS attempt=2 duration={dur}s')
# The first failed attempt is deliberately the earliest failure.
failed = [
    ('test_auth_101', '10:17:42', '12.84', 'RC-AUTH-TOKEN', 'expired token fixture'),
    ('test_auth_102', '10:17:43', '3.20', 'RC-AUTH-TOKEN', 'expired token fixture'),
    ('test_db_201', '10:17:44', '4.10', 'RC-DB-MIGRATION', 'migration lock'),
    ('test_db_202', '10:17:45', '5.70', 'RC-DB-MIGRATION', 'migration lock'),
    ('test_ui_301', '10:17:46', '2.70', 'RC-UI-SELECTOR', 'selector mismatch'),
    ('test_ui_302', '10:17:47', '2.60', 'RC-UI-SELECTOR', 'selector mismatch'),
]
for tid, tm, dur, rc, reason in failed:
    lines.append(f'2025-03-01T{tm}Z [TEST] {tid} FAIL duration={dur}s root_cause={rc} reason={reason}')
for i in range(1, 4):
    lines.append(f'2025-03-01T10:18:0{i}Z [TEST] test_misc_40{i} SKIP reason=not scheduled')
lines.append('2025-03-01T10:18:10Z [INFO] test summary total=100 passed=91 failed=6 skipped=3')
lines.append('2025-03-01T10:18:11Z [INFO] build finished state=FAILED')
# Pad to exactly 6000 lines with deterministic post-summary noise.
while len(lines) < 6000:
    i = len(lines) + 1
    lines.append(f'2025-03-01T10:19:{i % 60:02d}Z [DEBUG] post-summary noise line {i:04d}')
assert len(lines) == 6000
OUT.write_text('\n'.join(lines) + '\n')

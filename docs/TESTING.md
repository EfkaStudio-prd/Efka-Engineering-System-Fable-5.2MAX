# Pengujian dan skor

## Lapis uji

| Lapis | Yang diuji | Bobot | Minimum cek PASS atau FAIL | Di mana jalan |
|---|---|---:|---:|---|
| L0 | Lint statis: JSON, shell, Python, frontmatter skill, rujukan silang, pin versi, tim dan aturan benchmark | 5 | 40 | `python3 tools/lint_kit.py` |
| L1 | Guard hook: fixture perintah dan file, lima bentuk payload harness, fail closed dan memori sesi | 10 | 40 | `python3 tests/run.py --only L1` |
| L2 | CLI `ees` dan installer, offline dengan tool tiruan | 10 | 45 | `python3 tests/run.py --only L2` |
| L3 | Instalasi nyata di runner Ubuntu dan container | 15 | 20 | CI |
| L4 | Add-on dan MCP: REA, browser, .NET, Kaitai, Android, Ghidra dan gh | 5 | 8 | CI |
| L5 | Claude Code CLI asli dengan model tiruan: hook, izin, sandbox, skill, subagent dan memori | 20 | 90 | CI |
| L6 | Alat tim `ees check`, `pack`, `binview` dan `cad`, dengan tes unit pemeriksa | 10 | 300 | `python3 tests/run.py --only L6` dan `python3 -m unittest discover -s tests/tools` |
| L7 | Adapter Codex, Gemini, Cursor, Copilot dan OpenCode: file, hook, fail closed, add/remove | 10 | 30 | `python3 tests/run.py --only L7` |
| L8 | Benchmark tim dengan arm kit dan tanpa kit, dinilai checker tersembunyi yang dihitung ulang di CI | 15 | 30 | `python3 bench/bench.py selftest`, lalu `python3 bench/bench.py score` |

Bobot berjumlah 100. Minimum adalah jumlah cek berstatus PASS atau FAIL yang harus dilaporkan. Cek INFO hanya pengamatan dan tidak masuk penyebut skor. Jika layer kurang dari minimum, scorecard menambah FAIL kritis agar job yang crash tidak tampak seperti tidak punya kegagalan.

L0 sampai L2, L6 dan L7 tidak butuh jaringan, sudo atau Claude Code. `tests/run.py` menerima `--only L1`, `--only L2`, `--only L6` atau `--only L7`; tanpa opsi itu ia menjalankan semua suite lokal yang didukung. Tes unit pemeriksa dapat dijalankan sekaligus dengan `python3 -m unittest discover -s tests/tools`.

## Cara menjalankan L8

L8 memakai checker pada salinan sementara, jadi hasil tersimpan tidak diubah oleh proses penilaian. Cek checker lebih dulu:

```bash
python3 bench/bench.py selftest
python3 bench/bench.py selftest --out /tmp/l8-selftest.json
```

`selftest` menguji referensi baik, referensi buruk dan folder kosong untuk setiap task yang memiliki checker. Untuk melihat semua opsi lokal, jalankan `python3 bench/bench.py --help` dan `python3 bench/bench.py selftest --help`.

Penilaian run yang sudah dikumpulkan dijalankan dengan `score`. Run dapat dipilih memakai `--run ID`; tanpa itu, perintah memakai penanda `LATEST` di folder hasil. Contoh bentuk perintah lengkap:

```bash
python3 bench/bench.py score --run ID --selftest /tmp/l8-selftest.json \
  --out /tmp/l8.json --summary /tmp/l8.md
```

`--record` menyimpan angka hasil checker kembali ke manifest run. Baca `python3 bench/bench.py score --help` sebelum menjalankan karena `--tasks`, `--results` dan `--lib` adalah opsi global yang diletakkan sebelum subcommand. Aturan benchmark ada di `bench/RULES.md`; laporan hasil yang belum dibuat akan didokumentasikan di `docs/BENCHMARK.md`, `bench/ERRATA.md` dan `bench/README.md`.

## Cara skor dihitung

Skor = jumlah bobot x PASS / (PASS + FAIL) per lapis. Baris INFO tidak dihitung. READY membutuhkan skor minimal 98, tidak ada FAIL kritis dan setiap lapis melaporkan sekurang-kurangnya minimum cek di tabel.

## Yang tidak dibuktikan tiap lapis

- **L0** hanya memeriksa bentuk dan hubungan berkas yang dapat dilihat lint; ia tidak membuktikan perilaku runtime, kualitas keluaran atau keselamatan mesin.
- **L1** menguji keputusan guard pada fixture dan payload yang dirancang; ia tidak melihat isi skrip atau one-liner interpreter dan bukan pengganti sandbox OS.
- **L2** memakai tool tiruan dan mode offline; ia tidak membuktikan instalasi pada host nyata, jaringan, sudo atau versi paket distro.
- **L3** menguji instalasi pada runner dan container yang dipilih CI; ia tidak membuktikan laptop pemilik atau semua distro dan konfigurasi host.
- **L4** menguji add-on dan MCP di lingkungan CI yang tersedia; ia tidak membuktikan setiap provider, kredensial, versi layanan atau penggunaan produksi.
- **L5** memakai Claude Code dan model tiruan; ia tidak membuktikan mutu kode model asli, model lain, biaya, atau sesi nyata di harness selain Claude Code.
- **L6** juga memuat 43 tes `ees worker` terhadap remote git lokal dan agent tiruan; itu bukan bukti dengan GitHub asli, laptop atau coding agent asli.
- **L6** menguji pemeriksa dan alat deterministik pada fixture unit; ia tidak membuktikan bahwa DXF atau G-code aman untuk mesin, CAM tertentu atau benda kerja nyata.
- **L7** menguji berkas adapter, perintah hook dan operasi add/remove; ia tidak membuktikan sesi nyata pada Codex, Gemini CLI, Cursor, Copilot CLI atau OpenCode.
- **L8** adalah benchmark kecil dengan satu jalur kit dan satu jalur tanpa kit pada task yang tersedia; checker tersembunyi mengukur aturan yang ditulis, bukan mutu umum, statistik populasi, model lain atau pekerjaan dunia nyata.

## Status versi ini

Skor CI versi 2.0.0-rc.1 hanya yang tertulis di cabang `ci-evidence`. Skor 100.0, READY, yang lama hanya milik 1.0.0-rc.1. Sesi nyata di harness selain Claude Code, model gratis atau open source, pengujian di mesin nyata, pengujian di perangkat lunak CAM dan pengujian di laptop pemilik semuanya NOT_RUN.

## Job CI

Workflow CI mendefinisikan job `ingest`, `unit`, `live`, `container`, `addons`, `harness`, `bench` dan `score`. L3 sampai L5 dan L8 mengandalkan job CI; belum ada hasil versi 2 yang boleh disebut sebagai skor.

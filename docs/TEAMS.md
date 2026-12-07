# Enam team

EES membagi kerja menjadi enam team: build, design, research, content, office, dan cad. Tiap team punya satu start skill. `ees team` menampilkan semua team. `ees team <id>` menampilkan detail team. Skill `ees-start` membaca permintaan lalu merutekannya ke team yang sesuai.

## BUILD team

**Untuk apa:** Software dari ide sampai release yang dites, perubahan pada code yang ada, dan reverse engineering yang sah.

**Start skill:** `ees-start`

**Command yang dipakai:**

- `ees check secrets .` mencari string yang tampak seperti credential sebelum commit atau release.
- `ees binview unknown.bin` melakukan triage statis pada binary. File tidak dijalankan.
- `ees pack src/large.log` membuat outline singkat dengan nomor baris.
- `ees selftest` menjalankan fixture guard proyek.
- `ees doctor` memeriksa guardrail, hash hook, dan fixture guard.

**Gate:** Setiap acceptance criterion punya check yang PASS. Test berjalan green dalam sesi ini dan buktinya disimpan. Diff non-trivial direview dalam context baru. `ees check secrets .` tidak punya FAIL sebelum commit atau release. Reverse engineering punya scope dan rights lebih dulu, original tidak diubah, dan setiap claim terikat evidence.

**Batas:** Checker secrets mencari pola credential, bukan semua rahasia. `binview` hanya membaca struktur dan string statis. `pack` membuat ringkasan file, bukan pemahaman penuh codebase. Alat ini tidak bisa membuktikan test aplikasi, review fresh context, atau hak untuk memeriksa target.

## DESIGN team

**Untuk apa:** Web page, app screen, dashboard, dan diagram yang terbaca, deliberate, serta melewati accessibility checks.

**Start skill:** `ees-design`

**Command yang dipakai:**

- `ees check web index.html` memeriksa struktur, label, contrast, focus, motion, responsive hints, dan tanda generated page.
- `ees check diagram flow.svg --nodes A,B,C --edges A->B,B->C` memeriksa node, edge, overlap, text fit, dan arrow.

**Gate:** `ees check web <file>` tidak punya FAIL. `ees check diagram <file> --nodes ... --edges ...` tidak punya FAIL. Visual check dilaporkan sudah dilakukan atau NOT_RUN. Tidak boleh ada content yang diada-adakan, gap harus ditandai.

**Batas:** Web checker membaca HTML dan CSS secara statis. Ia tidak membuka page pada 360 atau 1280 px, tidak membuktikan browser behavior, dan tidak menggantikan visual check. Diagram checker bekerja dari geometry SVG yang bisa dibaca dan tag node atau edge, bukan makna diagram yang tidak ditulis di SVG.

## RESEARCH team

**Untuk apa:** Jawaban dari web, dokumen, atau codebase dengan setiap claim terikat source bertanggal, conflict ditampilkan, dan gap dinyatakan.

**Start skill:** `ees-research`

**Command yang dipakai:**

- `ees check cite research/report.md` memeriksa evidence ledger, citation, angka, dan Sources section.
- `ees pack research/source.txt` membuat outline file besar sebelum dibaca.

**Gate:** Setiap claim punya ledger row berisi source, date, dan quote. Conflict ditampilkan dengan dua nilai. Jawaban yang tidak ditemukan ditulis sebagai not found. `ees check cite <report>` tidak punya FAIL.

**Batas:** Citation checker memeriksa bentuk dan keterkaitan ID, bukan kebenaran isi source atau mutu riset. `ees pack` tidak memverifikasi claim. Checker tidak bisa membuktikan bahwa semua source yang relevan sudah ditemukan.

## CONTENT team

**Untuk apa:** File yang bisa dikirim, seperti Word, Excel, PowerPoint, PDF, dan copy yang tidak terasa seperti tulisan mesin.

**Start skill:** `ees-content`

**Command yang dipakai:**

- `ees check doc quote.docx` memeriksa struktur dokumen dan placeholder.
- `ees check prose copy.md --lang id` mencari pola machine-written pada copy bahasa Indonesia.

**Gate:** Setiap angka bisa ditelusuri ke facts table. Angka turunan memakai formula. `ees check doc <file.xlsx> --recalc` tidak punya FAIL. `ees check doc` untuk docx dan pptx tidak punya FAIL. Finding `ees check prose` ditulis ulang, bukan hanya diganti sinonim.

**Batas:** Doc checker memeriksa struktur OOXML, Markdown, PDF, formula, dan beberapa ukuran text. Ia tidak menilai apakah isi tepat untuk penerima atau apakah layout terlihat baik di semua renderer. Prose checker adalah heuristic, bukan detektor asal-usul tulisan. Recalculation bergantung pada LibreOffice bila tersedia.

## OFFICE team

**Untuk apa:** Continuity dan economy, yaitu memory proyek, status answer-first, handoff, dan digest file besar.

**Start skill:** `ees-office`

**Command yang dipakai:**

- `ees pack docs/large-report.md` membuat digest dengan nomor baris dan sinyal file besar.

**Gate:** `docs/STATE.md` current di akhir sesi. Handoff ada jika kerja belum selesai. Status sekitar 100 kata dan dimulai dengan verdict.

**Batas:** `ees pack` tidak mengetahui status manusia, keputusan yang tidak ditulis, atau apakah handoff sudah dijalankan. Continuity tetap bergantung pada file memory yang benar dan current.

## CAD team

**Untuk apa:** DXF cut-ready, review G-code, check STL, dan part dari dimensi untuk CNC router, laser, dan 3D printer.

**Start skill:** `ees-cad`

**Command yang dipakai:**

- `ees check dxf part.dxf --clean --bed 1300x2500` menjalankan mode cut-ready dengan bed nyata.
- `ees check gcode job.nc --bed 1300x2500 --safe-z 5 --max-depth 18` memeriksa path router.
- `ees check stl part.stl` memeriksa mesh, watertightness, winding, volume, dan ukuran.
- `ees cad writer --out tools/dxf_writer.py` menulis standalone DXF writer ke project.
- `ees cad init` menulis contoh profile machine ke `cad/machines.json`. Nilainya harus diganti dengan limit mesin sendiri.

**Gate:** `ees check dxf <file> --clean --bed ...` tidak punya FAIL. `ees check gcode <file> --bed ... --safe-z ... --max-depth ...` tidak punya FAIL. Report memuat nilai yang diukur kembali dari file tersimpan. Agent tidak mengirim apa pun ke machine.

**Batas:** DXF checker tidak membuka file di CAM. G-code checker hanya static check untuk three-axis router dan tidak menjalankan controller atau dry run machine. Ia tidak menilai tool compensation secara penuh, dialect controller yang tidak didukung, atau hasil potong. STL checker tidak menggantikan slicer dan printer test. Ukuran bed, material thickness, tool diameter, dan controller yang belum diketahui tidak boleh ditebak.

## Checker `ees check`

Ada sembilan kind. Semua adalah deterministic rules dan heuristics.

| Command | Opsi yang paling berguna |
|---|---|
| `ees check gcode` | `--bed WIDTHxHEIGHT`, `--safe-z`, `--max-depth`, `--max-feed`, `--max-plunge`, `--machine` |
| `ees check dxf` | `--clean`, `--bed WIDTHxHEIGHT`, `--machine`, `--tol`, `--min-seg`, `--layers`, `--allow` |
| `ees check stl` | `--min-size`, `--max-size` |
| `ees check web` | `--min-contrast`, `--max-fonts`, `--allow-external` |
| `ees check diagram` | `--nodes`, `--edges`, `--min-font` |
| `ees check doc` | `--recalc`, `--max-words`, `--min-font` |
| `ees check prose` | `--lang en|id`, `--strict` |
| `ees check cite` | `--sources`, `--per-number`, `--ledger`, `--today` |
| `ees check secrets` | `--exclude`, `--baseline` |

`ees check auto` memilih kind dari extension, misalnya `ees check auto file.html`. `ees check --list` menampilkan kind dan penjelasan. `ees pack <file-or-folder>` membuat outline. `ees binview <file>` melakukan static triage binary. `ees cad writer --out FILE` menulis writer DXF standalone. `ees cad init` membuat contoh `cad/machines.json`.

Setiap report berisi rows `PASS`, `FAIL`, `WARN`, dan `INFO`. `PASS` berarti rule itu lolos. `FAIL` harus diperbaiki sebelum dipakai. `WARN` harus diperbaiki atau dijelaskan. `INFO` adalah pengamatan dan tidak dihitung sebagai FAIL. Exit code 0 berarti tidak ada FAIL, exit code 1 berarti ada FAIL, atau `--strict` dipakai dan ada WARN. Exit code 2 berarti usage salah atau path tidak ada.

Batas utamanya tetap sama: checker hanya deterministic rules dan heuristics. `PASS` bukan bukti file pernah dites di CAM software atau di machine. G-code tidak pernah dikirim ke machine oleh agent. External kit di [teams/CATALOG.md](../teams/CATALOG.md) hanya reference dan tidak dipasang.

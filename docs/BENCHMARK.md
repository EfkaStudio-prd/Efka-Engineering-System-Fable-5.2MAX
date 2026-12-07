# Benchmark tim (layer L8)

Dokumen ini menjelaskan apa yang diukur benchmark, cara run dijalankan, hasil setiap run dan batas pembuktiannya. Aturan penilaian ada di [bench/RULES.md](../bench/RULES.md) dan tidak diubah sejak sebelum run pertama. Koreksi checker setelah run pertama dicatat di [bench/ERRATA.md](../bench/ERRATA.md). Perintahnya ada di [bench/README.md](../bench/README.md).

## Ringkasan

- Run yang dihitung layer L8: `2026-12-06-dev1` (label DEV). 27 dari 30 baris lolos. Tiga baris yang gagal: baris kit `b2-bomfix` (arm A 15 dari 18) dan kedua baris `k1-plate`, karena checker-nya tidak memberi hasil untuk output arm A.
- Cek tersembunyi yang lolos: arm A (dengan kit) 269 dari 297 (90.6%), arm B (tanpa kit) 269 dari 297 (90.6%), dengan `k1-plate` dihitung penuh (arm A 0 dari 19, arm B 2 dari 19). Tanpa tugas itu: arm A 269 dari 278, arm B 267 dari 278.
- Dengan layer lain sempurna, L8 boleh kehilangan paling banyak 4 dari 30 baris supaya skor total tetap minimal 98. Run ini memenuhi batas itu.
- Dengan solver ini kit tidak terbukti membuat hasil lebih baik atau lebih buruk: kedua arm sama (269 cek) bila `k1-plate` dihitung penuh, dan arm A lebih tinggi 2 cek dari 278 tanpa tugas itu, dengan satu run per tugas.
- Arm kit memakai 146 tool call, arm tanpa kit 113 (29% lebih banyak di arm kit).
- Solver adalah sub-agent ClickUp Brain di sandbox, bukan coding agent di dalam harness, dan nama modelnya tidak terlihat. Run dengan harness nyata, model lain, dan model gratis atau open source: NOT_RUN.
- SWE-bench tidak dijalankan: sandbox tidak punya internet, jadi dataset dan image-nya tidak tersedia. Statusnya NOT_RUN, dan benchmark ini bukan penggantinya.

## Yang diukur

15 tugas untuk enam tim. Setiap tugas punya bagian publik (`task.md` dan input) dan bagian tersembunyi (checker, kunci, satu solusi rujukan baik dan satu buruk).

- build: `b1-cutlist`, `b2-bomfix`, `r1-binfmt`, `r2-reimpl`
- design: `d1-landing`, `d2-diagram`
- research: `s1-corpus`, `s2-claims`
- content: `c1-quote`, `c2-deck`
- office: `o1-handoff`, `o2-logstatus`
- cad: `k1-plate`, `k2-dxfclean`, `k3-gcode`

Dua arm mengerjakan tugas yang sama. Arm A bekerja di folder yang sudah dipasangi kit (`ees init`), diminta mengikuti AGENTS.md dan skill tim, dan boleh memakai perintah `ees`. Arm B hanya mendapat tugasnya. Satu run per tugas dan arm.

Setiap tugas memberi dua baris: baris kit lolos bila arm A lolos minimal 90% cek tersembunyi; baris tidak lebih buruk lolos bila arm A paling banyak tertinggal satu cek dari arm B. Totalnya 30 baris. Lima baris integritas menjaga run: aturan tidak berubah, kedua arm lengkap, setiap checker lolos self test, hitung ulang memberi angka yang tercatat, dan checker sama dengan hash yang dibekukan saat run dibuka.

## Hasil run DEV `2026-12-06-dev1`

Kit 2.0.0-rc.1. Checker dibekukan sebelum run; hash-nya ada di manifest run dan di bench/ERRATA.md. Lima agent solver per arm, tiga tugas per agent. Arm A jalan lebih dulu; folder kerja, output tersimpan dan file sementaranya diarsipkan terenkripsi lalu dihapus sebelum folder arm B dibuat. Prompt solver tersimpan di `bench/results/2026-12-06-dev1/prompts/`.

| Tugas | Checker | Arm A (kit) | Arm B (tanpa kit) | kit minimal 90% | tidak lebih buruk |
|---|---|---|---|---|---|
| `b1-cutlist` | independen | 18/18 | 18/18 | PASS | PASS |
| `b2-bomfix` | independen | 15/18 | 15/18 | FAIL | PASS |
| `c1-quote` | independen | 23/23 | 23/23 | PASS | PASS |
| `c2-deck` | independen | 17/18 | 16/18 | PASS | PASS |
| `d1-landing` | modul kit | 21/21 | 19/21 | PASS | PASS |
| `d2-diagram` | modul kit | 16/16 | 15/16 | PASS | PASS |
| `k1-plate` | modul kit | 0/0 | 2/19 | FAIL | FAIL |
| `k2-dxfclean` | modul kit | 19/20 | 20/20 | PASS | PASS |
| `k3-gcode` | modul kit | 18/18 | 17/18 | PASS | PASS |
| `o1-handoff` | independen | 21/21 | 20/21 | PASS | PASS |
| `o2-logstatus` | independen | 21/22 | 22/22 | PASS | PASS |
| `r1-binfmt` | independen | 18/20 | 19/20 | PASS | PASS |
| `r2-reimpl` | independen | 16/16 | 16/16 | PASS | PASS |
| `s1-corpus` | independen | 22/23 | 23/23 | PASS | PASS |
| `s2-claims` | independen | 24/24 | 24/24 | PASS | PASS |
| semua 15, `k1-plate` dihitung penuh | | 269/297 (90.6%) | 269/297 (90.6%) | | |
| checker independen (10 tugas) | | 195/203 | 196/203 | | |
| checker yang memakai modul kit (5 tugas, `k1-plate` dihitung penuh) | | 74/94 | 73/94 | | |

Catatan `k1-plate`: checker tidak memberi hasil untuk output arm A (0/0), jadi kedua baris tugas itu gagal menurut aturan. Arm B lolos 2 dari 19 cek di tugas yang sama. Penyebabnya dicatat sebagai sengketa terbuka di bench/ERRATA.md. Checker tidak diubah setelah run dan run tetap dinilai apa adanya.

Dengan checker asli (sebelum errata) run yang sama memberi arm A 239 dan arm B 238 cek lolos, 21 dari 30 baris.

Cek yang gagal di arm A:
- `b2-bomfix`: `hidden_api_tests`, `rollup_parsing_rounding`, `locale`
- `c2-deck`: `word_limit`
- `k2-dxfclean`: `report_duplicates`
- `o2-logstatus`: `status_counts`
- `r1-binfmt`: `hidden.harc`, `docs.delta`
- `s1-corpus`: `number_citations`

Cek yang gagal di arm B:
- `b2-bomfix`: `hidden_api_tests`, `rollup_parsing_rounding`, `locale`
- `c2-deck`: `titles_nonempty`, `titles_unique`
- `d1-landing`: `contrast`, `media_alt`
- `d2-diagram`: `text_fit`
- `k1-plate`: `parse`, `units`, `layers`, `layer_counts`, `z_zero`, `no_bad_entities`, `no_degenerate`, `closed_outline`, `closed_pocket`, `bbox`, `circle_geometry`, `arc_radii`, `outline_perimeter`, `slot_geometry`, `slot_perimeters`, `pocket_geometry`, `pocket_bbox`
- `k3-gcode`: `review_lines`
- `o1-handoff`: `reversal_3`
- `r1-binfmt`: `docs.delta`

Tidak ada errata setelah run ini. Cek yang gagal di atas belum diaudit satu per satu. Bila ada yang diperdebatkan, itu dicatat di bagian Open disputes pada bench/ERRATA.md dan hanya berlaku untuk run berikutnya.

## Run pertama `2026-12-06-first` (FIRST)

- Hasil mentah dengan checker asli: 23 dari 30 baris, arm A 259/297, arm B 261/297.
- Audit setelah run menemukan banyak cek yang menguji konvensi yang tidak tertulis di teks tugas. Sebelas checker dikoreksi, setiap koreksi dinilai reviewer terpisah dalam tiga ronde, dan checker asli tetap disimpan. Rinciannya di bench/ERRATA.md.
- Dengan checker terkoreksi: 29 dari 30 baris, arm A 293/297, arm B 289/297. Angka ini tidak dipakai sebagai skor, karena koreksinya dibuat setelah hasil terlihat. Ini penyimpangan dari satu kalimat di bench/RULES.md dan dicatat terbuka di errata.
- Tool call: arm kit 157, arm tanpa kit 126.
- Setelah run ini kit diubah berdasarkan temuannya (mode sumber dan per angka pada `ees check cite`, aturan menguji input tetangga setelah memperbaiki parser, aturan tidak diam-diam menggeser koordinat). Karena itu run berikutnya berlabel DEV.

## Batas pembuktian

- Satu model solver, satu run per tugas dan arm. Selisih kecil antar arm tidak berarti apa-apa secara statistik.
- Tugas, checker, kit, reviewer dan solver berasal dari sistem yang sama. Tidak ada pihak luar yang menulis tugas atau memeriksa checker.
- Checker dikoreksi setelah hasil run pertama dari kedua arm terlihat, dan kit diperbaiki dengan melihat tugas yang sama. Run DEV memakai solver baru dan checker beku, tetapi bukan uji buta bagi penulis kit.
- Lima checker (`d1-landing`, `d2-diagram`, `k1-plate`, `k2-dxfclean`, `k3-gcode`) memakai modul kit yang sama dengan alat yang boleh dipakai arm A. Karena itu dilaporkan sebagai kelompok terpisah.
- Prompt solver run pertama tidak tersimpan. Prompt run DEV ditulis ulang dari deskripsinya.
- Material tersembunyi berada di sandbox yang sama dalam arsip terenkripsi selama solver bekerja. Itu kerapian, bukan batas keamanan.
- Tidak ada coding agent harness di dalam benchmark ini. Apakah skill terbaca dan guard bekerja di sesi nyata diuji layer lain (L5 untuk Claude Code dengan model tiruan) atau masih NOT_RUN (harness lain).
- File DXF dan G-code hanya diperiksa program. Belum ada yang dibuka di Aspire atau dijalankan di mesin (gate A9, NOT_RUN).

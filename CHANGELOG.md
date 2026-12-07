# Changelog

## 2.0.0-rc.1 (2026-12-06)

### Added
- `ees worker`: worker antrean git untuk menerima job dari orchestrator (43 unit test dengan remote lokal dan agent tiruan; laptop dan GitHub asli NOT_RUN).
- Benchmark: run FIRST dan run DEV tersimpan di `bench/results/`, errata checker di `bench/ERRATA.md`, penjelasan di `docs/BENCHMARK.md`.
- Enam tim: BUILD, DESIGN, RESEARCH, CONTENT, OFFICE dan CAD. Lima skill start baru (`ees-design`, `ees-research`, `ees-content`, `ees-office`, `ees-cad`) dirutekan dari `ees-start`; kit eksternal di `teams/CATALOG.md` hanya referensi dan tidak dipasang.
- Alat tim Python standard library di `lib/eesx`, lewat CLI `ees`: pemeriksa `gcode`, `dxf`, `stl`, `web`, `diagram`, `doc`, `prose`, `cite`, `secrets` dan `auto`; juga `ees pack`, `ees binview`, `ees cad writer`, `ees cad init`, `ees team` dan `ees harness`.
- Adapter harness untuk Cursor, Copilot CLI, OpenCode, Codex CLI, Gemini CLI dan target generic agents. `ees harness add` mencatat file yang dibuat supaya bisa dibalik dengan `remove`; `install.sh` menerima `--harness`.
- Scorecard L0 sampai L8, tes layer L6 dan L7, serta benchmark tim L8 dengan checker tersembunyi untuk lengan kit dan tanpa kit.

### Changed
- Guard kini mode `auto` dan memahami payload hook Claude Code, Codex CLI, Gemini CLI, Cursor dan GitHub Copilot CLI. Input yang tidak terbaca atau error internal diblokir.
- `ees-start` sekarang memilih tim dan skill start yang sesuai; `ees-cad` menolak koordinat yang diam-diam di-clamp.
- Setelah benchmark pertama, `ees check cite` mendapat `--sources` dan `--per-number`. Parser yang diperbaiki wajib diuji pada input tetangga di `ees-diagnose`, `ees-build` dan `verify`.

### Not yet done or NOT_RUN
- Adapter OpenCode belum bekerja dengan OpenCode 1.19.6 dari npm: config buatannya ditolak. Lihat docs/HARNESSES.md.
- Skor CI versi ini hanya yang tertulis di cabang `ci-evidence`. Skor 100.0, READY, yang lama adalah milik 1.0.0-rc.1 saja.
- Sesi nyata di harness selain Claude Code, model gratis atau open source, dan semua gate adopsi A1 sampai A10 masih NOT_RUN. Belum ada pengujian di mesin nyata, perangkat lunak CAM atau laptop pemilik.
- Pin npm di `addons/pins.env` belum diverifikasi terhadap registry npm; job CI `harness` akan mencetak pin tersebut.

## 1.0.0-rc.1 (2026-12-02)
- Kit pertama: installer satu perintah, CLI `ees`, guard hook Python fail closed, settings sandbox ketat, 18 skill, 4 subagent, 8 add-on.
- CI run pertama (commit 00f21e1) menemukan: doctor menganggap folder home sebagai proyek sehingga installer selalu berakhir rc 3, uninstall bisa menghapus `.gitignore` atau `.mcp.json` milik user, add-on browser, dotnet dan native gagal di container bersih, dan skrip skor crash. Semua diperbaiki; tes regresinya ada di `tests/l2_extra.py` dan di smoke add-on CI.
- Nama penanda sandbox (`.bashrc`, `.gitconfig` dan sejenisnya) masuk `.gitignore` kit, dan `.mcp.json` kosong ikut dipasang, supaya `git add -A` jalan di dalam sandbox.
- Checksum SHA-256 untuk Kaitai, JADX dan Ghidra dipin dan dipaksakan.
- Skor dan bukti tiap run ada di branch `ci-evidence`. Gate adopsi A1 sampai A6 (mesin kamu, model asli, pilot) tetap NOT_RUN.

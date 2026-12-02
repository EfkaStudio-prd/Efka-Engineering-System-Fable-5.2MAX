# Changelog

## 1.0.0-rc.1 (2026-12-02)
- Kit pertama: installer satu perintah, CLI `ees`, guard hook Python fail closed, settings sandbox ketat, 18 skill, 4 subagent, 8 add-on.
- CI run pertama (commit 00f21e1) menemukan: doctor menganggap folder home sebagai proyek sehingga installer selalu berakhir rc 3, uninstall bisa menghapus `.gitignore` atau `.mcp.json` milik user, add-on browser, dotnet dan native gagal di container bersih, dan skrip skor crash. Semua diperbaiki; tes regresinya ada di `tests/l2_extra.py` dan di smoke add-on CI.
- Nama penanda sandbox (`.bashrc`, `.gitconfig` dan sejenisnya) masuk `.gitignore` kit, dan `.mcp.json` kosong ikut dipasang, supaya `git add -A` jalan di dalam sandbox.
- Checksum SHA-256 untuk Kaitai, JADX dan Ghidra dipin dan dipaksakan.
- Skor dan bukti tiap run ada di branch `ci-evidence`. Gate adopsi A1 sampai A6 (mesin kamu, model asli, pilot) tetap NOT_RUN.

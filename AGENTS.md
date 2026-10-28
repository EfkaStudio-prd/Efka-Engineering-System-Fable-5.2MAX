# AGENTS.md — Efka Engineering System (hub)

Aturan untuk agen AI yang mengubah hub ini. Hub **bukan** proyek aplikasi: ia menyimpan status,
konvensi, dan tooling untuk seluruh mesin.

## 1. Sebelum mengubah apa pun

1. Jalankan gate: `powershell -ExecutionPolicy Bypass -File .\scripts\verify-all.ps1`
   (`-SkipWsl` kalau tidak ingin membangunkan WSL). Catat FAIL/WARN yang ada **sebelum** kamu
   menyentuh sesuatu, supaya regresi bisa dibedakan dari kondisi awal.
2. Baca `docs\05-roadmap.md` — pekerjaan yang "butuh persetujuan" tidak boleh dieksekusi sendiri.

## 2. Aturan isi dokumen

- `docs\01-inventory.md` = fakta versi/status. Perbarui **hanya** dengan keluaran perintah nyata.
- `docs\02-skills-plugins.md` = katalog + cara pakai + cara hapus.
- `docs\03-mcp.md` = konfigurasi MCP; jangan pernah menyalin token/API key ke dokumen.
- `docs\04-memory-knowledge.md` = aturan memori. Satu topik satu memori; update > duplikat.
- `docs\05-roadmap.md` = rencana; catat eksekusi di bagian akhir, jangan hapus riwayat.
- `docs\06-foundations.md` = enam pilar pondasi + daftar kekurangan yang jujur (jangan dihapus
  supaya kelihatan "hijau").
- README = indeks; kalau menambah file baru di `scripts\`, daftarkan di tabel §1.

## 3. Aturan skrip

- Semua skrip **read-only** kecuali dinyatakan lain; mutasi harus punya `-DryRun` atau backup.
- Bahasa: kode & komentar Inggris; dokumen Indonesia. Konsisten dengan isi repo ini.
- Setiap skrip baru wajib: exit code bermakna (0 = OK, 1 = perlu tindakan), dan dipanggil dari
  `verify-all.ps1` kalau ia memeriksa invarian.
- Jangan menambah dependensi jaringan (unduh paket, `npx …`, `winget …`) tanpa persetujuan user.

## 4. Invarian

- Satu sumber kebenaran: dokumen status hanya di hub ini, tidak dicerminkan ke repo lain.
- Rahasia (token, API key, isi volume 9Router) tidak pernah masuk dokumen, commit, atau log.
- `.githooks\pre-commit` + `core.hooksPath` adalah penjaga rahasia; jangan dilepas.
- Commit kecil & bermakna; tag `baseline-YYYYMMDD` setiap kondisi terbukti sehat.

## 5. Setelah mengubah

```powershell
git add -A; git commit -m "<scope>: <what changed>"
powershell -ExecutionPolicy Bypass -File .\scripts\verify-all.ps1
```

Gate harus kembali hijau (FAIL=0) sebelum pekerjaan dianggap selesai. Kalau ada WARN baru,
jelaskan di laporan mengapa aman atau apa rencananya.

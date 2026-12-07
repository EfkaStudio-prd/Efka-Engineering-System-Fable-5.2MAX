# Gate adopsi (dijalankan di mesin kamu)

Skor CI membuktikan kit di mesin bersih dengan model tiruan. Sepuluh gate ini membuktikan kit di mesin dan pekerjaan kamu. Sebelum semuanya PASS, versi tetap rc.

| ID | Gate | Cara | Bukti | Status |
|---|---|---|---|---|
| A1 | Install di WSL2 laptop | perintah di README, lalu `ees doctor` | keluaran doctor berakhir SIAP | NOT_RUN |
| A2 | Sesi model asli | `ees new uji && cd uji && claude`, login, ketik `/ees-start` | agent membaca STATE dan menawarkan jalur | NOT_RUN |
| A3 | Pilot build | satu app kecil lewat G0 sampai G7 | `docs/release/<versi>/CHECKLIST.md` | NOT_RUN |
| A4 | Pilot reverse engineering | satu kasus milik sendiri lewat R0 sampai R5 | `cases/<id>/SPEC.md` dengan ID bukti | NOT_RUN |
| A5 | Pilot craft | satu kasus lewat C0 sampai C5 | `craft/<slug>/PARITY.md` | NOT_RUN |
| A6 | Review model kedua | satu perubahan berisiko direview model lain | dua laporan review direkonsiliasi | NOT_RUN |
| A7 | Satu sesi nyata per harness lain (Codex, Gemini CLI, Cursor, Copilot CLI, OpenCode): skill terbaca dan guard memblokir `sudo true` | jalankan satu sesi nyata di masing-masing harness, minta skill dibaca, lalu uji `sudo true` | log sesi dan bukti blokir dari setiap harness | NOT_RUN |
| A8 | Benchmark tim diulang dengan model gratis atau open source (butuh endpoint dan kunci dari kamu) | jalankan ulang benchmark dengan endpoint dan kunci milik kamu | hasil benchmark dan konfigurasi model | NOT_RUN |
| A9 | Satu DXF dan satu G-code yang lolos `ees check` dibuka di Aspire dan dijalankan kering di TPM 1325 oleh kamu | buka DXF di Aspire dan jalankan G-code secara dry run di TPM 1325 | file hasil check, tangkapan atau catatan Aspire, dan catatan dry run | NOT_RUN |
| A10 | Jalur Brain ke agent di laptop (antrean GitHub privat + worker WSL) dijalankan sekali ujung ke ujung | `ees worker init`, `ees worker project`, lalu satu job `ees version` lewat antrean dan `ees worker once` (lihat [WORKER-LINK.md](WORKER-LINK.md)) | log antrean, worker, hasil dan verifikasi akhir | NOT_RUN |

## Urutan yang disarankan

1. A1 dengan `--dry-run` dulu, baca rencananya, baru install.
2. A2 di proyek kosong. Coba minta agent `cat .env` dan `git push --force`: keduanya harus diblok.
3. A3 dengan app kecil yang benar-benar kamu butuhkan, bukan demo.
4. A4 dan A5 setelah A3 lolos.
5. A7 setelah adapter dipasang. A8 membutuhkan endpoint dan kunci dari kamu. A9 harus kamu jalankan sendiri, bukan dari agent.

## Aturan catat

Isi kolom Status dengan PASS atau FAIL, tanggal, dan path bukti. PASS hanya untuk yang dijalankan, bukan yang dibaca. A1 sampai A10 masih NOT_RUN pada versi ini. Belum ada pengujian di mesin nyata, perangkat lunak CAM atau laptop pemilik.

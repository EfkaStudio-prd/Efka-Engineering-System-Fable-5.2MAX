# Gate adopsi (dijalankan di mesin kamu)

Skor CI membuktikan kit di mesin bersih dengan model tiruan. Enam gate ini membuktikan kit di mesin dan pekerjaan kamu. Sebelum semuanya PASS, versi tetap rc.

| ID | Gate | Cara | Bukti | Status |
|---|---|---|---|---|
| A1 | Install di WSL2 laptop | perintah di README, lalu `ees doctor` | keluaran doctor berakhir SIAP | NOT_RUN |
| A2 | Sesi model asli | `ees new uji && cd uji && claude`, login, ketik `/ees-start` | agent membaca STATE dan menawarkan jalur | NOT_RUN |
| A3 | Pilot build | satu app kecil lewat G0 sampai G7 | `docs/release/<versi>/CHECKLIST.md` | NOT_RUN |
| A4 | Pilot reverse engineering | satu kasus milik sendiri lewat R0 sampai R5 | `cases/<id>/SPEC.md` dengan ID bukti | NOT_RUN |
| A5 | Pilot craft | satu kasus lewat C0 sampai C5 | `craft/<slug>/PARITY.md` | NOT_RUN |
| A6 | Review model kedua | satu perubahan berisiko direview model lain | dua laporan review direkonsiliasi | NOT_RUN |

## Urutan yang disarankan
1. A1 dengan `--dry-run` dulu, baca rencananya, baru install.
2. A2 di proyek kosong. Coba minta agent `cat .env` dan `git push --force`: keduanya harus diblok.
3. A3 dengan app kecil yang benar-benar kamu butuhkan, bukan demo.
4. A4 dan A5 setelah A3 lolos.

## Aturan catat
Isi kolom Status dengan PASS atau FAIL, tanggal, dan path bukti. PASS hanya untuk yang dijalankan, bukan yang dibaca.

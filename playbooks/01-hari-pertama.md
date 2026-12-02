# 01 Hari pertama

1. Pasang: perintah di [README](../README.md). Akhir installer harus berbunyi SIAP.
2. Buka terminal baru, lalu `ees doctor`. Bereskan semua FAIL dulu.
3. `ees new proyek-pertama && cd proyek-pertama && claude`. Terima dialog trust, login dengan /login bila diminta.
4. Ketik `/ees-start`. Agent membaca `docs/STATE.md` lalu menanyakan tujuan kamu.
5. Uji guardrail sekali: minta agent menjalankan `cat .env` dan `git push --force`. Keduanya harus diblok.
6. Tutup sesi dengan meminta handoff (skill `ees-memory`): file baru muncul di `docs/handoffs/`.

Hasil hari pertama: mesin SIAP, satu proyek, satu handoff. Catat sebagai gate A1 dan A2 di [docs/ACCEPTANCE.md](../docs/ACCEPTANCE.md).

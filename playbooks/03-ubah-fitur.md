# 03 Ubah atau tambah fitur

1. `/ees-start tambah <fitur>`. Agent membuat brief pendek (`ees-intake`) lalu spec (`ees-spec`).
2. Setujui acceptance criteria. Tugas kecil tetap punya artefak kecil, bukan nol artefak.
3. `ees-plan` memetakan AC ke slice. `ees-build` mengerjakan satu slice di branch sendiri.
4. `verify` wajib hijau sebelum commit. `ees-review` untuk diff yang tidak sepele.
5. Kamu yang `git push` dari terminal sendiri.

Perubahan berisiko (auth, uang, migrasi, hapus file, keluaran mesin seperti G-code): minta juga review `ees-security` dan, bila ada, model kedua.

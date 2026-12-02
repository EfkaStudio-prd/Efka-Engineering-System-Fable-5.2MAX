# 05 Reverse engineering (R0 sampai R8)

Syarat: `ees add re` sudah terpasang (profil std sudah termasuk). Mulai sesi dengan `ees re`.

| Gate | Skill | Artefak di `cases/<id>/` |
|---|---|---|
| R0, R1 | `ees-re-intake` | `SCOPE.md` disetujui, `FIXITY.md` |
| R2, R3 | `ees-re-triage` | `EVIDENCE.md`, `HYPOTHESES.md` |
| R4, R5 | `ees-re-spec` | `SPEC.md`, fixture dengan hash |
| R6 sampai R8 | `/ees-re-rebuild` (kamu yang ketik) | rebuild bersih, `DIFF.md` |

Aturan: kamu yang menyalin target ke `original/` (agent tidak bisa menulis di sana). Statis dulu. Menjalankan target butuh izin tiap kali dan VM terisolasi. Setiap klaim punya ID bukti atau label ASSUMPTION. Untuk keluaran CNC: tidak ada G-code ke mesin sebelum dry-run kamu tanda tangani.

# 02 Bangun app dari ide (G0 sampai G8)

| Gate | Skill | Kamu memutuskan | Artefak |
|---|---|---|---|
| G0 | `ees-intake` | jawaban interview, "OK brief" | `docs/specs/<slug>/brief.md` |
| G1 | `ees-spec` | setujui acceptance criteria | `spec.md` dengan APPROVED |
| G2 | `ees-plan` | stack dan ADR | `design.md`, `tasks.md` |
| G3, G4 | `ees-build` | izin install dan push | commit per slice |
| G5 | `verify` | tidak ada | `docs/evidence/<slug>/verify-*.md` |
| G6 | `ees-review` | terima atau tolak temuan | `review-*.md` |
| G7 | `/ees-ship` (kamu yang ketik) | GO atau NO-GO | `docs/release/<versi>/CHECKLIST.md` |
| G8 | `ees-memory` | tidak ada | handoff |

Aturan: tidak ada kode sebelum G1 disetujui. Satu slice satu waktu, tes dulu. Stuck dua kali pada error yang sama: pakai `ees-diagnose`.

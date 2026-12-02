# Pengujian dan skor

## Lapis uji
| Lapis | Yang diuji | Bobot | Di mana jalan |
|---|---|---|---|
| L0 | lint statis: JSON, shell, Python, frontmatter skill, rujukan silang, pin versi | 10 | `python3 tools/lint_kit.py` |
| L1 | guard hook: fixture perintah dan file, exit code, fail closed, memori sesi | 15 | `python3 tests/run.py --only L1` |
| L2 | CLI `ees` dan installer, offline dengan tool tiruan | 15 | `python3 tests/run.py --only L2` |
| L3 | instalasi nyata di mesin bersih (runner Ubuntu dan container 22.04, 24.04) | 20 | CI |
| L4 | add-on dan MCP: REA, browser, .NET, Kaitai, Android, Ghidra, gh | 10 | CI |
| L5 | Claude Code CLI asli + model tiruan: hook, izin, sandbox, skill, subagent, memori | 30 | CI |

L0 sampai L2 tidak butuh jaringan, sudo atau Claude Code. Jalankan sebelum mengubah kit.

## Cara skor dihitung
Skor = jumlah bobot x PASS / (PASS + FAIL) per lapis. Baris INFO adalah pengamatan dan tidak dihitung. SIAP butuh skor minimal 98, nol FAIL kritis, dan tiap lapis melapor jumlah cek minimum (supaya job yang crash tidak terlihat seperti tanpa gagal).

## Yang TIDAK diukur skor
- Mutu kode yang ditulis model asli. L5 memakai model tiruan (`tools/mockapi.py`) supaya hasil pasti dan tanpa biaya.
- Laptop kamu. Fixture dan CI bukan bukti host kamu. Itu gate adopsi A1 sampai A6 di [ACCEPTANCE.md](ACCEPTANCE.md).

## Bukti
Setiap run CI menulis ke branch `ci-evidence`: `latest/<job>/` dan `runs/<sha7>/<job>/`. Skor ada di `latest/score/SCORECARD.md` dan `scorecard.json`. Ringkasan sesi CLI asli ada di `latest/live/harness/<skenario>/summary.txt`.

## Job CI
`unit` (Ubuntu 24.04 dan 22.04), `live` (install nyata + harness CLI asli + MCP dalam sesi), `container` (perintah README di container kosong), `addons` (profil max + native), `score`.

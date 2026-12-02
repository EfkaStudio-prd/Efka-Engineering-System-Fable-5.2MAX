# Efka Engineering System Fable 5.2 MAX

Versi 1.0.0-rc.1. Skor uji terbaru ada di branch `ci-evidence`, file `latest/score/SCORECARD.md`. Gate adopsi di mesin kamu (model asli, pilot) masih NOT_RUN sampai kamu jalankan sendiri, lihat [docs/ACCEPTANCE.md](docs/ACCEPTANCE.md).

## Apa ini
Satu perintah install, lalu Claude Code kamu jadi sistem engineering siap produksi dengan tiga jalur kerja:
- **Software engineering**: dari ide sampai app siap pakai (gate G0 sampai G8).
- **Reverse engineering**: bedah software, format file, protokol, firmware secara sah dan berbasis bukti (R0 sampai R8).
- **Craft anything**: membuat versi sendiri dari sesuatu yang sudah ada tanpa menyalin (C0 sampai C5).

## Untuk siapa
Pemula vibe coding yang tidak mau pusing menyiapkan sandbox, guardrail, skill, memori dan add-on dari nol. Cukup salin perintah instalasi.

## Pasang (Ubuntu 22.04 atau 24.04, termasuk WSL2)
```bash
sudo apt-get update && sudo apt-get install -y git && git clone https://github.com/EfkaStudio-prd/Efka-Engineering-System-Fable-5.2MAX.git ~/.ees/src && bash ~/.ees/src/install.sh
```
Repo ini privat, jadi `git clone` minta login GitHub (lihat [docs/WINDOWS-WSL2.md](docs/WINDOWS-WSL2.md)). Jangan pakai sudo untuk `install.sh`; skrip minta sudo sendiri saat perlu.

| Profil | Isi | Perintah |
|---|---|---|
| min | inti saja | `bash ~/.ees/src/install.sh --profile min` |
| std (default) | inti + Node ruang user + REA | `bash ~/.ees/src/install.sh` |
| max | std + browser, dotnet, kaitai, android, gh | `bash ~/.ees/src/install.sh --profile max` |

Lihat rencana tanpa mengubah apa pun: `bash ~/.ees/src/install.sh --dry-run`. Ghidra hanya lewat `--with native` (unduhan besar).

## Pakai
```bash
ees new proyek-pertama && cd proyek-pertama && claude
```
Di dalam Claude Code ketik `/ees-start`. Teks pembuka siap tempel ada di [prompts/FIRST_RUN.md](prompts/FIRST_RUN.md).

| Perintah | Guna |
|---|---|
| `ees new <nama>` | proyek baru yang sudah dipasangi kit |
| `ees init` | pasang kit ke folder yang sudah ada (file kamu tidak ditimpa) |
| `ees doctor` | cek mesin dan proyek, dengan cara memperbaiki |
| `ees selftest` | uji guard hook proyek dengan semua fixture |
| `ees add <nama>` | pasang add-on (`ees add --list`) |
| `ees re` | sesi Claude Code dengan MCP reverse engineering (REA) |
| `ees update`, `ees uninstall --yes` | segarkan atau lepas kit dari proyek |

## Isi repo
- `install.sh`, `lib/`: installer dan pemeriksa mesin.
- `bin/ees`: CLI.
- `kit/`: yang masuk ke tiap proyek. 18 skill, 4 subagent, 4 rules, guard hook fail closed, settings sandbox ketat, template memori dan bukti.
- `addons/`: add-on opsional dengan versi dipin.
- `tests/`, `tools/`: uji L0 sampai L5 dan scorecard.
- `playbooks/`: panduan langkah demi langkah.

## Dokumen
[Arsitektur](docs/ARCHITECTURE.md), [Keamanan](docs/SECURITY.md), [Pengujian dan skor](docs/TESTING.md), [Pilihan stack](docs/STACK.md), [Masalah umum](docs/TROUBLESHOOTING.md), [Gate adopsi](docs/ACCEPTANCE.md), [Windows + WSL2](docs/WINDOWS-WSL2.md).

Playbook: [01 hari pertama](playbooks/01-hari-pertama.md), [02 bangun app](playbooks/02-bangun-app.md), [03 ubah fitur](playbooks/03-ubah-fitur.md), [04 bedah codebase](playbooks/04-bedah-codebase.md), [05 reverse engineering](playbooks/05-reverse-engineering.md), [06 craft](playbooks/06-craft.md), [07 debug dan rilis](playbooks/07-debug-dan-rilis.md).

## Batas yang perlu kamu tahu
- Skor mengukur kit di mesin CI bersih dengan model tiruan. Itu bukan bukti di laptop kamu dan bukan ukuran mutu kode yang ditulis model.
- Agent tidak bisa `git push`: kredensial disembunyikan dari sandbox. Kamu yang push dari terminal sendiri.
- Hanya untuk kerja yang sah: software milik sendiri atau yang boleh kamu periksa. Tidak untuk membobol DRM, lisensi, login atau kontrol akses.

# Masalah umum

Mulai dari `ees doctor`. Setiap baris FAIL dan WARN punya baris `perbaiki:`.

| Gejala | Sebab | Perbaikan |
|---|---|---|
| `git clone` minta user dan password | repo privat | login GitHub: lihat [WINDOWS-WSL2.md](WINDOWS-WSL2.md) bagian login |
| installer berhenti: jangan jalankan sebagai root | dijalankan dengan sudo | ulangi tanpa sudo, sebagai user biasa |
| `ees: command not found` atau `claude: command not found` | PATH belum dimuat | buka terminal baru, atau `export PATH="$HOME/.local/bin:$PATH"` |
| doctor: sandbox bubblewrap FAIL di Ubuntu 24.04 | AppArmor membatasi user namespace | `bash ~/.ees/src/install.sh --fix-sandbox` |
| doctor: sandbox FAIL di dalam container | container tanpa izin user namespace | jalankan di WSL2 atau mesin biasa |
| Claude Code menolak start di proyek | sandbox tidak tersedia dan `failIfUnavailable` aktif | perbaiki sandbox dulu; jangan matikan setting itu |
| sesi dibuka dengan GUARDRAIL WARNING | setting atau hook berubah | `ees init --force`, lalu `ees doctor` |
| doctor: file hook berbeda dari kit | hook diedit | periksa, atau pulihkan dengan `ees init --force` |
| ada file `.ees-new` | file kamu berbeda dari versi kit | gabungkan manual, lalu hapus `.ees-new` |
| "EES guard blocked this" | perintah masuk daftar blok | jalankan sendiri di terminal bila memang perlu; jangan minta agent mencari jalan lain |
| agent melihat `.bashrc`, `.gitconfig` dan sejenisnya di folder proyek | penanda sandbox, bukan file asli | abaikan; sudah masuk `.gitignore` kit |
| `git push` dari agent gagal | kredensial disembunyikan dari sandbox (sengaja) | push dari terminal kamu |
| `ees re` gagal: Node di luar rentang | REA butuh Node 22.23.4+, 24.22.1+ atau 26.12.1+ | `ees add node` |
| add-on gagal | jaringan atau paket | lihat log di `~/.ees/logs/`, ulangi `ees add <nama>` |
| proyek di `/mnt/c` lambat | filesystem Windows | pindahkan ke `~/` di dalam WSL |

## Lepas
- Dari satu proyek: `ees uninstall --yes` (file yang kamu ubah dibiarkan, setting asli dipulihkan dari cadangan).
- Dari mesin: `bash ~/.ees/src/install.sh --uninstall` (Claude Code, paket apt dan proyek tidak disentuh).

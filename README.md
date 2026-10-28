# Efka Engineering System

Pusat kendali (control plane) untuk sistem engineering di laptop ini. Folder ini **bukan
proyek aplikasi**, melainkan tempat berkumpulnya: kondisi nyata mesin, konvensi kerja agen
AI, skrip operasional, dan rencana peningkatan.

- Lokasi kanonis: `C:\Efka Engineering System\`
- Dibuat: 28 Oktober 2026, saat audit "upgrade sistem engineering global"
- Pemilik: Efka (host `PONGO`, Windows 25H2, 15,7 GB RAM)

> Aturan paling penting: **satu salinan saja**. Jangan menyalin isi folder ini ke tempat
> lain. Kalau perlu mengubah isinya, buka folder ini sebagai workspace di Qoder
> (`File > Add Folder to Workspace`), supaya editor dan tool dapat menulis di sini tanpa
> harus lewat shell. Pelajaran pin-image yang bocor kembar kemarin persis karena ada dua salinan.

---

## 1. Isi folder

| Path | Fungsi | Cara pakai |
|---|---|---|
| `README.md` | indeks + aturan main | mulai dari sini |
| `docs/01-inventory.md` | snapshot fakta mesin (toolchain, plugin, skill, MCP, WSL) per 28 Okt 2026 | baca sebelum memutuskan upgrade |
| `docs/02-skills-plugins.md` | katalog skill/plugin yang terpasang + cara menambah yang baru | `Settings > Plugins` |
| `docs/03-mcp.md` | kondisi MCP, verifikasi, dan cara menambah server | cek sebelum menambah integrasi |
| `docs/04-memory-knowledge.md` | aturan memori & knowledge base agen AI | dibaca tiap kali mau mencatat "kenangan" |
| `docs/05-roadmap.md` | rencana peningkatan bertingkat + keputusan yang butuh persetujuan | eksekusi urut P0 → P1 → P2 |
| `docs/06-foundations.md` | enam pilar pondasi produksi + daftar kekurangan yang jujur | baca setelah mengubah apa pun |
| `docs/07-toolchain.md` | katalog tool: fungsi, upgrade, uninstall, dan yang sengaja tidak dipasang | saat menambah/mencabut tool |
| `scripts/system-doctor.ps1` | pemeriksa kesiapan **lingkungan**, read-only, exit code 1 kalau ada FAIL | lihat §3 |
| `scripts/verify-all.ps1` | **gerbang produksi**: doctor + secrets + drift + gateway + repos, menulis log | §3 |
| `scripts/scan-secrets.ps1` | pemindai kredensial ber-keyakinan tinggi (nama file + isi) | dipanggil `verify-all` |
| `scripts/New-EfkaProject.ps1` | scaffold proyek baru sesuai baseline (git, AGENTS.md, check.ps1) | `docs/06-foundations.md` §6 |
| `logs/` | riwayat `verify-<timestamp>.json` dan `.txt` (di-ignore git) | §3 |
| `templates/AGENTS.project.md` | kerangka `AGENTS.md` untuk proyek baru | salin ke proyek baru, isi bagian wajib |

---

## 2. Komponen yang sudah aktif (ringkas)

| Lapisan | Status | Detail |
|---|---|---|
| Toolchain Windows | ✅ | git 2.55, node 24.19, npm 11.17, python 3.13, uv 0.12.18, **pwsh 7.6.9**, **jq 1.8.2**, gh, rg, dotnet, Java 11 JRE |
| Runtime Linux | ✅ | WSL2 (Ubuntu-24.04), podman 4.9.3 rootless, node 22.23, python 3.12 |
| Qoder plugins | ✅ 5 | better-harness 0.2.9, computer-use 1.0.1, qoder-create-plugin 0.1.0, security-scan 0.9.4, qoder-context 1.0.61 |
| Skills | ✅ 12 sumber | 5 dari `~/.agents/skills`, 7 dari plugin, + built-in IDE |
| Skills custom (user-level) | 🆕 2 | `efka-system-doctor`, `wsl-podman-service` di `~/.qoder/skills` |
| MCP | ⏸️ ditunda | clickup via `mcp-remote` — di-skip atas permintaanmu; analisis & opsinya tetap ada di `docs/03-mcp.md` |
| Layanan 9Router | ✅ | 0.5.111, gateway `http://localhost:20128`, autostart terdaftar, pin sinkron |

---

## 3. Pemeriksaan rutin

Jalankan kapan pun ragu dengan kondisi mesin (dan setiap habis update IDE/Node/9Router):

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Efka Engineering System\scripts\system-doctor.ps1"
```

- `exit 0` = tidak ada FAIL; `exit 1` = ada yang harus dibereskan (berguna di CI/scheduled task).

Gerbang lengkap (lingkungan + rahasia + drift + gateway + repo), satu perintah satu verdict:

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Efka Engineering System\scripts\verify-all.ps1"
```
- `-Json` untuk output mesin-baca, `-SkipWsl` kalau tidak mau menyentuh WSL.
- Yang diperiksa: toolchain, plugin, sumber skill, konfigurasi MCP + umur token OAuth,
  idle-timeout `.wslconfig`, Scheduled Task 9Router, kesehatan gateway, kecocokan pin image
  di **semua** salinan skrip, version control tiap proyek, dan sisa disk.

Sudah terjadwal otomatis lewat dua Scheduled Task:

| Task | Kapan | Cakupan |
|---|---|---|
| `Efka System Doctor` | harian 08:00 | lingkungan + rahasia + drift + repo (tanpa membangunkan WSL) |
| `Efka System Verify (logon)` | 3 menit setelah logon | semua seksi termasuk gateway 9Router |

Bisa juga dipanggil manual dari Skill `efka-system-doctor` ("cek kesiapan sistem").

---

## 4. Konvensi yang berlaku di sini

1. **Baca dulu, baru ubah.** Setiap perubahan global dimulai dari hasil `system-doctor.ps1`
   atau inventaris di `docs/01-inventory.md`, bukan dari asumsi.
2. **Tidak ada instal diam-diam.** Menambah plugin/skill/MCP (yang butuh unduhan jaringan atau
   mengubah konfigurasi global) selalu atas persetujuan eksplisit, dan setiap tambahan harus
   punya entri di katalog + catatan cara menghapusnya.
3. **Verifikasi dengan bukti.** Klaim "sudah terpasang" harus bisa ditunjukkan oleh keluaran
   perintah, bukan oleh file yang ada saja.
4. **Rahasia tidak ditulis ke dokumen.** Token OAuth, API key (`~/.qoder/mcp-router.json`),
   dan isi volume 9Router tidak pernah disalin ke folder ini.
5. **Idempotent & bisa di-rollback.** Skrip operasional boleh dijalankan ulang; perubahan file
   besar selalu diarsipkan dulu (contoh: `default-project-pre-sync-20261028.zip`).
6. **Commit dijaga hook.** Ketiga repo memakai `core.hooksPath` ke `.githooks\pre-commit` di
   folder ini; commit yang mengandung kredensial ditolak otomatis. `git commit --no-verify`
   hanya untuk kasus yang kamu yakini aman.

---

## 5. Titik masuk lain yang terkait

| Lokasi | Isi |
|---|---|
| `C:\9Router_Backup\` | pemulihan + operasional 9Router (installer, updater, validator, sync) |
| `C:\Users\Pongo\Documents\Default Project\` | proyek OpenCode/SketchUp MCP + sumber kanonis 9Router |
| `~\.qoder\` | profil Qoder: `mcp.json`, `plugins\`, `skills\`, `memories\` |
| `~\.agents\skills\` | skill lintas-agen (find-skills, orca-cli, reverse-engineer-anything, …) |

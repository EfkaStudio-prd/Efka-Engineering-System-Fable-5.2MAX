# Catatan Upgrade MAX - Referensi Penerapan 2026-12-11

Rekaman satu sesi upgrade penuh kit ini dari profil `min` menjadi sistem
engineering maksimal di mesin produksi (Axioo Pongo 735, i7-13620H, RAM host
16 GB, RTX 3050 6 GB, SSD NVMe 512 GB, Windows 11 + WSL2 Ubuntu 24.04).
Dokumen ini adalah ringkasan tahapan; catatan kanonis lengkap beserta bukti
mentah (JSON evidence, bagan sumber HTML) ada di repository penerapan:
`EfkaStudio-prd/efka-production` (`docs/SYSTEM-MAX-UPGRADE-2026-12-11.md`).

![Struktur sistem MAX](assets/system-structure-max.png)

## Tahapan yang dijalankan

1. **Audit awal** - inventaris OpenCode/EES/tool yang sudah ada, skor
   kesiapan awal 38/100 di sesi home dan 57/100 di proyek.
2. **Profil min → add-on resmi EES** - `ees add node` (Node v24.24.0 LTS
   user-space, checksum terverifikasi), `ees add re` (REA 7.0.0), `ees add
   codex|gemini|copilot` ter-pin, Claude Code user-space, `gh` 2.107.0.
3. **Bahasa & toolchain** - Go 1.27.5, Rust 1.100.1, Temurin JDK 21.0.13.1 +
   25.0.5.1, .NET SDK 8.0.428 + ilspycmd 9.1.0.7988, clang/clangd 18.1.3,
   cmake, ninja (SHA-256 terverifikasi untuk unduhan kritis).
4. **LSP 12 server** - pyright, typescript, bash, yaml, json, html, css,
   gopls, rust-analyzer, clangd, lua-language-server, taplo; ter-wire global
   dan per proyek (melalui `enable-lsp.sh` proyek penerapan).
5. **Reverse engineering** - Ghidra 12.2 (headless smoke lolos), Rizin 0.9.1,
   capa 10.0.0 (analisis nyata lolos), FLOSS 3.1.1, JADX 1.5.7, Kaitai 0.11,
   REA engine Ghidra + JADX-MCP bridge healthy.
6. **GPU di WSL** - passthrough `/dev/dxg` sudah aktif dari driver Windows;
   ditambah PyTorch 2.11.0+cu128 terbukti jalan di RTX 3050 (matmul GPU).
   Compiler `nvcc` penuh bersifat opsional via toolkit resmi (wheel pip
   CUDA sengaja tidak mengirim binary nvcc).
7. **Paket sistem** - satu script sudo sekali jalan (bubblewrap, socat,
   clang/llvm, jq/yq/fd/fzf, sqlite3, strace/ltrace, patchelf, upx,
   tesseract, imagemagick, cross-gcc aarch64, tshark/tcpdump/nmap,
   postgresql/mysql client). Inventaris akhir: 92/93 tool terpasang.
8. **Tuning WSL** - CPU 8→12, memori 6→8 GB, swap 2→4 GB, VM idle timeout
   1 jam, GUI apps (WSLg) off, nested virtualization off,
   `autoMemoryReclaim=dropcache`. Terverifikasi runtime sesudah restart.
9. **Skill diagram-design** - skill pihak ketiga (`cathrynlavery/diagram-design`
   commit `00d7c918`, MIT) diintake sesuai proses kit (scan script, catat di
   TOOLS.md proyek penerapan) lalu dipasang global; bagan di atas dibuat
   dengannya dari contoh `example-it-state-full` dan lolos `self_check` +
   `verify_geometry`.
10. **Koneksi GitHub sekali-untuk-seterusnya** - keypair SSH ed25519
    (`efka@Pongo-WSL`) didaftarkan sekali; push/pull berikutnya tanpa login.
11. **Repository penerapan** - `efka-production` dibuatkan README + commit
    pertama + push (private), termasuk panduan fixture REA/IDA
    (`docs/rea-fixture/`) dengan bukti Ghidra (dua fungsi, marker unik).
12. **Integrasi IDA Free 9.5** - plugin native `ida-free-mcp` v1.1.4
    (0xshlomil) dipasang di folder plugins IDA user; registrasi REA mode
    attached/`protocol: native` ter-wire dan `rea doctor --provider ida`
    valid/healthy. Verifikasi runtime menunggu server plugin dinyalakan di
    GUI IDA (Ctrl+Alt+M pada database yang terbuka) - dicatat jujur sebagai
    pending, bukan diklaim lulus. Plugin upstream bind 0.0.0.0: hanya
    dinyalakan saat sesi analisa; script firewall loopback opsional
    disiapkan di mesin penerapan.

## Skor hasil (bukti sesi upgrade, bukan skor CI kit)

Engineering 35→92, reverse engineering 28→91, craft 30→90, understand
50→90, CLI anything 45→93. `ees doctor` mesin penerapan: 0 FAIL (satu-satunya
WARN: login Claude Code, terpisah dari login OpenCode). Skor CI resmi kit
tetap hanya yang tertulis di cabang `ci-evidence` - catatan ini adalah
bukti penerapan lokal, bukan pengganti scorecard.

## Pembaruan model routing (2026-12-14)

9Router di mesin penerapan di-upgrade `0.5.119` → `0.6.2` (image dipin,
backup pra-upgrade disimpan). Sumopod didaftarkan sebagai provider
OpenAI-compatible; 48 dari 53 model yang diimpor benar-benar menjawab chat,
10 di antaranya sudah diketahui harganya dan dipakai sebagai lapisan paid
fallback. Enam alias task (`plan`, `build`, `researcher`, `coding`, `re`,
`craft`) plus dua combo legacy (`claude`, `gemini-efka`) dibangun ulang hanya
dari model yang lolos uji **chat + tool-calling**. Sebanyak 43 koneksi
provider yang sudah tidak bisa autentikasi dihapus, 2 koneksi DeepSeek
dinonaktifkan karena saldo 402 (key tetap disimpan), dan 23 ID model mati
dinonaktifkan. Hasil: 8/8 alias menjawab chat dan memanggil tool dengan benar.
OpenCode kemudian di-wire ke gateway sebagai provider `9router` (delapan alias,
key dibaca dari file terpisah) dan uji end-to-end `opencode run -m
9router/plan` berhasil memanggil shell tool. Catatan lengkap, inventaris model,
batasan harga, dan rollback ada di repo penerapan:
`docs/SUMOPOD-MODEL-MAPPING.md`; bukti:
`docs/evidence/9router-mapping-20261214.json`.

## Rencana hardware lanjutan (belum dikerjakan)

RAM maksimum firmware laptop ini 64 GB (2 slot SO-DIMM DDR4-3200) → setelah
upgrade, alokasi WSL disarankan 32 GB / 16 CPU / swap 8-16 GB. Slot NVMe
kedua belum terkonfirmasi; jalur aman adalah mengganti SSD ke 1-2 TB Gen4.

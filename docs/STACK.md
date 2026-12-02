# Pilihan stack dan alasannya

Kit ini adalah hasil pilih dan gabung dari kit riset R1 (69 file). Yang dipertahankan: gate, bukti, review terpisah, memori yang bisa dibaca manusia. Yang dibuang: semua yang menambah konteks tanpa menambah bukti.

| Pilihan | Pin | Alasan |
|---|---|---|
| Claude Code (installer resmi, channel stable) | minimum 2.1.314, diuji 2.1.331 | harness utama; sandbox, hook, skill, subagent bawaan |
| bubblewrap + socat | apt | sandbox OS untuk perintah shell |
| Node LTS ruang user | v24, checksum SHASUMS256 | tanpa sudo; dibutuhkan REA dan Playwright |
| REA | `rea-agents@7.0.0` | MCP bukti reverse engineering; dimuat per sesi lewat `ees re` |
| Playwright MCP | `@playwright/mcp@0.0.86` | verifikasi web app oleh agent; daftar lewat `ees add browser` |
| ilspycmd | dotnet tool | membaca assembly .NET sebagai C# |
| Kaitai Struct compiler | 0.11 | format biner sebagai .ksy |
| JADX | v1.5.7 | analisis statis APK |
| Ghidra | 12.2 | biner native dan firmware; hanya `--with native` |
| gh | apt | GitHub CLI |

## Keputusan desain
- Inti kit tanpa skill atau plugin pihak ketiga. Semua tambahan lewat `/ees-tool-intake`.
- Tidak ada server MCP yang selalu aktif. Batas: paling banyak empat di scope proyek.
- Hook ditulis dengan Python stdlib di balik launcher bash, bukan jq, supaya gagal tertutup.
- Subagent memakai `disallowedTools`, bukan daftar izin, karena daftar tool bawaan berubah antar versi.
- Mode izin `acceptEdits` dengan auto-allow di dalam sandbox: sedikit prompt, batas tetap dijaga OS.
- Model kedua untuk review perubahan berisiko disarankan di `CLAUDE.md`, tidak dipasang otomatis.

## Yang sengaja tidak ada
Router model, memori vektor otomatis, kerangka multi-agent, dan dashboard. Tambahkan hanya setelah pilot menunjukkan butuh, lewat gate tool intake.

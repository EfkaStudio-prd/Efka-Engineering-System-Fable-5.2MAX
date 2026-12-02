# Keamanan

Prinsip: guardrail ditegakkan oleh kode dan OS, bukan oleh permintaan sopan di prompt.

## Empat lapis
| Lapis | Apa | Batasnya |
|---|---|---|
| Hook `guard.sh` + `ees_guard.py` | memblok perintah tak bisa dibatalkan, sudo, baca rahasia, publish, flash, program Windows dari WSL, dan perubahan guardrail | pencocokan pola; tidak melihat isi skrip atau one-liner interpreter |
| Aturan izin | `deny` untuk rahasia dan perintah merusak; `ask` untuk push, install, curl, docker, cloud | di mode headless `ask` berakhir sebagai tolak |
| Sandbox bubblewrap | perintah shell hanya menulis di proyek, tidak ke `.claude` dan `.ees`, jaringan hanya ke daftar domain | hanya perintah shell; file tool, hook dan server MCP jalan di luar sandbox |
| Kredensial disembunyikan | `~/.ssh`, `~/.aws`, `~/.config/gh`, `.env`, dan variabel token tidak terlihat dari sandbox | daftar eksplisit; tambah sendiri bila punya lokasi lain |

Hook bersifat fail closed: tanpa python3, tanpa file guard, atau input rusak, panggilan diblok.

## Yang sengaja dibuat tidak bisa
- Mode `bypassPermissions` dimatikan lewat setting.
- `sandbox.failIfUnavailable` aktif: tanpa sandbox, sesi tidak jalan.
- `allowUnsandboxedCommands` mati: model tidak bisa minta jalan di luar sandbox.
- Agent tidak bisa `git push` (kredensial tersembunyi). Kamu yang push.

## Yang tetap jadi tanggung jawab kamu
- Server MCP dan plugin pihak ketiga jalan dengan hak user kamu. Masukkan hanya lewat skill gate manusia `/ees-tool-intake`.
- Di WSL2, pasang filter seccomp opsional bila kamu mau menutup jalur unix socket: `npm install -g @anthropic-ai/sandbox-runtime`. Tanpa itu, hook yang menahan program Windows.
- Jangan simpan rahasia di file yang tidak ada di daftar tersembunyi.
- Menjalankan target reverse engineering hanya di VM terisolasi tanpa kredensial.

## Cek cepat
`ees doctor` memeriksa guardrail, hash file hook, dan menjalankan semua fixture guard. `ees selftest` menjalankan fixture saja. Bila sesi dibuka dengan tulisan GUARDRAIL WARNING, pulihkan dengan `ees init --force`.

## Batas hukum
Reverse engineering dan craft hanya untuk software milik sendiri atau yang boleh diperiksa, interoperabilitas, edukasi, preservasi. Kit menolak pembobolan DRM, lisensi, anti-cheat, login dan kontrol akses.

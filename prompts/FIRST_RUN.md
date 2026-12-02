# Teks pembuka sesi pertama

Tempel salah satu ke Claude Code setelah `ees new <nama> && cd <nama> && claude`.

## Bangun app baru
```
/ees-start Saya mau membuat <app apa, untuk siapa, satu kalimat>. Mulai dari G0. Tanya saya paling banyak lima pertanyaan per ronde, lalu tulis brief. Jangan menulis kode sebelum spec saya setujui.
```

## Pasang kit ke proyek lama
Jalankan `ees init` di folder proyek, lalu:
```
/ees-start Proyek ini sudah ada. Petakan dulu (ees-map), isi bagian Commands di AGENTS.md dari isi repo, tunjukkan hasilnya, baru usulkan perubahan pertama yang kecil.
```

## Reverse engineering
Jalankan `ees re` (bukan `claude`), lalu:
```
/ees-start Saya mau memahami <target> milik saya untuk <tujuan>. Mulai dari R0: isi SCOPE.md dan tunggu persetujuan saya. Statis dulu, jangan jalankan target.
```

## Craft
```
/ees-start Saya mau membuat versi sendiri dari <rujukan>. Mulai dari C0: tulis BRIEF.md (apa yang sama, beda, dan tidak boleh disalin) dan tunggu persetujuan saya.
```

## Aturan yang selalu berlaku
Status hanya PASS, FAIL atau NOT_RUN dengan path bukti. Bila guard memblok perintah, agent melapor dan berhenti, tidak mencari jalan lain.

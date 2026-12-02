# 07 Debug dan rilis

## Debug (`ees-diagnose`)
1. Satu perintah yang menunjukkan masalah dalam 30 detik.
2. Perkecil input dan jalur kode.
3. Tiga hipotesis, urutkan, tulis pengamatan yang membantahnya.
4. Instrumentasi, jalankan, catat.
5. Perbaiki sebab, tambah tes regresi yang gagal sebelum perbaikan.

Untuk keluaran mesin yang salah: bandingkan dengan file yang diketahui benar baris demi baris sebelum menyentuh generator.

## Rilis (`/ees-ship`, kamu yang ketik)
Sepuluh cek di `docs/release/CHECKLIST.md` harus PASS dengan bukti atau dikecualikan tertulis oleh kamu. Tag, push, publish dan deploy adalah langkah kamu, bukan agent.

## Tambah tool (`/ees-tool-intake`, kamu yang ketik)
Pin versi, baca sebelum jalan, uji di worktree buangan, catat di `docs/TOOLS.md`. Paling banyak empat server MCP di scope proyek.

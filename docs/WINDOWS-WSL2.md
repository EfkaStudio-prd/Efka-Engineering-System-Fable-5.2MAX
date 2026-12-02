# Windows + WSL2

Kit jalan di Linux. Di Windows pakai WSL2 (bukan WSL1, bukan Git Bash, bukan PowerShell).

## Siapkan WSL2
Di PowerShell sebagai Administrator:
```powershell
wsl --install -d Ubuntu-24.04
```
Restart bila diminta, buat user Linux, lalu buka terminal Ubuntu. Cek versi: `wsl -l -v` harus menunjukkan VERSION 2. Bila 1: `wsl --set-version Ubuntu-24.04 2`.

## Login GitHub untuk repo privat
Pilih satu:
- GitHub CLI: `sudo apt-get install -y gh && gh auth login`, pilih HTTPS dan setujui pemakaian kredensial untuk git.
- Token: saat `git clone` bertanya, isi username GitHub dan tempel personal access token (hak baca Contents untuk repo ini) sebagai password.

## Pasang
Jalankan perintah di [README](../README.md) dari dalam Ubuntu, sebagai user biasa.

## Aturan kerja
- Simpan proyek di `~/`, bukan di `/mnt/c`. Lebih cepat dan izin file benar.
- RAM 16 GB: satu tool berat sekali jalan (JADX, Ghidra, build besar). Batasi WSL lewat `.wslconfig` bila Windows kehabisan memori.
- Hook memblok program Windows (`.exe`) dari dalam sesi, karena program itu jalan di luar sandbox.
- Buka proyek dari VS Code dengan ekstensi WSL bila mau editor; terminalnya tetap terminal Ubuntu.

Masalah lain: [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

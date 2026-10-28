# adapter: 9router-local

Modul eksternal: layanan 9Router (container rootless Podman di WSL2) yang **dikelola di luar EES**
(lihat C:\9Router_Backup). Adapter ini hanya memverifikasi, tidak memasang atau mengubah apa pun.

## Yang diperiksa `verify.ps1`

1. Skrip verifikasi modul tersedia di folder modul.
2. Endpoint gateway merespons (HTTP 307) dari Windows.
3. Skrip modul mengembalikan exit 0 beserta ringkasan hasilnya.

## Menjalankan manual

```powershell
powershell -ExecutionPolicy Bypass -File "C:\Efka Engineering System\adapters\9router-local\verify.ps1"
```

## Catatan

- Modul tidak tersedia â†’ adapter melaporkan `not installed` dan keluar 0 (bukan kegagalan EES).
- Rahasia/kredensial tetap di modul; adapter tidak membacanya.
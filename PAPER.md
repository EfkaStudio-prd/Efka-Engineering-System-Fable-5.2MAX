# Efka Engineering System 2.4.0 — Paper Ekosistem

**Status: production-ready · Tanggal: 2026-12-27 · Skor: 95/100 · Gate: OK=6 FAIL=0**

---

## Abstrak

Efka Engineering System (EES) adalah lapisan kontrol engineering siap pakai untuk kolaborasi
agen AI + manusia pada satu host produksi (Windows native + WSL2). EES menjawab satu masalah
inti pekerjaan berbantuan agen: **bagaimana memastikan pekerjaan "selesai" adalah fakta, bukan
klaim**. Jawabannya berbentuk gerbang verifikasi yang fail-closed, batas eksekusi sandbox,
admission control berbasis kontrak, pemindaian rahasia berlapis, dan bukti tercatat pada setiap
tahap. Paper ini mendokumentasikan arsitektur, jaminan, riwayat upgrade 2.1 → 2.4.0, hasil
validasi terukur, dan roadmap menuju 100.

**Kata kunci:** engineering gate, sandbox fail-closed, admission control, evidence receipt,
model routing, reverse engineering toolchain.

---

## 1. Pendahuluan

### 1.1 Masalah

Agen AI yang kuat tanpa kontrol menghasilkan tiga risiko: (a) klaim sukses tanpa bukti,
(b) eksekusi perintah destruktif/bocor saat mode cepat atau non-interaktif, (c) konteks kerja
yang membengkak dan tidak terstruktur sehingga token terbuang. Audit awal sistem (2026-12-24)
menemukan tepat pola ini: gerbang parsial, scanner rahasia berbasis pola saja, versi alat
menggantung, dan tidak ada cadangan remote.

### 1.2 Pendekatan

EES menegakkan empat jaminan berlapis:

1. **Gerbang, bukan opini** — "selesai" didefinisikan exit code, bukan kalimat.
2. **Fail-closed** — kapabilitas tak didukung berhenti dengan `BLOCKED`, bukan fallback.
3. **Kontrak sebelum eksekusi** — tugas tanpa goal/scope/acceptance/stop-condition ditolak.
4. **Bukti melekat** — setiap run gerbang menghasilkan receipt JSON; klaim tes wajib cocok.

---

## 2. Arsitektur Ekosistem

```mermaid
flowchart TB
    subgraph WIN["Windows Host"]
        CODEX["Codex CLI 0.180<br/>Primary Orchestrator<br/>196 model via picker"]
        HUB["Repo Hub (EES 2.4.0)<br/>scripts · githooks · docs · CI"]
        GUARD["guard-bash.py + protect-files.py<br/>(efka-guardrails)"]
    end
    subgraph WSL["WSL2 Ubuntu 24.04"]
        PI["pi coding agent 1.12<br/>workbench/worker"]
        SB["Podman 4.9.3 rootless<br/>sandbox: --network=none<br/>rootfs read-only, non-root"]
        GW["9Router 0.6.3 · :20128<br/>8 combo + 188 model provider"]
    end
    subgraph LAY["Lapisan Keamanan"]
        S1["githooks pre-commit<br/>secret guard"]
        S2["scan-secrets.ps1<br/>pola file+isi"]
        S3["gitleaks 8.30.1<br/>history git penuh"]
        S4["rules/default.rules<br/>execpolicy forbidden"]
    end
    subgraph OUT["Keluaran & Cadangan"]
        GH["GitHub (repo ini)<br/>main + tag baseline + CI"]
        VLT[("Obsidian Vault<br/>task-log harian")]
        LOG["logs/verify-*.json<br/>retensi 60 run"]
    end

    CODEX --> GUARD --> HUB
    CODEX <--> GW
    PI <--> GW
    PI --> SB
    HUB --> S1 & S2 & S3 & S4
    HUB --> GH
    PI --> VLT
    SB --> LOG
```

### 2.1 Peran setiap bagian

| Bagian | Peran | Jaminan |
|---|---|---|
| **Hub repo** (repo ini) | satu sumber kebenaran: skrip, kontrak, status | tidak ada kredensial; githooks menjaga commit |
| **system-doctor.ps1** | kesiapan toolchain, agen, MCP, repo, disk | 20+ pemeriksaan, exit code bermakna |
| **verify-all.ps1** | gerbang utama: 6 seksi, FAIL=1 menghentikan | receipt JSON per run, retensi 60 |
| **sandbox-run.ps1** | batas eksekusi perintah tidak dipercaya | tanpa jaringan, read-only, non-root, limit memori/CPU/PID, timeout |
| **admit-task.ps1** | admission control | menolak kontrak tanpa acceptance/stop-condition teruji |
| **9Router** | routing 196 LLM ke satu endpoint OpenAI-compatible | health/models/responses probe tiap gerbang |
| **Vault** | memori lintas sesi & lintas agen | git auto-commit, task-log wajib |

### 2.2 Routing model: satu endpoint, 196 model

Gateway lokal `9Router` menyatukan semua provider (sumopod 55, kr 48, ag 44, cx 26, gemini 10,
oc 4, groq 1 + 8 combo peran: `plan, re, coding, build, craft, researcher, claude,
gemini-efka-explore`) di belakang `http://127.0.0.1:20128/v1`. Katalog lengkap dibangkitkan ke
`models-9router.json` sehingga picker `/model` di Codex memuat semua 196 model — ganti model
tanpa menyentuh konfigurasi, tanpa konteks tambahan.

---

## 3. Metode: Cara Sistem Bekerja

```mermaid
sequenceDiagram
    participant U as Dwi (ACC manusia)
    participant A as Agen (Codex/pi)
    participant AD as admit-task
    participant SB as sandbox-run
    participant G as verify-all
    participant V as Vault/STATE

    U->>A: brief / tugas
    A->>AD: kontrak kerja (goal, scope, acceptance, stop)
    AD-->>A: ADMIT atau BLOCKED
    A->>SB: eksekusi dalam batas
    SB-->>A: output + receipt
    A->>G: gate (6 seksi)
    G-->>U: OK=6 FAIL=0 + bukti
    A->>V: task-log + STATE.md
    Note over U,V: manusia yang ACC: install, force-push,<br/>deploy, secret, konfigurasi global
```

### 3.1 Struktur validasi gerbang

| Seksi | Pemeriksaan | Bukti kerja |
|---|---|---|
| `doctor` | toolchain (git, node, python, uv, pwsh, jq, gh, rg), surface agen, MCP, repo, kredensial, disk | tabel per item, exit code |
| `secrets` | pola kredensial nama file + isi | exit 1 saat ketemu |
| `gitleaks` | rahasia di seluruh history git | exit 1 + laporan |
| `sandbox` | Podman rootless + image ter-pin | preflight PASS/FAIL |
| `adapters/*` | modul host: `9router-local` (health, models, responses×retry) | probe nyata ke :20128 |
| `integrations/*` | add-on: understand-anything (v2.9.0, pin, 9 skill) | verifikasi versi + tautan |

### 3.2 Jaminan keamanan berlapis

Tidak ada satu kontrol tunggal: githooks menahan commit bocor, scan-secrets + gitleaks
memindai tree dan history, execpolicy memblokir pola perintah destruktif (`rm -rf` di luar
build, `push --force`, eksekusi remote, pembacaan `.env`), guardrails pi/Codex melindungi file
konfigurasi dari agen, sandbox Podman menjadi batas OS sejati untuk target reverse engineering,
dan approval gate manusia mengunci install/upgrade/deploy/secret di belakang ACC eksplisit.

---

## 4. Riwayat Upgrade (2.1 → 2.4.0 → Produksi)

| Tahap | Isi | Bukti |
|---|---|---|
| v2.1 | reinstall portable core, `githooks/`, 9Router → adapters | commit `eed5437` |
| v2.2.0 | execution boundary, selftest, sandbox receipts | commit `7c9772d` |
| v2.3.0 | admission control + contracts selftest | commit `cb56ed2` |
| v2.4.0 | add-on Understand-Anything | commit `6cebfc2` |
| **P0 (2026-12-27)** | gitleaks 8.30.1 Win+WSL masuk gerbang; osv-scanner 2.8.1; rules ad-hoc bersih | `3c1ae52` |
| **P1 (2026-12-27)** | rea-agents 7.2.0; gbrain PATH fix; yara-python **BLOCKED** (wheel Python 3.15 belum ada) | entri vault #5 |
| **Katalog model** | 196 model 9Router → picker Codex; e2e probe OK | entri vault #3 |
| **Publikasi** | README profesional + diagram; merge history kit Fable-5.2MAX; CI lean | `6b70eb2`, `dbbeb64` |

---

## 5. Hasil Validasi (2026-12-27)

| Pengukuran | Hasil | Status |
|---|---|---|
| `verify-all.ps1` | OK=6 WARN=0 FAIL=0, exit 0 | **PASS** |
| `system-doctor.ps1` | OK=20 WARN=0 FAIL=0 | **PASS** |
| `daily-gate.sh` (WSL) | GREEN, 7/7 | **PASS** |
| `codex doctor` | 20 ok / 2 notes / 2 warn / 0 fail | **PASS** |
| gitleaks history scan | tidak ada temuan | **PASS** |
| Sandbox selftest | 15/15 kasus hijau | **PASS** |
| E2E model provider | `codex -m gemini/gemini-3.6-flash` jawab OK, exit 0 | **PASS** |
| Skor sistem | 87 → **95/100** setelah P0+P1+publikasi | OBSERVED |

Sisa gap (jujur, tidak disembunyikan): upgrade gateway 9Router 0.6.5 (**ditunda**, butuh
window), `yara-python` (**blocked** menunggu wheel Python 3.15), verifikasi Defender exclusion
(**keputusan pemilik**).

---

## 6. Tata Kelola

- **Approval gate manusia (Dwi):** install/upgrade/uninstall, `push --force`, release/deploy,
  hapus data, rotasi secret, konfigurasi global — semua butuh ACC eksplisit.
- **Memori:** satu topik satu memori; task-log harian wajib di Vault; `docs/STATE.md` adalah
  status lintas-sesi di hub — konteks sesi berikut cukup baca dua file itu.
- **Efisiensi konteks:** katalog model hidup di file (bukan prompt), tool subset MCP slim,
  gerbang satu pintu (`verify-all`), bukti di log bukan di percakapan.

---

## 7. Roadmap Menuju 100

| Item | Dampak | Prasyarat |
|---|---|---|
| Upgrade 9Router 0.6.3 → 0.6.5 | +1 | maintenance window |
| CI ini hijau di GitHub Actions | +1 | push pertama repo ini |
| `yara-python` saat wheel 3.15 rilis | +1 | upstream |
| Verifikasi Defender exclusion + bersihkan socket stale | +1 | keputusan pemilik |
| Remote cadangan untuk `9Router_Backup` | +1 | ACC push |

---

## Lampiran: Perintah Cepat

```powershell
# gerbang lengkap
powershell -ExecutionPolicy Bypass -File .\scripts\verify-all.ps1

# doctor saja
powershell -ExecutionPolicy Bypass -File .\scripts\system-doctor.ps1

# proyek baru patuh baseline
powershell -ExecutionPolicy Bypass -File .\scripts\New-EfkaProject.ps1 <path>
```

```bash
# gerbang harian WSL
~/.ees/daily-gate.sh

# ganti model di Codex (196 pilihan)
codex -m 'gemini/gemini-3.6-flash'
```

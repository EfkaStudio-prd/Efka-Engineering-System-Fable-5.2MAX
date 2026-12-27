# Efka Engineering System (EES)

> Lapisan kontrol engineering siap produksi: gerbang verifikasi, batas eksekusi, admission control,
> dan bukti kerja — untuk mesin mana pun, berdiri sendiri, tanpa kredensial di repo.

![status](https://img.shields.io/badge/gate-verify--all%20OK%206%2F6-brightgreen) ![version](https://img.shields.io/badge/version-2.4.0-blue) ![baseline](https://img.shields.io/badge/baseline-20261227-informational) ![license platform](https://img.shields.io/badge/platform-Windows%20%7C%20WSL2-lightgrey)

**EES bukan aplikasi.** EES adalah *fondasi kerja* untuk agen AI + manusia: memeriksa kesiapan
toolchain, menegakkan invarian, menjalankan perintah di dalam sandbox yang fail-closed, dan
mencatat bukti bahwa pekerjaan benar-benar lulus uji — bukan sekadar klaim "done".

---

## Cara EES Bekerja

```mermaid
flowchart LR
    T[Task / Brief] --> A[admit-task.ps1<br/>Admission Control]
    A -->|kontrak valid| S[sandbox-run.ps1<br/>Podman rootless]
    A -->|kontrak lemah| X[BLOCKED]
    S --> G[verify-all.ps1<br/>Gerbang Utama]
    G -->|FAIL=0| E[Evidence Receipt<br/>logs/verify-*.json]
    G -->|FAIL| R[Perbaiki, ulangi]
    R --> S
    E --> M[(Vault / STATE.md<br/>Memori G8)]

    style X fill:#f4cccc,color:#7a0c0c
    style G fill:#d9ead3,color:#274e13
    style E fill:#d0e0e3,color:#123f47
```

Alur minimal: **kontrak kerja dulu** (goal, scope, acceptance, stop-condition), baru eksekusi
di dalam batas, lalu gerbang memutuskan. Tidak ada jalur pintas — kapabilitas yang tidak
didukung berhenti dengan `BLOCKED`, bukan fallback diam-diam.

## Arsitektur Satu Halaman

```mermaid
flowchart TB
    subgraph WIN["Windows Host"]
        CODEX[Codex CLI 0.180<br/>Primary Orchestrator]
        HUB["Repo Hub (EES)<br/>scripts · githooks · docs"]
        HOOKS[githooks pre-commit<br/>penjaga rahasia]
    end

    subgraph WSL["WSL2 (Ubuntu 24.04)"]
        PI[pi coding agent<br/>workbench/worker]
        PODMAN[Podman rootless<br/>sandbox eksekusi]
        GW["9Router Gateway :20128<br/>196 model via 1 endpoint"]
    end

    subgraph GATE["Dua Gerbang"]
        V["verify-all.ps1<br/>doctor · secrets · gitleaks<br/>sandbox · adapters · integrations"]
        D["daily-gate.sh<br/>gateway · disk · vault · arsip"]
    end

    subgraph CLOUD["Cadangan & Bukti"]
        GH[GitHub<br/>repo ini]
        VAULT[(Obsidian Vault<br/>task-log & status)]
    end

    CODEX --> HUB
    HUB --> HOOKS
    CODEX --> GW
    PI --> GW
    PI --> PODMAN
    HUB --> V
    PI --> D
    V --> GH
    D --> VAULT
    GW --- PI
```

Setiap kotak **modul** (gateway, MCP, add-on) diverifikasi lewat `adapters/<nama>/verify.ps1`
dan muncul sebagai seksi terpisah di gerbang — dipakai, bukan dikelola. EES tidak memasang
Podman dan tidak mengubah konfigurasinya; Podman hilang = eksekusi `BLOCKED`.

## Struktur Validasi (Gerbang)

| Seksi gerbang | Yang diperiksa | Bukti |
|---|---|---|
| `doctor` | toolchain, surface agen, MCP, repo, kredensial, disk | exit code + tabel |
| `secrets` | pola kredensial file+isi | exit 1 saat ketemu |
| `gitleaks` | rahasia di **seluruh history git** | exit 1 + laporan |
| `sandbox` | Podman rootless + image ter-pin siap | preflight JSON |
| `adapters/*` | modul khusus host (mis. `9router-local`) | health/models/responses probe |
| `integrations/*` | add-on opt-in (mis. understand-anything) | versi + pin + jumlah skill |

Aturan status: **selesai = gate hijau + output teramati**. `PASS / FAIL / NOT_CHECKED / NOT_RUN`
— tanpa bukti bukan temuan, klaim tes wajib cocok dengan receipt sistem.

## Kegunaan & Fungsi

| Kebutuhan | Yang disediakan EES |
|---|---|
| Memastikan mesin siap kerja | `system-doctor.ps1` — 20+ pemeriksaan toolchain/MCP/repo |
| Mencegah commit bocor | `githooks/pre-commit` + `scan-secrets.ps1` + `gitleaks` |
| Menahan eksekusi liar | `sandbox-run.ps1` — tanpa jaringan, rootfs read-only, non-root, limit resource |
| Menolak tugas tanpa kontrak | `admit-task.ps1` — goal/scope/acceptance/stop-condition wajib |
| Membuktikan "selesai" | `verify-all.ps1` + receipt JSON (retensi 60 run) |
| Meninjau keluaran review | `validate-review.ps1` + `review-output.schema.json` |
| Proyek baru langsung patuh | `New-EfkaProject.ps1` — scaffold + hook + tag baseline |
| Peta kode | add-on [understand-anything](docs/ADDONS.md) — 9 skill, opt-in |

## Instalasi

```powershell
# Windows
irm https://raw.githubusercontent.com/EfkaStudio-prd/Efka-Engineering-/main/install.ps1 | iex
```
```bash
# Linux / WSL
curl -fsSL https://raw.githubusercontent.com/EfkaStudio-prd/Efka-Engineering-/main/install.sh | bash
```

Mulai dari **[docs/INSTALL.md](docs/INSTALL.md)** → **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** → **[docs/GATES.md](docs/GATES.md)**. Dokumentasi lengkap ekosistem (paper): **[PAPER.md](PAPER.md)**.

## Isi Repo

| Komponen | Fungsi |
|---|---|
| `scripts/` | doctor · gate · sandbox-run · admit-task · secret-scan · validate-review · scaffold |
| `githooks/` | secret guard pre-commit (dipasang via `core.hooksPath`) |
| `templates/` | TASK_CONTRACT · EVIDENCE_RECEIPT · HANDOFF · review-output.schema.json |
| `tests/` | self-test batas eksekusi (10 kasus) + admission (5 kasus) — 15/15 hijau atau gate FAIL |
| `adapters/` | lapisan khusus host/modul — tidak tercopy ke mesin lain |
| `integrations/` | add-on pihak ketiga (wrapper opt-in, upstream tidak di-vendor) |
| `skills/` | skill agen `efka-system-doctor` |
| `docs/` | INSTALL · ARCHITECTURE · MODULES · GATES · SANDBOX · CONTRACTS · ADDONS · MEMORY · TOOLCHAIN · SCORE · GEMS |

## Prinsip

1. **Berdiri sendiri** — `core/` tidak tahu nama host atau path pengguna.
2. **Tidak ada kredensial di repo** — semua dari environment / file ACL-restricted di luar repo.
3. **Gerbang, bukan opini** — "selesai" didefinisikan oleh exit code, bukan kalimat.
4. **Fail-closed** — kapabilitas tak didukung = `BLOCKED`.
5. **Satu sumber kebenaran** — status hanya di hub (`docs/STATE.md`), modul diverifikasi bukan diinstal.
6. **Tanpa bukti bukan temuan** — finding wajib bawa kutipan/output.

## Status & Batas

- Versi saat ini: **2.4.0** (commit log: admission control → contracts selftest → execution
  boundary → Understand-Anything → gitleaks gate section).
- Dikembangkan dan diverifikasi pada satu host produksi (Windows + WSL2). Podman hanya diuji
  rootless di WSL. Kontribusi: jalankan `verify-all.ps1` sampai hijau sebelum propose perubahan.
- Bacaan lebih lanjut: [docs/SCORE.md](docs/SCORE.md) (metode skor), [docs/MODULES.md](docs/MODULES.md)
  (cara memverifikasi modul), [docs/SANDBOX.md](docs/SANDBOX.md) (jaminan batas eksekusi).

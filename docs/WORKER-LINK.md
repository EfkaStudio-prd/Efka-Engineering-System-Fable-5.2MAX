# Worker link: ClickUp Brain ke laptop

**Status: NOT_RUN di laptop.** Versi ini membawa worker antrean git, `ees worker` (lihat bagian "Worker yang dikirim" di bawah). Worker itu diuji dengan 43 unit test terhadap remote git lokal dan agent tiruan. Ia belum pernah dijalankan di laptop, dengan GitHub asli atau dengan coding agent asli (gate A10, NOT_RUN). Pilihan 2 dan 3 di bawah tetap rancangan saja. Target mesin: Windows 11 dengan WSL2 Ubuntu 24.04.

Tujuannya: cloud orchestrator seperti ClickUp Brain memberi job ke worker agent di laptop, worker menjalankan pekerjaan yang dibatasi di WSL, lalu hasilnya bisa dibaca orchestrator dan error bisa diperbaiki melalui job berikutnya.

## Urutan pilihan

### 1. Private GitHub repository sebagai job queue

Ini pilihan pertama. Buat private repository khusus queue dan hasil. Job masuk sebagai issue, comment, atau queue-file push. Worker polling kecil di WSL mengambil satu job, menjalankan agent yang dibatasi, lalu mengembalikan ringkasan terstruktur sebagai issue comment, results branch, pull request, check run, atau status file. ClickUp membaca hasil lewat GitHub MCP. Comment atau status Automation dapat memicu Brain atau Super Agent berikutnya.

**Bisa:** laptop hanya membuat koneksi outbound HTTPS ke GitHub, queue asynchronous, hasil punya jejak di GitHub, dan issue atau PR bisa menjadi tempat approval.

**Tidak bisa:** ini bukan MCP synchronous call, tidak otomatis membuka chat yang sedang tidur, dan hasil tersimpan tidak membangunkan chat dengan sendirinya. ClickUp perlu membaca hasil lewat MCP atau trigger Automation berikutnya.

**Yang owner siapkan:** private repository khusus, GitHub App atau PAT least-privilege untuk issue, comment, dan branch yang diperlukan, `git`, `gh`, agent CLI dan dependency di WSL, queue workspace terpisah, polling interval, lock atau label claim, idempotency, maximum runtime, maximum output size, dan kill switch. Test awal harus harmless no-op.

**Risiko:** issue atau comment adalah input menuju shell, jadi harus divalidasi dan dibatasi. Jangan bergantung pada `GITHUB_TOKEN` untuk memicu workflow baru. Event dengan token itu umumnya tidak membuat workflow run baru, dengan pengecualian yang disebut GitHub. Pakai scoped App atau PAT dan test di private repository. Polling menambah latency dan API usage.

### 2. Self-hosted GitHub Actions runner di WSL2

Ini pilihan kedua. Runner berada di WSL2 dan menjalankan workflow dari private repository. GitHub merekomendasikan self-hosted runner untuk private repository karena fork public dapat menjalankan code berbahaya di runner.

**Bisa:** workflow GitHub memicu pekerjaan, hasil dikembalikan sebagai comment, branch, PR, atau check run, dan laptop tetap memakai koneksi outbound.

**Tidak bisa:** runner tidak menjadi endpoint ClickUp langsung. Ia tidak boleh menjalankan untrusted PR atau input yang belum divalidasi. Actions log tidak boleh menjadi satu-satunya channel hasil.

**Yang owner siapkan:** dedicated non-admin Linux user, satu private repository, label atau group runner sempit, permission workflow minimum, action SHA yang dipin, secret short-lived dan scoped, no untrusted PR execution, patching, dan kill switch. Jika dipasang sebagai service, baca command UI-generated dari GitHub lalu jalankan `sudo ./svc.sh install` dan `sudo ./svc.sh start` setelah review. Untuk WSL systemd, cek `wsl --version`, update bila perlu, tambahkan `[boot]` dan `systemd=true` di `/etc/wsl.conf`, lalu restart WSL.

**Risiko:** runner adalah akses host yang besar. Public fork, workflow yang terlalu lebar, secret panjang, action yang tidak dipin, atau user admin memperbesar blast radius. Sleep dan shutdown persistence WSL serta latency end-to-end masih NOT VERIFIED.

### 3. Tunnel plus MCP server dengan OAuth

Ini pilihan ketiga, setelah queue aman. Jalankan narrow Streamable HTTP MCP gateway di WSL melalui named Cloudflare Tunnel dan Cloudflare Access, lalu pakai application-level OAuth/PKCE dan tool scopes. Pilihan ini memerlukan domain.

**Bisa:** ClickUp memanggil tool secara request/response melalui public HTTPS URL yang stabil, dengan Access policy, OAuth, scope check, rate limit, audit, dan kill switch yang dirancang benar.

**Tidak bisa:** tunnel bukan authentication. Ia tidak membuat shell aman dan tidak memberi queue, scheduler, atau approval otomatis. Endpoint tidak boleh meneruskan unrestricted shell, Claude tool server, atau Desktop Commander secara mentah.

**Yang owner siapkan:** account Cloudflare, domain yang dikelola Cloudflare, named tunnel, connector di WSL, MCP resource metadata RFC 9728, OAuth server metadata RFC 8414 atau OIDC Discovery, OAuth 2.1, PKCE S256, registration strategy, issuer/resource/audience/scope checks, token lifetime dan revocation, audit, rate limit, serta tool allow-list. ClickUp Custom MCP memakai public URL. Permission owner/admin dan detail live form harus dikonfirmasi saat setup.

**Risiko:** public endpoint, auth mistake, tool scope terlalu lebar, dan biaya atau quota provider. Cloudflare Quick Tunnel hanya untuk testing atau development, URL random dapat diakses siapa pun yang memilikinya, dan proses berhenti ketika connector berhenti. Named Tunnel perlu domain. Tailscale Funnel adalah alternatif public yang documented beta. ngrok adalah alternatif relay dengan free quota yang konkret. Reverse SSH, inlets, Bore, VPS, Fly, Render, dan Railway disebut sebagai alternatif lain, tetapi cost, stability, dan limit current-nya belum diverifikasi di notes.

## Worker yang dikirim: `ees worker`

Pilihan 1 punya implementasi di kit: modul `lib/eesx/worker.py`, tanpa dependency selain Python dan git. Antreannya repository git privat biasa, jadi orchestrator cukup bisa menulis dan membaca file di repository itu (ClickUp Brain melakukannya lewat GitHub MCP). Laptop hanya membuat koneksi git keluar.

| Perintah | Guna |
|---|---|
| `ees worker init --queue <url git> --name <nama>` | clone antrean dan tulis config `worker.json` di folder home EES |
| `ees worker project <nama> <folder>` | izinkan satu folder proyek dengan sebuah nama |
| `ees worker agent <nama> -- <program> ... {prompt}` | izinkan satu perintah agent; ini juga menyalakan jenis job agent |
| `ees worker once` | tangani paling banyak satu job lalu keluar |
| `ees worker run` | polling terus (`--max-jobs`, `--max-seconds`) |
| `ees worker status` | config, keadaan antrean dan daftar job |
| `ees worker approve <id>` | izinkan job yang meminta approval; hanya bisa dari mesin worker |
| `ees worker stop` dan `ees worker start` | saklar lokal: berhenti atau mulai lagi mengambil job |
| `ees worker submit ...` dan `ees worker result <id>` | uji pertama tanpa orchestrator |

Isi antrean: `jobs/<id>.json` (ditulis orchestrator), `claims/<id>.json`, `results/<id>/result.json` dan `results/<id>/output.txt` (ditulis worker), `cancel/<id>` (minta job dihentikan), `STOP` (semua worker berhenti mengambil job) dan `workers/<nama>.json` (tanda hidup).

Field job: `schema` (1), `id`, `kind` (`ees` atau `agent`), `project` (nama, bukan path), lalu `args` untuk jenis `ees`, atau `agent` dan `prompt` untuk jenis `agent`. Opsional: `timeout_s`, `max_output_bytes`, `approval` (`none` atau `required`) dan `not_after`.

Batas yang dipaksa worker:

- Job tidak pernah membawa command line atau path. Worker menyusun perintah sendiri dari config lokal dan menjalankannya tanpa shell; prompt menjadi satu argumen.
- Bawaannya hanya jenis `ees` dengan daftar perintah baca saja (`version`, `doctor`, `selftest`, `team`, `check`, `harness status`, `harness list`). Jenis `agent` mati sampai owner menambah profil agent.
- Nama proyek atau agent yang tidak ada di config, path keluar proyek, prompt yang diawali tanda hubung, deadline yang lewat, timeout atau ukuran output di luar batas: job ditolak dengan alasan tertulis.
- Approval hanya bisa diberikan di mesin worker. File apa pun di antrean tidak dihitung sebagai approval.
- Output dipotong ke bagian akhirnya sesuai batas, dan pola token yang umum disamarkan sebelum dikirim. Penyamaran ini jaring pengaman, bukan jaminan.
- Timeout dan file cancel menghentikan seluruh process group job. Job yang terputus karena worker mati dilaporkan gagal, tidak dijalankan ulang diam-diam.

Yang sudah diuji: 43 unit test di `tests/tools/test_worker.py` dengan remote git lokal dan agent tiruan (klaim, urutan, penolakan, timeout, cancel, approval, saklar stop, balapan push, redaksi). Yang belum: GitHub asli, laptop, WSL sebagai service dan coding agent asli. Semua itu NOT_RUN (gate A10 di [ACCEPTANCE.md](ACCEPTANCE.md)).

Uji pertama di laptop, setelah kit terpasang: buat repository privat kosong untuk antrean, jalankan `ees worker init`, `ees worker project`, lalu `ees worker submit --id uji-001 --kind ees --project <nama> -- version` dan `ees worker once`. Job pertama harus tidak berbahaya seperti ini.

## Alternatif yang dicatat di notes

- GitHub polling worker adalah alternatif lebih sederhana dari runner.
- Claude Remote Control, Claude cloud atau scheduled, Claude Channels, GitHub Copilot coding agent, dan Cursor Cloud Agents adalah fitur remote atau cloud yang dicatat sebagai opsi terpisah. Direct ClickUp drive, plan, API, atau self-hosted detail yang belum diverifikasi tetap **NOT VERIFIED**.
- MCP Agent Mail, Beads, `claude-squad`, agent-deck, A2A, dan Zed ACP bisa membantu koordinasi atau protokol. Mereka bukan pengganti private queue yang sudah aman, dan sebagian metadata atau maturity-nya masih NOT VERIFIED.
- Codex `mcp-server` dan standalone binary dicatat sudah removed. Codex app-server adalah experimental JSON-RPC, bukan MCP. Gemini CLI adalah MCP client; mode Gemini sebagai remote MCP server tidak ditemukan di notes.
- Desktop Commander punya akses terminal, process, filesystem search, dan edit atau diff yang luas. Jangan expose naked.

## Schema job

Semua field wajib divalidasi sebelum job masuk shell atau agent.

| Field | Isi dan aturan |
|---|---|
| unique id | ID unik dan immutable. Dipakai untuk claim, idempotency, result, dan retry. |
| prompt | Instruksi singkat yang tidak berisi secret. Size-limit dan validasi karakter atau format sebelum diteruskan. |
| repository and branch | Repository private yang di-allow-list dan branch target yang eksplisit. Jangan menerima repository arbitrary dari prompt. |
| allowed operations | Allow-list operasi, path, command, dan output type. Default deny. |
| approval flag | Boolean atau status eksplisit. Operasi irreversible wajib menunggu human approval. |
| deadline | Waktu deadline dengan timezone. Job expired tidak boleh mulai. |
| maximum runtime | Batas wall-clock worker. Timeout harus menghasilkan status terstruktur. |
| output size | Batas bytes atau characters untuk comment, artifact, dan log yang dikembalikan. |

## Siklus job

1. **Queued:** orchestrator menulis job valid ke private queue dengan unique id.
2. **Claimed:** worker polling melihat job yang belum diklaim, mengambil lock atau label, dan mencatat timestamp serta worker id.
3. **Validated:** worker mengecek repository, branch, allowed operations, approval flag, deadline, runtime, dan output limit. Job invalid berhenti tanpa shell.
4. **Running:** worker masuk ke EES project. Guard berlaku untuk tool call. Worker menyimpan log bounded, bukan secret.
5. **Approval pending:** bila operasi irreversible atau flag belum approved, worker mengembalikan status ini dan tidak menjalankan operasi.
6. **Succeeded:** worker menulis ringkasan pendek dan artifact reference sebagai comment, branch, PR, check run, atau status file.
7. **Failed:** worker menulis error terstruktur, root cause yang diketahui, dan langkah retry. Error jangan hanya berada di Actions log.
8. **Expired atau cancelled:** timeout atau kill switch menghentikan job dan menulis status. Retry memakai unique id yang sama dengan attempt baru, bukan job duplikat tanpa jejak.
9. **Observed:** ClickUp membaca result dan membuat status atau comment berikutnya. Result tersimpan tidak otomatis membangunkan chat.

## Safety rules

- Jangan taruh secret, token, private key, credential, atau browser profile di queue, issue, comment, branch, artifact, atau prompt.
- Operasi irreversible selalu butuh human approval yang tercatat. Worker tidak boleh menganggap prompt sebagai approval.
- Worker berjalan di dalam EES project, sehingga guard hook, sandbox, permission, dan aturan project tetap berlaku.
- Gunakan private repository saja. Jangan menerima public fork atau untrusted PR untuk runner laptop.
- Batasi repository, directory, command, runtime, output size, dan network scope. Default deny.
- Hasil harus terstruktur dan pendek. Simpan evidence di artifact atau branch yang private, bukan credential di log.
- Jangan expose unrestricted shell, Desktop Commander, atau Claude tool server langsung ke Internet.

## Limit dan hal yang belum diverifikasi

- Result yang tersimpan tidak membangunkan chat dengan sendirinya. Perlu polling, MCP read, Automation, atau Super Agent trigger.
- ClickUp external MCP membutuhkan public URL. Detail exact tool count, timeout, body size, dan external-server quota belum diverifikasi dari official source di notes.
- ClickUp memakai dynamic outbound IP, jadi IP allow-listing bukan kontrol yang bisa diandalkan untuk Brain atau Super Agent.
- Tunnel hanya transport. Authentication, OAuth, PKCE, issuer, audience, scope, rate limit, dan audit harus dibuat di application layer.
- WSL sleep, shutdown persistence, dan end-to-end latency belum diverifikasi.
- ClickUp webhook retry atau debounce dan exact Brain scheduling semantics belum diverifikasi.
- Interoperability OAuth real antara ClickUp dengan FastMCP, Cloudflare OAuth Provider, atau IdP yang disebut belum diuji.
- Apakah semua event GitHub yang dibuat OAuth-App token identik dengan event App atau PAT belum diverifikasi. Gunakan App atau PAT scoped dan test di private repository.
- Dokumen ini tidak menyatakan bahwa jalur mana pun sudah berjalan. Status semua integrasi laptop adalah NOT_RUN.

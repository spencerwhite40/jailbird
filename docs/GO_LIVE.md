# ARK Project — going live on the home server

Everything below runs on whichever machine is the home server today (the laptop now, the AI server later — moving
is copying the data folder, `jailbird where`, and running the Linux script there). Each step names the check that
proves it worked.

## 1. Server (10 minutes)

| OS | Command |
| --- | --- |
| Windows | `powershell -ExecutionPolicy Bypass -File backend\scripts\setup-windows.ps1 -Autostart` (then the firewall line it prints, in an admin PowerShell) |
| Linux | `bash backend/scripts/setup-linux.sh --service` |

Runs the tests (must pass), creates the data folder, home CA and owner token, publishes the ARK theme and agent to
the repo, registers the MCP server with Claude Code, and starts at logon/boot.
**Check:** `jailbird serve` running → `https://<server>:8443/v1/health` and `http://<server>:8080/repo/Release` load.

## 2. ARK app packages

Download the `ark-repo` artifact from the newest green run on GitHub Actions (backend workflow), unzip, then
`jailbird repo add <file.deb> --publish` for each `com.arkproject.app_*.deb`.
**Check:** `jailbird repo status` lists theme ×3, agent ×3, app ×2.

## 3. Vault

Copy the laptop's whole `Downloads\jailbird-toolbox` folder to the server (it holds `vault-upload`, the Legacy
Archives zips in `g3`, and the Procursus, Saurik and turdus merula snapshots), then
`jailbird vault import <folder> --dry-run` (read the report: mismatches are truncated/corrupt files to re-download),
then without `--dry-run`. Files are matched by SHA-256, so duplicates across subfolders are stored once.
**Check:** `jailbird vault verify` shows no corrupt blobs. Then let the server finish what a browser couldn't:
`repo_mirror` on `https://apt.saurik.com/` (see `toolbox/vault/pending_snapshots.json`) and the folders in
`toolbox/vault/legacy_archives_missing.json`.

## 4. First device

1. Add the repo in the device's package manager: `https://<server>:8443/repo/` (iOS 10+; trust the home CA first)
   or `http://<server>:8080/repo/` (Cydia, iOS 2–9).
2. Install **ARK Agent** (and **ARK** on iOS 7+ arm64 / 15+ rootless).
3. On the server: `jailbird device pair --name <name>` → code. On the device: `ark enroll <server> <code>`
   (or the ARK app's pair screen).
4. **Check:** `jailbird device list` shows it with model, iOS and battery; the Command Center
   (`jailbird desktop`) shows it.
5. Record the run: `jb_record_run` (MCP) or `toolbox/hosts/test_log.jsonl`.

## 5. Theme

`theme_push` (MCP) or the Command Center: source `themes/ark`, selector `all`. Enable "ARK" once in the device's
engine (the ARK app does WinterBoard/Anemone; SnowBoard: Settings > SnowBoard). **Check:** after the next
check-in, `ark status` on the device shows the theme; respring shows it.

## 6. Recurring jobs and host computers

Once one device is paired, turn on the jobs that protect the fleet with `jailbird schedules defaults` (the setup scripts already ran it; or MCP `schedule_add`, or the Command Center's
Claude pane):

| Job | Interval | Why |
| --- | --- | --- |
| `alerts` | 15 min | battery heat, held-at-full nodes, silent devices |
| `signing` | 60 min | a closing signing window is recorded and notified |
| `blobs` | 1440 min | SHSH blobs for every signed version, per device with an ECID on record (one `diag_full` over USB) |
| `routes` | 1440 min | a better jailbreak route after a toolbox update |
| `tools` | 720 min | a new release of any archived tool |
| `arkos` | 1 min | tells the person on call about new ARKOS open items, and everyone once one goes untaken |
| `backup` | 1440 min | copies the records (and on to the second drive when `backup_dir` is set) |
| `library` | 360 min | indexes new library files for Ask |

Register each computer that runs jailbreak tools with `host_add` (it prints the backend's public key and where
to put it), then `jb_prepare` can stage verified files on it. Pick a phone notification channel in
`settings.json` → `notify` (ntfy or a webhook); until then everything lands in the audit log.

## 7. ARKOS (what people see on a device)

ARKOS needs nothing installed on a device: open `http://<server>:8080/os/` in any browser on the home network (or
`https://<server>:8443/os/` on a device that trusts the home CA). Until the first person is added the site is in
open mode: anyone at home can write, signing with a typed name. Set it up from the server:

| Step | Command |
| --- | --- |
| Day 1 of the day log | `jailbird os day-one 2026-12-23` |
| Site name | `jailbird os site-name "Bear Run"` |
| First admin (asks for a PIN of 6+ digits) | `jailbird os person Sam --level admin --family` |
| Everyone else (PIN of 4+ digits) | `jailbird os person Ada --level full` |
| Children and guests (TALK, READ and SOS only, no PIN) | `jailbird os person Guest --level simple` |
| Library for Ask | put text, Markdown or HTML files in `<data>/library/`, then `jailbird library index` |
| A copy of the records | `jailbird backup` (nightly by the `backup` job; `jailbird restore <folder>` with the server stopped) |

Stock items, upkeep jobs and events are entered on the screens themselves (STORES → ADD ITEM, SITE → UPKEEP), or
with the `arkos_*` MCP tools. Sensor boards are added with `arkos_sensor_set`, which returns the token the board
sends with each reading to `POST /v1/reading`.
**Check:** `/os/` shows DAY 1, the people board lists everyone, and signing in on a phone shows that person's name
in the top corner.

## What's verified where

| Piece | Verified in this repo | Needs a real device |
| --- | --- | --- |
| Backend, signing, pairing, repo, theme push, vault | tests + CI on Windows/macOS/Linux, real dpkg/apt | — |
| `ark` agent | runs under dash against a live server in tests | launchd schedule, real iOS userland per era |
| ARK app + arkhelper | builds, links, signs (arm64) in CI | UI, setuid, uicache, SnowBoard enable |
| USB tools | against pymobiledevice3's own types | a plugged-in device |
| SSH remote | against a real SSH/SFTP server in tests | OpenSSH on the device |
| Firmware, blobs, scheduler | against a mock of the IPSW API and a stand-in tsschecker | Apple's live API, real tsschecker |
| Hosts, jb_prepare | SSH/SFTP stand-in, real 29 MB Aquila file hashed end to end | OpenSSH on Windows/macOS |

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

Copy the laptop's `jailbird-toolbox\vault-upload` folder to the server, then
`jailbird vault import <folder> --dry-run` (read the report: mismatches are truncated/corrupt files to re-download),
then without `--dry-run`. **Check:** `jailbird vault verify` → no corrupt blobs.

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

## What's verified where

| Piece | Verified in this repo | Needs a real device |
| --- | --- | --- |
| Backend, signing, pairing, repo, theme push, vault | tests + CI on Windows/macOS/Linux, real dpkg/apt | — |
| `ark` agent | runs under dash against a live server in tests | launchd schedule, real iOS userland per era |
| ARK app + arkhelper | builds, links, signs (arm64) in CI | UI, setuid, uicache, SnowBoard enable |
| USB tools | against pymobiledevice3's own types | a plugged-in device |
| SSH remote | against a real SSH/SFTP server in tests | OpenSSH on the device |

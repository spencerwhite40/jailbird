# Jailbird backend (Phase 1)

Home-hosted fleet registry for any jailbroken device: enrollment, signed check-in, health history,
and the Jailbird MCP server's `fleet_*` tools for Claude Code. Python 3.12 + FastAPI + SQLite, one process,
same code on Windows and Linux. Design rules: repo `CLAUDE.md`; full spec: the living spec doc.

## Run it

**Windows** (one time): `powershell -ExecutionPolicy Bypass -File backend\scripts\setup-windows.ps1 [-Autostart]`
**Linux / the AI server** (one time): `bash backend/scripts/setup-linux.sh [--service]`

Both: Python venv, tests (must pass), `jailbird init`, publish the ARK theme and agent into the repo, register the
MCP server with Claude Code, firewall guidance (home network only), and optionally start at logon / boot. Moving to
the AI server later = copy the data folder (`jailbird where`) and run the Linux script there.

**Pair a device:** `jailbird device pair --name ipad2` prints a one-time code; on the device (ARK Agent installed from
the repo): `ark enroll <server> <code>`. The ARK app packages are in the CI artifact `ark-repo`:
`jailbird repo add <file.deb> --publish`.
installs Python if needed, runs the tests, creates the data folder, home CA and first admin token
(Windows Credential Manager), and registers the MCP server with Claude Code. Then:
`backend\.venv\Scripts\jailbird.exe serve`.

**Linux / macOS:** `cd backend && python3 -m venv .venv && .venv/bin/pip install -e ".[test]" && .venv/bin/pytest -q && .venv/bin/jailbird init && .venv/bin/jailbird serve`,
then `claude mcp add jailbird --scope local -- "$(pwd)/.venv/bin/jailbird-mcp"` from the repo root.

Moving the server to another machine = copy the data folder (`jailbird where` prints it).

## Listeners
| Port | Protocol | Serves | For |
| --- | --- | --- | --- |
| 8443 | HTTPS (home CA) | everything | iOS 10+ devices, desktop app, MCP server |
| 8080 | plain HTTP | `/v1/health`, `/v1/checkin` only | devices on iOS 9 and below (can't validate modern TLS) |

Both accept loopback and private-network clients only.

## Enroll a device and check in
`jailbird device enroll "my-ipad" --udid <UDID>` prints the device id and its secret (once). The Hub app does
this itself from Phase 3. Until then, `tools/checkin_stub.py` does exactly what the Hub will do:
```
python tools/checkin_stub.py --url https://<server-ip>:8443 --cafile <data>/tls/ca.crt --device <id> --secret <secret> --os 15.7 --battery 80
python tools/checkin_stub.py --url http://<server-ip>:8080  --device <id> --secret <secret> --os 6.1.6
```
Signing ("JB1", in `jailbird_server/security.py`): HMAC-SHA256 with the device secret over
`JB1\nPOST\n/v1/checkin\n<unix ts>\n<nonce>\n<sha256(body)>`, headers `X-Jailbird-Device/-Timestamp/-Nonce/-Signature`.
Requests outside a 5-minute window or with a reused nonce are rejected; a check-in reporting a different
UDID than the one enrolled is rejected.

## MCP tools (Phase 1, read-only)
`fleet_list(select)`, `fleet_get(device)`, `fleet_select(select)`, `fleet_health_history(device, days)`.
Selector syntax: `platform=ios chip=A9 os>=13 os<15`, `name~iPad*`, `seen_within=1d`, `all`.

## API (HTTPS, `Authorization: Bearer <admin token>`)
`POST /v1/admin/devices` enroll · `GET /v1/admin/devices?select=` · `GET /v1/admin/devices/{id|name}` ·
`GET /v1/admin/devices/{id}/history?days=` · `POST /v1/admin/devices/{id}/revoke` · `POST /v1/admin/devices/{id}/rotate` ·
`GET /v1/admin/audit` · `GET /v1/health` (no auth). Interactive docs at `https://<server>:8443/docs`.

#!/usr/bin/env bash
# ARK Project backend (jailbird): one-time setup on Linux, e.g. the home AI server. Same code as on Windows.
#   bash backend/scripts/setup-linux.sh [--service]
#   --service   install a systemd service so the backend runs at boot (asks for sudo once)
set -euo pipefail
BACKEND="$(cd "$(dirname "$0")/.." && pwd)"; REPO="$(dirname "$BACKEND")"; cd "$BACKEND"
SERVICE=0; [ "${1:-}" = "--service" ] && SERVICE=1

PY=""
for c in python3.13 python3.12 python3; do
  if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3,12) else 1)'; then PY=$c; break; fi
done
[ -n "$PY" ] || { echo "Python 3.12+ is required (e.g. sudo apt install python3.12 python3.12-venv)"; exit 1; }
echo "Python: $($PY --version)"

[ -d .venv ] || "$PY" -m venv .venv
.venv/bin/python -m pip install --upgrade pip --quiet
.venv/bin/python -m pip install -e ".[test,usb]" --quiet
.venv/bin/python -m pytest -q || { echo "Tests failed - not continuing."; exit 1; }

JB="$BACKEND/.venv/bin/jailbird"
"$JB" init
for src in themes/ark hub/agent; do
  [ -d "$REPO/$src" ] && "$JB" repo build "$REPO/$src" --publish > /dev/null && echo "Repo: published $src"
done
"$JB" schedules defaults   # alerts, signing watch, blobs, better routes, tool releases
echo "ARK app packages come from the CI artifact 'ark-repo':  $JB repo add <file.deb> --publish"

if command -v claude >/dev/null; then
  (cd "$REPO" && claude mcp remove jailbird --scope local >/dev/null 2>&1 || true
   claude mcp add jailbird --scope local -- "$BACKEND/.venv/bin/jailbird-mcp")
  echo "Claude Code: jailbird MCP server registered for this repo."
else
  echo "Claude Code not found. Later, in the repo folder:  claude mcp add jailbird --scope local -- $BACKEND/.venv/bin/jailbird-mcp"
fi

if command -v ufw >/dev/null && sudo -n true 2>/dev/null; then
  for net in 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16; do
    sudo ufw allow from "$net" to any port 8443,8080 proto tcp >/dev/null
  done
  echo "Firewall (ufw): 8443/8080 open to private networks only."
else
  echo "Firewall: allow TCP 8443 and 8080 from your home network only (ufw: sudo ufw allow from 192.168.0.0/16 to any port 8443,8080 proto tcp)."
fi

if [ "$SERVICE" = 1 ]; then
  DATA="$("$JB" where)"
  sudo tee /etc/systemd/system/ark-backend.service > /dev/null <<UNIT
[Unit]
Description=ARK Project backend (jailbird)
After=network-online.target
Wants=network-online.target

[Service]
User=$(id -un)
Environment=JAILBIRD_DATA=$DATA
ExecStart=$JB serve
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
  sudo systemctl daemon-reload && sudo systemctl enable --now ark-backend.service
  echo "Service: ark-backend runs at boot (systemctl status ark-backend)."
fi
echo
echo "Start the server now:  $JB serve"
echo "Pair a device:         $JB device pair --name <name>   (then on the device: ark enroll <this machine> <code>)"

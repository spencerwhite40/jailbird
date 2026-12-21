#!/bin/sh
# Jailbird host probe (macOS / Linux). Read-only: changes nothing.
# Run:  sh host_probe.sh > host_profile.json
# Output: one JSON object describing this computer for the environment resolver (resolve_env.py).
# POSIX sh on purpose: must run on old macOS (10.6+) and minimal live-USB Linux.

esc() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g' | tr '\n' ' '; }
has() { command -v "$1" >/dev/null 2>&1 && echo true || echo false; }

OS=$(uname -s); ARCH=$(uname -m)
if [ "$OS" = "Darwin" ]; then
  HOST=macos
  OSVER=$(sw_vers -productVersion 2>/dev/null)
  CPU=$(sysctl -n machdep.cpu.brand_string 2>/dev/null)
  [ -z "$CPU" ] && CPU=$(sysctl -n hw.model 2>/dev/null)
  # 32-bit Intel apps run only on Intel Macs up to 10.14 Mojave
  MAJ=$(echo "$OSVER" | cut -d. -f1); MIN=$(echo "$OSVER" | cut -d. -f2)
  if [ "$ARCH" = "x86_64" ] && { [ "$MAJ" = "10" ] && [ "$MIN" -le 14 ]; }; then I386=true; else I386=false; fi
  ROSETTA=false; [ "$ARCH" = "arm64" ] && /usr/bin/pgrep -q oahd 2>/dev/null && ROSETTA=true
  USBDUMP=$(system_profiler SPUSBDataType 2>/dev/null | grep -iE 'Product ID|Vendor ID|^ {4,}[A-Za-z].*:$' | tr -s ' ' | head -200)
  GATEKEEPER=$(spctl --status 2>/dev/null)
else
  HOST=linux
  OSVER=$( (. /etc/os-release 2>/dev/null; echo "$PRETTY_NAME") )
  CPU=$(grep -m1 'model name' /proc/cpuinfo 2>/dev/null | cut -d: -f2-)
  I386=false; ROSETTA=false; GATEKEEPER=""
  USBDUMP=$(lsusb 2>/dev/null)
  VIRT=$(systemd-detect-virt 2>/dev/null || echo unknown)
fi

case "$CPU" in *AMD*|*Ryzen*) VENDOR=amd;; *Intel*) VENDOR=intel;; *Apple*) VENDOR=apple;; *) VENDOR=unknown;; esac

# Apple device mode from USB: VID 05ac, PID 1227 DFU, 1281 Recovery, 12xx normal
MODE=none
echo "$USBDUMP" | grep -qiE '05ac:1227|0x1227' && MODE=DFU
echo "$USBDUMP" | grep -qiE '05ac:1281|0x1281' && MODE=Recovery
[ "$MODE" = none ] && echo "$USBDUMP" | grep -qiE '05ac:12[0-9a-f]{2}|0x12[0-9a-f]{2}' && MODE=Normal

cat <<EOF
{
  "probe_version": 1,
  "host_os": "$HOST",
  "os_version": "$(esc "$OSVER")",
  "arch": "$ARCH",
  "cpu_vendor": "$VENDOR",
  "cpu_name": "$(esc "$CPU")",
  "can_run_i386_mac_apps": $I386,
  "rosetta_running": $ROSETTA,
  "virtualization": "$(esc "${VIRT:-}")",
  "gatekeeper": "$(esc "$GATEKEEPER")",
  "apple_device_mode": "$MODE",
  "tools": {
    "ideviceinfo": $(has ideviceinfo), "irecovery": $(has irecovery), "iproxy": $(has iproxy),
    "python3": $(has python3), "python2": $(has python2), "java": $(has java),
    "palera1n": $(has palera1n), "gaster": $(has gaster), "futurerestore": $(has futurerestore)
  },
  "usb_dump": "$(esc "$USBDUMP")",
  "probed_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

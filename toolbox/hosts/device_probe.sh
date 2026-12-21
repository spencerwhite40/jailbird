#!/usr/bin/env bash
# Jailbird device probe: read everything the recipe/route/env resolvers need from the
# plugged-in device, in whatever mode it is in. Read-only: never changes the device.
#
# Needs libimobiledevice (ideviceinfo, ideviceinstaller) and libirecovery (irecovery).
# Optional: tsschecker (live signing check + blob saving is a separate, explicit step).
# Detection logic mirrors Legacy iOS Kit's restore.sh (device_get_info / device_manufacturing).
#
# Usage: ./device_probe.sh > device_state.json
set -u
have() { command -v "$1" >/dev/null 2>&1; }
j() { printf '%s' "${1:-}" | sed 's/\\/\\\\/g; s/"/\\"/g' | tr -d '\r' | tr '\n' ' '; }
kv() { echo "$1" | awk -v k="$2" -F': ' '$1==k {print $2; exit}'; }

MODE=none; IDI=""; IDI2=""; IRQ=""
if have ideviceinfo; then
  IDI=$(ideviceinfo -s 2>/dev/null) && MODE=Normal
  IDI2=$(ideviceinfo 2>/dev/null) && MODE=Normal
fi
if [ "$MODE" = none ] && have irecovery; then
  IRQ=$(irecovery -q 2>/dev/null)
  M=$(echo "$IRQ" | awk -F': ' '/^MODE/ {print $2}')
  [ -n "$M" ] && MODE="$M"            # Recovery, DFU, WTF
fi

TYPE=""; ECID=""; MODEL=""; VERS=""; BUILD=""; NEWBR=unknown; PWND=""; SRTG=""; CPID=""; BDID=""
SERIAL=""; ACT=""; PASS=""; DISKFREE=""; DISKTOTAL=""; BATT=""; CHARGING=""; MODELNUM=""; IBOOT=""; PROTO=""
case "$MODE" in
  Normal)
    ALL="$IDI
$IDI2"
    TYPE=$(kv "$ALL" ProductType); ECID=$(kv "$ALL" UniqueChipID); MODEL=$(kv "$ALL" HardwareModel)
    VERS=$(kv "$ALL" ProductVersion); BUILD=$(kv "$ALL" BuildVersion); SERIAL=$(kv "$ALL" SerialNumber)
    ACT=$(kv "$ALL" ActivationState); MODELNUM=$(kv "$ALL" ModelNumber); IBOOT=$(kv "$ALL" FirmwareVersion)
    PROTO=$(kv "$ALL" ProtocolVersion); CPID=$(kv "$ALL" ChipID); BDID=$(kv "$ALL" BoardId)
    PASS=$(ideviceinfo -k PasswordProtected 2>/dev/null)                       # verify on first real run
    DISKFREE=$(ideviceinfo -q com.apple.disk_usage -k AmountDataAvailable 2>/dev/null)
    DISKTOTAL=$(ideviceinfo -q com.apple.disk_usage -k TotalDataCapacity 2>/dev/null)
    BATT=$(ideviceinfo -q com.apple.mobile.battery -k BatteryCurrentCapacity 2>/dev/null)
    CHARGING=$(ideviceinfo -q com.apple.mobile.battery -k BatteryIsCharging 2>/dev/null)
    # bootrom revision (normal mode): iPod touch 2 "MC" model numbers are new bootrom
    [ "$TYPE" = "iPod2,1" ] && { echo "$MODELNUM" | grep -q C && NEWBR=new || NEWBR=old; }
    # iPhone 3GS: from serial week/year (Legacy iOS Kit rule): 2009 wk>=46 or later year = new, wk 40-45 = gray
    if [ "$TYPE" = "iPhone2,1" ] && [ -n "$SERIAL" ]; then
      Y=$(( $(echo "$SERIAL" | cut -c3) + 2010 )); [ "$Y" = 2019 ] && Y=2009
      W=$(echo "$SERIAL" | cut -c4-5 | sed 's/^0//')
      if [ "$Y" != 2009 ] || [ "${W:-0}" -ge 46 ]; then NEWBR=new
      elif [ "${W:-0}" -ge 40 ]; then NEWBR=gray_area_enter_dfu_to_check
      else NEWBR=old; fi
    fi
    ;;
  DFU|Recovery|WTF)
    TYPE=$(kv "$IRQ" PRODUCT); MODEL=$(kv "$IRQ" MODEL); PWND=$(kv "$IRQ" PWND); SRTG=$(kv "$IRQ" SRTG)
    CPID=$(kv "$IRQ" CPID); BDID=$(kv "$IRQ" BDID); SERIAL=$(kv "$IRQ" SRNM)
    HEX=$(kv "$IRQ" ECID); [ -n "$HEX" ] && ECID=$(printf '%d' "$HEX" 2>/dev/null)
    [ "$TYPE" = "iPhone2,1" ] && { echo "$IRQ" | grep -q '359.3.2' && NEWBR=new || NEWBR=old; }
    [ "$TYPE" = "iPod2,1" ] && [ "$MODE" = DFU ] && { echo "$IRQ" | grep -q '240.5.1' && NEWBR=new || NEWBR=old; }
    [ "$MODE" = Recovery ] && IBOOT=$(echo "/exit" | irecovery -s 2>/dev/null | grep -a "iBoot-" | awk '{print $3}' | head -1)
    ;;
esac

# jailbreak state (normal mode only): look for package managers / jailbreak apps
JB=""
if [ "$MODE" = Normal ] && have ideviceinstaller; then
  APPS=$(ideviceinstaller -l -o list_all 2>/dev/null || ideviceinstaller -l 2>/dev/null)
  for b in com.saurik.Cydia org.coolstar.SileoStore xyz.willy.Zebra com.opa334.Dopamine com.opa334.TrollStore \
           com.tihmstar.phoenix org.coolstar.electra science.xnu.undecimus com.odysseyteam.taurine; do
    echo "$APPS" | grep -q "$b" && JB="$JB $b"
  done
fi

cat <<EOF
{
  "probe_version": 1,
  "mode": "$(j "$MODE")",
  "identifier": "$(j "$TYPE")",
  "board": "$(j "$MODEL")",
  "chip_id": "$(j "$CPID")",
  "board_id": "$(j "$BDID")",
  "ecid": "$(j "$ECID")",
  "ios_version": "$(j "$VERS")",
  "build": "$(j "$BUILD")",
  "iboot": "$(j "$IBOOT")",
  "bootrom_tag": "$(j "$SRTG")",
  "pwned": "$(j "$PWND")",
  "bootrom_revision": "$(j "$NEWBR")",
  "activation_state": "$(j "$ACT")",
  "passcode_set": "$(j "$PASS")",
  "disk_free_bytes": "$(j "$DISKFREE")",
  "disk_total_bytes": "$(j "$DISKTOTAL")",
  "battery_percent": "$(j "$BATT")",
  "battery_charging": "$(j "$CHARGING")",
  "model_number": "$(j "$MODELNUM")",
  "lockdown_protocol": "$(j "$PROTO")",
  "jailbreak_apps_found": "$(j "${JB# }")",
  "probed_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
EOF

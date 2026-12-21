# Device probe spec: what the hub reads off a plugged-in device

`device_probe.sh` reads the device (read-only) in whatever mode it's in. `plan_for_device.py` takes that
plus a host profile and produces the full plan. Detection logic follows Legacy iOS Kit's `restore.sh`
(`device_get_info`, `device_manufacturing`), the most battle-tested open implementation.

## End-to-end flow

```
device_probe.sh  ──►  device_state.json ─┐
host_probe.ps1 / .sh ► host_profile.json ┼─► plan_for_device.py
                                         │      1. matrix row (identifier + build)
                                         │      2. stay vs restore route (row.plan)
                                         │      3. A5 not jailbroken + route? → jailbreak current iOS first (kDFU)
                                         │      4. recipe scoped to identifier+build (recipes.json)
                                         │      5. guide variant for this iOS / chip / host OS
                                         └──►   6. environment plan + fallback ladder (resolve_env.py)
```

## Fields

| Field | Normal mode (ideviceinfo) | Recovery / DFU / WTF (irecovery -q) | Used for |
|---|---|---|---|
| mode | ideviceinfo succeeds | `MODE:` | which fields are readable; DFU/WTF = ready for pwn |
| identifier | `ProductType` | `PRODUCT` | matrix key |
| build | `BuildVersion` | not readable (Recovery shows iBoot only) | matrix key; boot Normal to read it |
| ios_version | `ProductVersion` | | guide variant selection |
| board | `HardwareModel` | `MODEL` | boardconfig for tsschecker / restores |
| chip_id | `ChipID` | `CPID` | A5 variant 8940/8942/8945 (which checkm8-a5 firmware); A9 Samsung/TSMC |
| ecid | `UniqueChipID` | `ECID` (hex → decimal) | saving / finding SHSH blobs |
| bootrom_revision | iPod2,1: `ModelNumber` contains C = new; iPhone2,1: serial week/year | iPhone2,1: output contains `359.3.2` = new; iPod2,1 (DFU only): `240.5.1` = new | untethered vs tethered on 3GS / iPod touch 2 |
| bootrom_tag | | `SRTG` | S5L8900 (2G/3G/touch 1) shows WTF mode; needs Pwnage 2.0 WTF patch |
| pwned | | `PWND` | already in pwnDFU (skip the exploit step) |
| iboot | `FirmwareVersion` | Recovery: `irecovery -s` "/exit" banner | sanity check on version |
| activation_state | `ActivationState` | | jailbreaks don't bypass activation |
| passcode_set | `PasswordProtected` (verify key on first run) | | must be off; A10/A11 iOS 16 palera1n blocker |
| disk_free_bytes | `-q com.apple.disk_usage AmountDataAvailable` | | palera1n semi-tethered fakefs needs 5-10 GB |
| battery_percent / charging | `-q com.apple.mobile.battery` | | low + not charging = stop |
| jailbreak_apps_found | `ideviceinstaller -l`: Cydia, Sileo, Zebra, Dopamine, TrollStore, Phœnix, Electra, unc0ver, Taurine bundle IDs | | already jailbroken → kDFU for A5, save onboard blobs |

## Not readable from the device (ask the person or check the vault)

- **Find My / Activation Lock owner** (turn off before any restore)
- **Saved SHSH blobs:** look up by ECID in the vault; save new ones with `tsschecker -e <ECID> -d <identifier> -B <board> -s` while versions are signed
- **Live signing status:** `tsschecker -d <identifier> -i <version>` (the matrix only has a snapshot)
- **Cable type actually in use** (USB-C to Lightning fails at DFU)

## Not verified yet

`device_probe.sh` passes a syntax check but hasn't run against a real device. Field names come from
Legacy iOS Kit's usage (verified there); `PasswordProtected` is the one key not used by Legacy iOS Kit,
so confirm it on the first run (Phase 1 of TEST_PLAN.md).

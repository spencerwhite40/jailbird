# Plan for iPad 2 Wi-Fi (iPad2,1) on iOS 9.3.5 (13G36), host: MacBook Air 2013/14 (macOS 10.12.6)

**Plan:** ota_downgrade to iOS 8.4.1 (12H321), then **Carbon** (untethered). Restoring wipes the device. Firmware: https://secure-appldnld.apple.com/ios8.4.1/031-31231-20150812-751BEF2C-3C8F-11E5-94D1-BB1A3A53DB92/iPad2,1_8.4.1_12H321_Restore.ipsw

**From the device:**
- A5 chip variant 8940 (iPhone 4S, iPad 2 except iPad2,4): flash the matching checkm8-a5 UF2 if a Pi Pico is needed. _[documented]_
- Battery at 35% and not charging: plug into power before any run. _[observed]_
- ECID 1234567890: use it to save SHSH blobs for currently signed versions (tsschecker -e 1234567890 -d iPad2,1 -s) and to look up any blobs already in the vault. _[documented]_

## Pre-Jailbreak (To Reach Kdfu, No Pi Pico Needed): Carbon
### jb-carbon-using-carbon on MacBook Air 2013/14 (macOS 10.12.6) for iPad2,1
Runnable as-is: **yes**
Guide variant: default
**Setup (in order)**
1. Safari-based: the device must reach the exploit page. For devices kept offline, host the page on the LAN and point the device at it (unverified: some pages fetch extra payloads from the internet). _[unverified; ios.cfw.guide + our offline-fleet plan]_
2. Keep the device on USB power the whole run; old batteries die mid-run. _[observed; Spencer's runs, Dec 2026 (iPod touch 4 battery)]_
3. Turn off passcode and Find My on the device before starting; keep it unlocked on the home screen for normal-mode tools. _[documented; ios.cfw.guide]_
4. Verify every tool file against manifest.json SHA-256 before running it. _[documented; jailbird toolbox rule]_
**If it fails, try next**
1. Pick the next recipe for this device+iOS from jailbreak_matrix.json `alternatives` (same or next tier). _[documented; jailbreak_matrix.json]_
2. Or take a restore route from paths_by_device.json to a version with an easier recipe. _[documented; paths_by_device.json]_

A5 restore routes need kDFU or a Pi Pico. Jailbreaking the current iOS first unlocks kDFU (Legacy iOS Kit: Enter kDFU Mode).

## Restore: ota_downgrade
### route-ota-downgrade-ota-downgrade on MacBook Air 2013/14 (macOS 10.12.6) for iPad2,1
Runnable as-is: **yes**
Guide variant: n/a (no variant matched this iOS/chip/host exactly: review)
**Setup (in order)**
1. Old macOS: before running, confirm this build supports it: `otool -l <binary> | grep -A3 -E 'LC_BUILD_VERSION|LC_VERSION_MIN_MACOSX'` shows the minimum macOS. If it's newer than this Mac, use an older release of the tool or another host. (Legacy iOS Kit states macOS 10.11+.) _[unverified; binary metadata; Legacy iOS Kit README]_
2. Unsigned old tools: right-click > Open, or `sudo xattr -c <tool folder>/*` if macOS says the developer can't be verified. _[documented; ios.cfw.guide p0sixspwn/palera1n guides]_
3. Cable: MFi-certified 30-pin to USB-A; plug into a USB 2.0 or 3.0 port directly on the machine, not a front-panel or unpowered hub. _[documented; Legacy iOS Kit wiki/Troubleshooting; ios.cfw.guide]_
4. A5(X) can't be pwned from a computer alone. Preferred: if the device is currently jailbroken, enter kDFU mode (Legacy iOS Kit 'Enter kDFU Mode', or kDFUApp on iOS 6.0-9.3.6) - no extra hardware. _[documented; Legacy iOS Kit wiki/checkm8-a5; Legacy iOS Kit wiki/Troubleshooting]_
5. Otherwise (and always for tethered boots): Raspberry Pi Pico (RP2040, micro-USB, not Pico 2) flashed with the checkm8-a5 UF2 for this chip (8940 / 8942 / 8945) + OTG Y-cable. _[documented; Legacy iOS Kit wiki/checkm8-a5]_
6. Keep the device on USB power the whole run; old batteries die mid-run. _[observed; Spencer's runs, Dec 2026 (iPod touch 4 battery)]_
7. Turn off passcode and Find My on the device before starting; keep it unlocked on the home screen for normal-mode tools. _[documented; ios.cfw.guide]_
8. Verify every tool file against manifest.json SHA-256 before running it. _[documented; jailbird toolbox rule]_
**At the device**
1. Put the device in DFU: Hold Power + Home ~10s, release Power, keep Home ~10s (screen stays black) _[documented; Apple DFU procedure]_
**If it fails, try next**
1. Pick the next recipe for this device+iOS from jailbreak_matrix.json `alternatives` (same or next tier). _[documented; jailbreak_matrix.json]_
2. Or take a restore route from paths_by_device.json to a version with an easier recipe. _[documented; paths_by_device.json]_


## Jailbreak: Carbon
### jb-carbon-using-carbon on MacBook Air 2013/14 (macOS 10.12.6) for iPad2,1
Runnable as-is: **yes**
Guide variant: default
**Setup (in order)**
1. Safari-based: the device must reach the exploit page. For devices kept offline, host the page on the LAN and point the device at it (unverified: some pages fetch extra payloads from the internet). _[unverified; ios.cfw.guide + our offline-fleet plan]_
2. Keep the device on USB power the whole run; old batteries die mid-run. _[observed; Spencer's runs, Dec 2026 (iPod touch 4 battery)]_
3. Turn off passcode and Find My on the device before starting; keep it unlocked on the home screen for normal-mode tools. _[documented; ios.cfw.guide]_
4. Verify every tool file against manifest.json SHA-256 before running it. _[documented; jailbird toolbox rule]_
**If it fails, try next**
1. Pick the next recipe for this device+iOS from jailbreak_matrix.json `alternatives` (same or next tier). _[documented; jailbreak_matrix.json]_
2. Or take a restore route from paths_by_device.json to a version with an easier recipe. _[documented; paths_by_device.json]_



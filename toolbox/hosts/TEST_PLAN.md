# Test plan: building the perfect environment, assuming the first tries fail

The resolver (`resolve_env.py`) turns host + recipe + device into setup steps and a fallback ladder.
Most of its rules are **documented** (from the tools' own guides) but not yet **observed** on Spencer's
hardware. This plan turns them into observed facts, cheapest and safest first, so that when something
fails we know *which layer* failed instead of re-guessing everything.

## The layers (test bottom-up, never skip one)

| Layer | Question | Risk to device | What fails here |
|---|---|---|---|
| 0. Host | What exactly is this computer? | none | wrong assumption about CPU (AMD), macOS version, iTunes version |
| 1. Detection | Does the host see the device in Normal / Recovery / DFU? | none | cable, port, USB controller, Windows drivers (our 3G-on-Windows DFU failure lives here) |
| 2. Exploit entry | Can the host put the device in pwnDFU / kDFU? | none (reboot clears it) | AMD USB, Linux A6/A7 pwn rate, Apple Silicon replug, A5 needs hardware |
| 3. Tool run | Does the jailbreak tool itself run and finish? | low (semi-untethered: reboot undoes) to medium (untethered can bootloop) | old iTunes, compat mode, 32-bit binary, Gatekeeper, Defender, sideload signing |
| 4. Restore route | Does the downgrade/upgrade restore work? | high: wipes the device | blobs, SEP, signing window, hardware revision limits |

A layer-3 failure is only meaningful once layers 0-2 passed on that host+device+cable. That is the
single biggest time saver: most "the jailbreak failed" problems are layer-1 or layer-2 problems.

## Phase 0: profile every host (10 minutes, no device)

1. Windows tower and Galaxy Book: `powershell -ExecutionPolicy Bypass -File host_probe.ps1 > profiles/<name>.json`
2. MacBook Air: `sh host_probe.sh > profiles/macbook-air-10.12.6.json`
3. Commit the profiles. Replace the `assumed` ones in `profiles/`.

Biggest unknowns this answers:
- **Tower CPU and USB controller vendor.** AMD means checkm8 tools are likely to fail there (documented). If AMD, a PCIe USB card with an Intel/ASMedia/Renesas controller is the documented fix.
- **Tower's current iTunes / Apple Mobile Device Support versions** after the p0sixspwn swap. This is also where the missing details of the Dec 20 run live; also copy `%APPDATA%\Microsoft\Windows\PowerShell\PSReadLine\ConsoleHost_history.txt` into `observed/tower-2026-12-20-history.txt` so the p0sixspwn skill's CONFIRM lines get filled in.
- **Air: can modern tools run on 10.12.6?** For palera1n, Legacy iOS Kit, turdus merula, gaster: `otool -l <binary> | grep -A3 -E 'LC_BUILD_VERSION|LC_VERSION_MIN_MACOSX'`. Record the minimum macOS of each.

## Phase 1: detection matrix (no exploit, no risk)

For every host × every device on hand × each cable you own:
1. Normal mode: does `ideviceinfo` (Mac/Linux) or the probe's `apple_usb_devices` (Windows) see it?
2. Recovery mode: does `irecovery -q` / probe show `Recovery`?
3. DFU mode (use `dfu_buttons` from the resolver's device traits): does it show `DFU` (PID 1227)? Count tries to catch it.

Record each cell in `test_log.jsonl` (format below). Expected outcomes to confirm or kill:
- Windows needs desktop-iTunes drivers for Normal/Recovery (documented).
- Windows DFU detection for limera1n-era devices may be unreliable; the Mac caught the 3G when Windows didn't (observed once).
- USB-C to Lightning cables fail at DFU; USB-A to Lightning works (documented).

## Phase 2: exploit entry (resets on reboot)

Devices on hand cover every bootrom class worth testing:
| Class | Devices to test with | Test |
|---|---|---|
| limera1n (A4 and older) | iPod touch 4, iPhone 4, iPhone 3G | Legacy iOS Kit pwnDFU on Mac/Linux |
| checkm8 needs hardware (A5) | iPad 2 | kDFU from jailbroken state, or Pi Pico RP2040 |
| checkm8 from host (A6-A11) | iPhone SE 1st gen (A9) | `gaster pwn` or palera1n's DFU stage, 5 attempts per host |
| usbliter8 (A12/A13) | iPhone 11 Pro | only if an RP2350 board is bought; otherwise skip |

Run 5 attempts per host. Success rate per host is the result, not a single pass/fail. If a host is
below 3/5, walk the resolver's ladder one rung at a time (port → cable → USB 2/3 → hub/dock → live USB
→ other host → iOS-device pwning) and log which rung fixed it.

## Phase 3: full jailbreak runs (least destructive first)

1. Semi-untethered app-based (reboot undoes it): e.g. Dopamine via TrollStore on the SE if its iOS is 15.x.
2. Safari-based (on-device only): tests whether the device can reach the exploit page; test the LAN-hosted variant here, since the fleet is meant to stay offline.
3. Untethered computer-based (can bootloop): p0sixspwn-style runs; have a restore path ready first.

## Phase 4: restore routes (wipes the device)

Only after Phase 2 passed for that host+device. Save SHSH blobs first for anything currently signed.
Start with routes that need nothing (OTA-signed restore, DRA v6), then blob routes, then tethered.

## How to log an attempt (test_log.jsonl, one JSON object per line)

```json
{"at":"2026-12-21T02:10:00-05:00","layer":2,"host_profile":"tower-windows","device":"iPhone8,4","build":"19H384",
 "recipe":"jb-palera1n-installing-palera1n","variant":"Linux live USB","attempt":3,"ladder_rung":"usb_port_switch",
 "cable":"USB-A to Lightning, MFi","port":"rear USB 2.0","result":"fail","signature":"Device not found in DFU",
 "error_text":"<exact text>","minutes":4,"notes":""}
```

## Failure signature → next rung

| Signature | Layer | Most likely cause | Next rung |
|---|---|---|---|
| Device never shows in DFU (screen black, nothing detected) | 1 | DFU timing, cable, port, Windows driver | redo buttons counting seconds; USB-A cable; rear port; try the Mac |
| Shows in DFU, pwn fails repeatedly | 2 | AMD USB controller; Linux A6/A7; Apple Silicon dongle | PCIe USB card; macOS for the pwn; dock not dongle; iOS-device pwning |
| "Checkmate!" then hangs (Apple Silicon) | 2 | USB-C re-enumeration | unplug and replug the device (documented) |
| Tool opens but doesn't see device (Windows) | 3 | wrong iTunes / missing Apple driver / Store iTunes | iTunes swap per recipe; try the 32-bit installer of the same version (unverified) |
| Tool won't launch on Windows | 3 | compat mode / Defender | XP SP3 compat + admin; Defender folder exclusion, re-verify SHA-256 |
| "can't be opened / developer cannot be verified" (macOS) | 3 | Gatekeeper quarantine | right-click Open or `xattr -c` |
| App won't launch on macOS 10.15+ / Apple Silicon | 3 | 32-bit binary | Intel Mac on 10.14 or older, or the tool's patched/Windows variant |
| Sideloaded app stops opening after a week | 3 | free Apple ID cert expired | re-sign, or TrollStore where iOS allows |
| Restore error "Unable to find AppleNANDFTL" | 4 | hardware revision too new for that iOS | pick a newer target version |
| iPhone 4S stuck in DFU during DRA v6 | 4 | unit can't run iOS 6 | test a 6.1.3 restore first; skip DRA v6 for that unit |

Each rung that fixes something gets recorded with `confidence: observed` in the resolver rules, and
rungs that never work on Spencer's hardware get demoted. After a few sessions the ladder order is
fitted to his actual machines instead of community averages.

# Toolbox coverage matrix

Built top-down: every device Spencer owns → its best jailbreak path → the exact
files that path needs → whether the toolbox has them. This file is the source of
truth for "what's missing." `manifest.json` records what's *in* the toolbox; this
records what *should* be. Update both together.

Jailbreak types (so the table isn't ambiguous):
- **Untethered:** survives reboot, nothing to do.
- **Semi-untethered:** after reboot, tap the jailbreak app on the device. No computer.
- **Semi-tethered:** after reboot, plug into a computer and re-run the tool.

checkra1n and palera1n are **semi-tethered**. Dopamine, Phoenix, unc0ver,
Odyssey, Taurine are **semi-untethered**. p0sixspwn, daibutsu, Pangu 7, redsn0w
(on iPhone 3G) are **untethered**.

## Device matrix (as of 2026-12-20)

| Device | Chip | Current iOS | Best path (most permanent first) | Files needed | In toolbox? |
|---|---|---|---|---|---|
| iPod touch 4th gen | A4 | 6.1.6 (done) | p0sixspwn, untethered | p0sixspwn 1.0.8 | **Yes** |
| iPad 2 | A5 | **unknown**: need version + model (iPad2,1-2,4) | Downgrade to 8.4.1 via OTA (still signed for A5) → daibutsu, **untethered**. Fallback if left on 9.3.5/9.3.6: Phoenix, semi-untethered. | Legacy-iOS-Kit (handles downgrade + jailbreak); Phoenix IPA as fallback | No |
| iPhone SE 1st gen (A1723) | A9 | **unknown**: need version | iOS 15.0-15.8.x: **Dopamine**, semi-untethered (permasign with TrollStore). iOS 13.x: Odyssey/unc0ver, semi-untethered. Fallback any version: palera1n (15+) or checkra1n (12-14.8.1), semi-tethered. | Dopamine 3.x (.ipa/.tipa), TrollStore/TrollInstallerX; palera1n prebuilt binary; checkra1n 0.12.4 | Partial: palera1n source only |
| iPhone 11 Pro | A13 | 18.x (Dopamine-supported) | Dopamine 3.x, semi-untethered (A12/A13 covered 15.0-18.7.1 and 26.0-26.0.1) | Dopamine 3.x .ipa + a sideloader | No (Drive copy blocked; GitHub copy available) |
| iPhone 11 | A13 | 18.x | Same as 11 Pro | Same file | No |
| iPhone 4 | A4 | **unknown** | 7.1.x: Pangu, untethered. 6.1.3-6.1.6: p0sixspwn, untethered. Legacy-iOS-Kit covers all of it. | Legacy-iOS-Kit | Partial: p0sixspwn only |
| iPhone 3G | S5L8900 | **unknown** (max 4.2.1) | redsn0w, untethered (3G is untethered on every bootrom) | Legacy-iOS-Kit, or redsn0w 0.9.6rc8+ | No |
| iPod nano 6th gen | n/a | n/a | No public jailbreak. Not iOS. | none | n/a |
| iPhone 16 Pro Max | A18 Pro | 27.x | No public jailbreak (daily driver, on hold) | none | n/a |

## Tools to source, by priority

Official GitHub release, reachable from Spencer's PC:
1. **Dopamine 3.0.13** `.ipa` + `.tipa` (55.4MB each), opa334/Dopamine. Covers SE, 11, 11 Pro.
2. **Legacy-iOS-Kit v26.12.32** (14.9MB), LukeZGD/Legacy-iOS-Kit. Backbone for every 32-bit device: iPad 2, iPhone 4, iPhone 3G, iPod touch 4. Downgrades + jailbreaks.
3. **palera1n v2.4 prebuilt** macOS x86_64 + Linux x86_64 (~5MB each). SE fallback, runs on the Intel MacBook Air.
4. **TrollStore 2.1.1** (2.4MB) + **TrollInstallerX 1.0.3** (6.9MB). Permasigns Dopamine on the SE.

Not on GitHub; needs a second sourcing pass from archives/mirrors:
- checkra1n 0.12.4 (checkra.in)
- Phoenix IPA (iPad 2 on 9.3.5/9.3.6)
- daibutsu IPA standalone (Legacy-iOS-Kit already performs this jailbreak itself)
- redsn0w, Pangu 7 standalone (Legacy-iOS-Kit already covers these devices)
- Sideloadly installer (Windows sideloader, needed to install any IPA above)

**Known catch:** Legacy-iOS-Kit downloads some of its jailbreak payloads at run
time. For a true offline vault, its runtime dependency cache needs to be captured
too, not just the zip. Not done yet.

## Facts still needed from Spencer
- iPhone SE: current iOS version (decides Dopamine vs Odyssey vs palera1n)
- iPad 2: current iOS version and model number (iPad2,4 is excluded from some downgrade paths)
- iPhone 4: current iOS version, GSM or CDMA
- iPhone 3G: current iOS version

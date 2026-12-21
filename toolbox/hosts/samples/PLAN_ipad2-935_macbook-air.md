# Plan for iPad 2 Wi-Fi (iPad2,1) on iOS 9.3.5 (13G36), host: MacBook Air 2013/14 (macOS 10.12.6)

**Plan:** stay on this iOS and run **Carbon** (untethered).

**From the device:**
- A5 chip variant 8940 (iPhone 4S, iPad 2 except iPad2,4): flash the matching checkm8-a5 UF2 if a Pi Pico is needed. _[documented]_
- Battery at 35% and not charging: plug into power before any run. _[observed]_
- ECID 1234567890: use it to save SHSH blobs for currently signed versions (tsschecker -e 1234567890 -d iPad2,1 -s) and to look up any blobs already in the vault. _[documented]_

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


## Building for this device afterwards (armv7, iOS 9.3.5)
- ARCHS: `armv7` · deployment target `9.3.5` · Theos `TARGET = iphone:clang:latest:9.3.5`
- Xcode: <= 13.4.1 official (Xcode 14 dropped armv7); <= 26.6 via Theos ld-classic; never Xcode 27+
- Swift: yes, with runtime embedded (apps) or Depends: firmware (>= 12.2) | ${LIBSWIFT} (tweaks) · C++: libc++ · Concurrency: no — use GCD/callbacks
- UI: UIKit only (SwiftUI needs iOS 13)
- Package scheme(s): rootful → `iphoneos-arm`
- Theme engines: WinterBoard, Anemone 2
- Backend link: HTTP on LAN or a legacy-trusted chain — Let's Encrypt HTTPS will fail
- Porting guide: sources/theapplewiki/dev/Updating_extensions_for_iOS_9.wiki
- Rules applied: ARCH-32BIT-END, DEPLOY-RANGE-XCODE14PLUS, LANG-OBJC-CXX, LANG-SWIFT-ARMV7-XCODE13, LANG-SWIFT-CONCURRENCY, LANG-SWIFT-FLOOR, LINK-CHAINED-FIXUPS, NET-ATS, NET-TLS-ROOTS, PKG-MANAGERS, PORT-PER-ERA, THEME-ENGINES, TOOL-HOST-MACOS, TOOL-ONDEVICE-DEBUG, TWEAK-HOOK-API, TWEAK-ROOTFUL, UI-FRAMEWORK-AVAILABILITY — see toolbox/devplatform/DEV_PLATFORM.md


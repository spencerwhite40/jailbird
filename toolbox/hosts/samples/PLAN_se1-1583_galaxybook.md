# Plan for iPhone SE (1st generation) (iPhone8,4) on iOS 15.8.3 (19H386), host: Galaxy Book2 (Windows)

**Plan:** stay on this iOS and run **Dopamine** (semi-untethered).

**From the device:**
- Only 3.7 GB free: palera1n semi-tethered (fakefs) needs 5-10 GB; prefer rootless or tethered mode. _[documented]_
- Passcode is set: turn it off before jailbreaking. On A10/A11 with iOS 16, palera1n can't run if a passcode was EVER set (needs a reset). _[documented]_
- ECID 9876543210: use it to save SHSH blobs for currently signed versions (tsschecker -e 9876543210 -d iPhone8,4 -s) and to look up any blobs already in the vault. _[documented]_

## Jailbreak: Dopamine
### jb-dopamine-installing-dopamine-trollstore on Galaxy Book2 (Windows) for iPhone8,4
Runnable as-is: **yes**
Guide variant: TrollInstallerX (16.0 to 16.6.1 / A9(X) and later 15.7 to 15.8.6 / A9(X) to A11 15.5 to 15.6.1)
**Setup (in order)**
1. TrollStore route available on iOS 14.0-16.6.1 / 17.0: permanent install, no 7-day re-signing. Prefer it when the device's iOS is in range. _[documented; ios.cfw.guide]_
2. Keep the device on USB power the whole run; old batteries die mid-run. _[observed; Spencer's runs, Dec 2026 (iPod touch 4 battery)]_
3. Turn off passcode and Find My on the device before starting; keep it unlocked on the home screen for normal-mode tools. _[documented; ios.cfw.guide]_
4. Verify every tool file against manifest.json SHA-256 before running it. _[documented; jailbird toolbox rule]_
**If it fails, try next**
1. Pick the next recipe for this device+iOS from jailbreak_matrix.json `alternatives` (same or next tier). _[documented; jailbreak_matrix.json]_
2. Or take a restore route from paths_by_device.json to a version with an easier recipe. _[documented; paths_by_device.json]_



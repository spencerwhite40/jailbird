# Device families outside the exploit matrix

The matrix (`jailbreak_matrix.json`) now covers iPhone, iPad, iPod touch, **Apple TV, Apple Watch,
HomePod and T2 (iBridge)**: every model with firmware in AppleDB, with the same ranking, verification,
and firmware links. Restore routes (`paths_by_device.json`) remain iPhone/iPad/iPod touch only: the
route rules come from tools written for those devices.

What the matrix shows for the new families (AppleDB @ 2026-12-20):

| Family | Release combos | With a recipe | What's available |
|---|---|---|---|
| Apple TV | 393 | 256 | Apple TV 1: Patchstick. Apple TV 2/3: Seas0nPass, redsn0w, p0sixspwn, Blackb0x, Legacy iOS Kit. Apple TV HD / 4K 1st gen: LiberTV, ElectraTV, ChimeraTV, unc0verTV, backr00m on older tvOS; checkra1n/palera1n (checkm8) up through tvOS 26.6.1. Apple TV 4K 2nd gen and later: none. |
| T2 security chip (2018-2020 Intel Macs) | 1,036 | 1,028 | checkra1n, then palera1n: semi-tethered (checkm8). Controls the T2 (bridgeOS), not macOS. |
| HomePod | 219 | 32 | Original HomePod on audioOS 13.2-14.7: checkra1n, semi-tethered, needs custom diagnostic-port hardware. HomePod mini: none. |
| Apple Watch | 2,739 | 46 | Only two proof-of-concept tools (OverCl0ck, jelbrekTime) for early watchOS; type unknown. No usable public jailbreak. |

## iPod classic / mini / nano / shuffle: Rockbox, not jailbreaks

These run Apple's non-iOS iPod firmware, so there's no exploit-style jailbreak. The equivalent is
**Rockbox**, open-source replacement firmware installed alongside Apple's (dual boot). AppleDB has
no device identifiers for these models, so they aren't matrix rows. Status from Rockbox's own target
list (rockbox.org/wiki/TargetStatus, retrieved 2026-12-20):

| Model | Rockbox status |
|---|---|
| iPod 1st / 2nd gen | "SERIOUS ISSUES" (scroll wheel unusable on some 1st-gen units) |
| iPod 3rd gen | "NO MAJOR ISSUES" (no USB in Rockbox) |
| iPod 4th gen (grayscale), Color/Photo | "NO MAJOR ISSUES" |
| iPod mini | "NO MAJOR ISSUES" |
| iPod nano 1st / 2nd gen | "NO MAJOR ISSUES" |
| iPod Video (5th / 5.5th gen) | "NO MAJOR ISSUES" |
| iPod Classic | "NO MAJOR ISSUES" (generation not named on the page; verify for 6G/7G) |
| iPod nano 3rd / 4th gen | under development (nano 4th gen mostly not working) |
| iPod nano 5th, 6th, 7th gen | not listed: no Rockbox port |
| iPod shuffle 1st gen | no activity |

Every stable iPod port lists dual boot with Apple's firmware as supported.

## Android

Not part of this matrix and needs its own data source. "Rooting" depends on the manufacturer,
model, carrier, and bootloader-unlock policy rather than chip + OS version. Scoped as a later phase
in the platform spec.

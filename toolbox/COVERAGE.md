# Jailbreak coverage: universal recipe matrix

The hub maps **any** Apple device (iPhone, iPad, iPod touch, Apple TV, Apple Watch, HomePod, T2) on
**any** firmware version to the best available jailbreak recipe. iPod classic/nano and Android: see
`matrix/OTHER_FAMILIES.md`. It is not scoped to devices Spencer owns. The data lives in
`toolbox/matrix/`:

| File | What it is |
|---|---|
| `build_matrix.py` | Regenerates everything below from AppleDB. Run it whenever AppleDB updates. |
| `jailbreak_matrix.json` | Every device × every firmware build (43,862 rows, betas included). Per row: best recipe, its type, whether that type is verified for this version, and every alternative tool, ranked. This is what the hub queries. |
| `jailbreak_matrix.csv` | Same rows, flat, for spreadsheets. |
| `recipes_by_device.json` / `RECIPES_BY_DEVICE.md` | Readable view: each device collapsed into runs of iOS versions that share a best recipe. |
| `tools_index.json` | All 121 tools with type, AppleDB priority, website, latest version, notes. |
| `build_paths.py` | Stage 2. Adds restore routes, plans and firmware links. Run after `build_matrix.py`. |
| `paths_by_device.json` | Every restore route per device (10,105 options): method, tool, exact target version/build, target IPSW link, whether it boots on its own after, requirements (none / blobs / hardware), caveats, rule source, and the recipe waiting at the destination. |
| `firmware_links.json` | Device → build → Apple's official IPSW URL(s), SHA-256, size, whether the link is still live; OTA links for the OTA-signed targets (6.1.3, 8.4.1, 10.3.3). Links only, no files. |
| `BEST_REACHABLE.md` | Readable: per device, the best outcome from staying put vs. the best restore route, with and without blobs/hardware. |

Every row in `jailbreak_matrix.json` also carries `ipsw` (its firmware link) and `plan`:
`best_no_requirements` and, when better, `best_with_blobs_or_hardware`. Each plan says
whether to stay or which route to take, the target version/build/IPSW, the recipe there,
and the overall result (worse of "boots on its own?" and the jailbreak type).

Rebuild: `python3 build_matrix.py <appledb> <ios.cfw.guide> && python3 build_paths.py <appledb>`.

## Restore routes modeled

| Route | Devices | Targets | Requires | Boots alone after? |
|---|---|---|---|---|
| Signed restore | all | whatever Apple signs (snapshot; re-check via TSS) | none | yes |
| OTA downgrade | A5/A6 → 8.4.1; iPhone 4S + iPad 2 (not 2,4) → 6.1.3; A7 (not iPad4,6 / mini 3) → 10.3.3 | fixed | none | yes |
| Blobless legacy | iPhone 2G/3G/3GS, iPod touch 1/2 | any version | none | yes |
| powdersn0w | iPhone 4 GSM/CDMA (≤7.1.1), iPad 1 + touch 3 (≤5.1): no blobs. All A5/A6: ≤9.3.5 with iOS 7 blobs | ranges | none / blobs | yes |
| DRA v6 | iPad 2 (not 2,4), iPhone 4S (≤9.3.5), iPod touch 4 (≤6.1.5) | ranges | none | yes |
| iOS 7 on iPod touch 4 | iPod touch 4 | 7.0-7.1.2 (iPhone 4 CDMA firmware) | none | yes |
| iOS 6/7 on touch 3 / iPad 1 | iPod touch 3 (iOS 6), iPad 1 (iOS 6-7) | donor firmware | none | yes |
| Tethered 32-bit | iPhone 4 (3,2/3,3), touch 3/4, all A5/A6 | any | none (A5: checkm8-a5 board) | no |
| SHSH blobs, 32-bit | 3GS through 5C, iPad 1-4, touch 2-5 | any with blobs | blobs | yes |
| futurerestore | A7/A8 (12.x, unverified window); A11 (14.3-15.x, 16.6+) | ranges | blobs | yes |
| turdus merula | A9/A9X/A10/A10X | tethered 9.0-18.3.2; untethered 9.0-18.4 with blobs (16+ needs Cryptex1 ticket) | none / blobs | no / yes |
| A12/A13 tethered | XS, XR, 11 series, SE 2, iPad mini 5, Air 3 | A12 14.0-16.6.1, A13 13.4-16.6.1 | usbliter8 board | no |

Not modeled: A11 tethered restores (surrealra1n); unofficial-upgrade jailbreak support on
iPod touch 3 / iPad 1 (marked unverified); per-unit hardware-revision limits (see caveats).

## Ranking rule

Best first, per the hub's "no computer after setup" priority:
1. **Untethered**: survives reboot, nothing to do.
2. **Semi-untethered**: after reboot, tap an app (or open a Safari page) on the device. No computer.
3. **Semi-tethered**: after reboot, needs a computer to re-jailbreak (checkra1n, palera1n).
4. **Tethered**: needs a computer just to boot.

Ties break on whether the type is verified for that version, then AppleDB's own
`priority` (lower = recommended).

## Source and how far to trust it

Source: [AppleDB](https://github.com/littlebyteorg/appledb), the community
database behind appledb.dev. It lists, per tool, the exact device identifiers and
firmware build numbers supported. The exact commit is stamped in every output file.

**Known weakness:** AppleDB gives each tool one type for its whole range. Some
tools are only untethered on part of it. `build_matrix.py` has an `OVERRIDES`
table for these. Rows hit by an override carry `recipe_note` with the reason;
unconfirmed ones carry `recipe_type_verified: false` and are ranked below
confirmed ones of the same tier.

Overrides and the full evidence table: `matrix/UNTETHER_VERIFICATION.md` (1,813 of 1,829 untethered best picks confirmed by the tool's own guide or README; the remaining 16 are redsn0w rows that depend on bootrom revision).

Every other "untethered" row rests on AppleDB's tool-level label. Spot-checked and
consistent with independent sources: iPhone 3G 4.2.1 → redsn0w; iPod touch 4 6.1.6
→ Aquila/p0sixspwn; iPhone 4 7.1.2 → Lyncis/Pangu; iPhone SE 15.8.x → Dopamine;
iPhone 11 Pro 18.x and 26.0.1 → Dopamine; iPhone 16 Pro → none.

## Coverage snapshot (release builds, AppleDB @ 2026-12-20)

- 290 devices; 60,486 device × firmware combinations (18,590 release builds); 11,573 release combos have a recipe.
- iPhone/iPad/iPod touch: 14,203 release combos, 10,211 with a recipe. Best tier: 1,829 untethered (1,813 confirmed by the tool's own guide/README), 8,360 semi-untethered, 22 semi-tethered.
- Apple TV 256/393, T2 1,028/1,036, HomePod 32/219, Apple Watch 46/2,739 (proof-of-concept only).
- Every tool the matrix ever picks has executable steps (`recipes/recipes.json`).

## Not modeled yet

- **Downgrade-then-jailbreak paths.** Example: an iPad 2 on 9.3.5 is best as Carbon
  (semi-untethered), but it can be OTA-downgraded to 8.4.1 (still signed for A5)
 The matrix answers "best jailbreak on the version
  you're on"; a second layer should answer "best reachable version + jailbreak."
- **Which files each recipe needs** (ties into `manifest.json` / the toolbox itself).

## What the hub must detect before trusting a plan

The matrix keys on device identifier + firmware build. These facts change the right
answer and are NOT in the data, so the hub has to read them from the device (or ask):

- **Exact identifier and build**, not marketing name or version string (iPad2,1 vs iPad2,4 changes routes; same version can ship as different builds).
- **Bootrom / hardware revision:** iPhone 3GS and iPod touch 2 old vs new bootrom (decides untethered vs tethered); A5 chip variant 8940 vs 8942 (which checkm8-a5 firmware); some late units can't restore very old iOS ("Unable to find AppleNANDFTL"); some iPhone 4S units can't run iOS 6 (breaks DRA v6).
- **Saved SHSH blobs** (and Cryptex1 ticket for iOS 16+): decides whether any `blobs` route exists.
- **Live signing status** from Apple's TSS server. The matrix's signing data is a snapshot.
- **Storage size and passcode state** (palera1n semi-tethered needs 5-10GB free; A10/A11 on iOS 16 can't have ever set a passcode).
- **Host computer OS:** Legacy iOS Kit, palera1n, turdus merula run on macOS/Linux only; Sideloadly on Windows/macOS.
- **Available hardware:** checkm8-a5 board (Raspberry Pi Pico RP2040) for A5 tethered work; usbliter8 board (Waveshare RP2350 USB-A) for A12/A13 tethered.

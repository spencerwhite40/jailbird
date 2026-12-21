# Jailbreak coverage: universal recipe matrix

The hub maps **any** iOS device on **any** iOS version to the best available
jailbreak recipe. It is not scoped to devices Spencer owns. The data lives in
`toolbox/matrix/`:

| File | What it is |
|---|---|
| `build_matrix.py` | Regenerates everything below from AppleDB. Run it whenever AppleDB updates. |
| `jailbreak_matrix.json` | Every device × every firmware build (43,862 rows, betas included). Per row: best recipe, its type, whether that type is verified for this version, and every alternative tool, ranked. This is what the hub queries. |
| `jailbreak_matrix.csv` | Same rows, flat, for spreadsheets. |
| `recipes_by_device.json` / `RECIPES_BY_DEVICE.md` | Readable view: each device collapsed into runs of iOS versions that share a best recipe. |
| `tools_index.json` | All 121 tools with type, AppleDB priority, website, latest version, notes. |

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

Overrides so far:
- **Carbon**: untethered on 8.0-9.3.4 only. Semi-untethered on 9.3.5/9.3.6 (confirmed, ios.cfw.guide).
- **EverPwnage**: untether confirmed on 8.0-9.0.2 only. Treated as semi-untethered (unverified) beyond that.

Every other "untethered" row rests on AppleDB's tool-level label. Spot-checked and
consistent with independent sources: iPhone 3G 4.2.1 → redsn0w; iPod touch 4 6.1.6
→ Aquila/p0sixspwn; iPhone 4 7.1.2 → Lyncis/Pangu; iPhone SE 15.8.x → Dopamine;
iPhone 11 Pro 18.x and 26.0.1 → Dopamine; iPhone 16 Pro → none.

## Coverage snapshot (release builds, AppleDB @ 2026-12-20)

- 14,203 device × release-build combinations; 10,211 have a recipe (72%).
- Best recipe tier: 1,621 untethered, 8,568 semi-untethered, 22 semi-tethered.
- 3,992 combinations have no public jailbreak (mostly A14+ on iOS 17.4+ and anything on iOS 27).

## Not modeled yet

- **Downgrade-then-jailbreak paths.** Example: an iPad 2 on 9.3.5 is best as Carbon
  (semi-untethered), but it can be OTA-downgraded to 8.4.1 (still signed for A5)
  and then jailbroken untethered. The matrix answers "best jailbreak on the version
  you're on"; a second layer should answer "best reachable version + jailbreak."
- **Which files each recipe needs** (ties into `manifest.json` / the toolbox itself).

# Archive wave 2 (set 2026-12-23)

Scripts that run on the Windows PC (`Downloads\jailbird-toolbox`) until the home server's own jobs take over
(`archive_fill`, `repo_mirror`). All are safe to rerun.

| File | What it fetches |
|---|---|
| `get-github.ps1` | Every release asset of every tool in the repo list (wave 1, done) |
| `get-mega.ps1` | The Legacy Archives folders marked missing in `la_status.json`, with MEGAcmd (wave 1, done) |
| `fix-saurik.ps1` | The 19 Saurik debs that were cut off in wave 1 |
| `hash-archive.ps1` | SHA-256 of every archive file into `archive-hashes.tsv` |
| `get-sources.ps1` | Source snapshot of each tool repo (11 of them publish no release files) |
| `get-repos.ps1` | Small APT repos ARK depends on (SnowBoard, Odyssey, Chimera, ElleKit, palera1n, roothide, Elucubratus, Procursus), each deb checked against the repo's hashes; repos over 15 GB are sized and skipped |
| `get-firmware.ps1` | The IPSWs in `firmware-wave2.tsv` from Apple's CDN, hash-checked |

## Firmware selection rule

From `toolbox/matrix/paths_by_device.json`: for each device and major iOS version, the best restore route that
needs **no saved blobs** and ends in a jailbreak. Betas are left out. Routes that need blobs are left out, because
blobs for unsigned versions can no longer be saved.

- `firmware-wave2.tsv`: routes that end untethered or semi-untethered. 103 files, 191.7 GB. This is the wave.
- `firmware-optional-tethered.tsv`: routes that only end tethered (a computer at every boot). 127 files, 407.5 GB. Not fetched.

Signed-restore rows reflect Apple's signing state in the AppleDB snapshot of 2026-12-20 and go stale.

## Tool audit (2026-12-23)

106 of the 121 tools in `matrix/tools_index.json` match a held file by name (name match, not a per-version check).
Of the 15 that do not, the ones a recipe picks are Carbon (site has a certificate error; not bypassed) and
EtasonATV (Legacy iOS Kit covers Apple TV 3). Saigon is held (MEGA). The rest are alternates no recipe picks:
bakera1n, XinaA15, meowbrek2, to.panga, unthredera1n, kok3shiX, ChimeraTV, daibutsu, mineekJB, p0insettia,
tetherbootX32, redsn0w Lite.

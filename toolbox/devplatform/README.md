# toolbox/devplatform

What any code, tweak, theme or Hub client must look like to actually run on a given device and iOS version, with the source documents archived alongside.

| File | What it is |
|---|---|
| `DEV_PLATFORM.md` | The checklist, every rule with the exact quote it rests on, the cheat sheet by CPU × iOS, and known gaps. Start here. |
| `rules.json` | The rules (statement, when it applies, what it requires, citations as file + regex). |
| `dev_profiles.json` | One profile per (CPU architecture, iOS version): build settings, Xcode window, language, frameworks, tweak/package schemes, theming, networking, debugging, porting guide. |
| `dev_platform_by_device.json` | Every iPhone / iPad / iPod touch identifier → its firmwares → profile key. |
| `xcode_debug_floor.json` | Per Xcode: lowest iOS it debugs on-device (parsed from Apple's notes), required macOS, iOS SDK, Swift version. |
| `xcode_releases.json` | Every final Xcode release (xcodereleases/data): macOS requirement, SDKs, compilers, download link, notes link. |
| `CITATIONS_VERIFIED.json` | Every citation resolved to file, line and quoted text at build time. |
| `sources/` | The archive itself (see `sources/SOURCES.md`, checksums in `sources/SOURCES.json`). |

Rebuild:

```bash
# 1. re-capture browser-only sources into a folder (Apple docs, The Apple Wiki, Let's Encrypt, swift.org) — see git history for the capture scripts
# 2. archive (needs the git clones listed in archive_sources.py under one src dir)
python3 -I archive_sources.py <captures_dir> <src_dir> sources
# 3. join rules onto the matrix (fails if any citation stops matching)
python3 -I build_devplatform.py
```

`plan_for_device.py` (in `toolbox/hosts`) adds the profile for the iOS a device ends up on as `dev_platform`, and prints it in the Markdown plan.

Coverage: iPhone, iPad, iPod touch (181 identifiers, 43,862 firmware rows, 557 profiles in `dev_profiles.json`) plus Apple TV, Apple Watch, HomePod and T2 (94 identifiers, 687 profiles in `dev_profiles_other_platforms.json` / `dev_platform_by_device_other.json`).

Supporting discussion: `sources/forums/apple/` (Apple Developer Forums, Apple-staff and accepted answers marked) and `sources/forums/github/` (Theos, palera1n, Dopamine, roothide, Procursus issue threads), linked under each rule in DEV_PLATFORM.md.

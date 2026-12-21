# Toolbox — staged jailbreak tools

This is the "staged toolbox, not live downloads" concept from the Platform Spec's
Autonomous jailbreak execution section, made literal: every jailbreak tool lives
here, pre-fetched and checksum-verified, instead of being re-downloaded (and
re-fought with AV/Gatekeeper) every time a device needs jailbreaking.

## Scope: comprehensive, not fleet-limited

This is **not** scoped to Spencer's current 4-device fleet. It's meant to grow
into a full archive of jailbreak tools across every device/chip/iOS era worth
preserving, whether or not anything in the active fleet needs it yet — the
point is having a fully-stocked Jailbreak Hub ready to go for *any* device, any
time, not re-hunting for tools the moment a new device shows up. Each tool's
recipe (in `manifest.json`) is meant to be directly invokable by the Desktop
Command Center when a playbook calls for it — this is archival material that
doubles as an executable asset, not just a backup copy.

**What belongs here:** the actual jailbreak tool executables/installers and
their source where useful for rebuilding — abandonware whose original host can
disappear at any time (sparkdev.me, Dynastic, old Reddit-linked mirrors, GitHub
repos that get taken down, etc.). Preserving these before they vanish is the
point. Most of these run well under 10MB, but that's not a hard ceiling —
Dopamine's bundled `.ipa` is 35-55MB depending on version, which is still
nowhere near GitHub's 100MB hard block.

**What does NOT belong here:** IPSW firmware images, the full software/KB vault,
or anything in the multi-GB range. Git/GitHub is the wrong tool for that —
see `/manifest.json`'s `source_url` + `sha256` fields, which are designed to
describe a binary that lives in blob storage instead of in this repo. That
larger catalog (76 devices / 1,099 firmware rows / 203 tools / 868 recipes) is
Phase 2+/6+ work per the root `CLAUDE.md` — this toolbox is the small, git-safe
subset of it that's worth checking in directly, done now because "could
disappear any day" doesn't wait for a build phase. Rule of thumb: under ~60MB
and it's a tool binary/source, it belongs here; approaching 100MB or it's a
firmware image, it belongs in blob storage instead.

## Structure

Most tools sit in a folder per device/iOS-era target, named after the device +
iOS the tool targets (e.g. `ipod-touch-4-ios6/`). Tools that are shared across
an exploit generation or across the whole toolbox instead of one device get
their own folder: `checkm8-era/` for the A9-A11 bootrom-exploit toolchain
(palera1n, pongoOS, ipwnder_lite — these three work together, not standalone),
`shared-tools/` for device-agnostic dependencies used across most entries here
(libirecovery, ElleKit). Each tool file sits alongside its entry in
`manifest.json` at the repo root. A tool can have more than one entry —
e.g. a prebuilt installer *and* a source checkout, when the source is worth
keeping for rebuilding or for documenting a toolchain requirement.

## The `environment_setup` field

Half the point of staging a tool isn't just having the file — it's not having
to rediscover, every time, what it actually takes to *run* it on today's
hardware/OS. Old jailbreak tools frequently need a specific workaround to
execute at all: a 32-bit-only toolchain (e.g. old wxWidgets builds), an
AV/Gatekeeper exclusion, a specific host OS version. Every manifest entry has
an `environment_setup` field for exactly this — fill it in as soon as it's
known, because it's what lets a recipe eventually automate that setup step
instead of a human re-deriving it under time pressure.

## Known gaps (as of 2026-12-20)

Four Dopamine builds (1.1.11, 2.4.9, 3.0.13 + its source) were procured into
Google Drive by an earlier cataloging pass, chunked into ~6MB parts with a
`.sha256` manifest per tool. Reassembling them hit a wall this session: the
chunk containing a zip archive's local file header (always the first chunk)
and/or its end-of-central-directory record (always the last chunk) consistently
fails to download via the Drive connector with a permission error, while every
middle chunk of the same file downloads fine. p0sixspwn's source tarball (gzip,
not zip) had no such problem — all 6 chunks came through and the reassembled
file's SHA256 matched exactly.

This looks like Google Drive's malware/abuse scanner flagging those specific
chunks (they contain recognizable zip-format signatures) rather than a real
permission problem — metadata reads fine for all of them. Until that's
resolved (re-chunking so chunk boundaries don't land on a zip signature is the
most likely fix, or re-exporting as a non-zip container), those four entries
are tracked in `manifest.json` as `INCOMPLETE` with their partial chunks held
outside the repo — nothing broken gets committed.

**Re-checked 2026-12-20, later same day:** retried all 5 previously-blocked
chunk IDs — all 5 failed identically again. Not transient/rate-limiting; this
is a stable, reproducible block. Same session, a sweep of Drive turned up a
newer batch of procurement (palera1n, pongoOS, libirecovery, ElleKit,
ipwnder_lite) that hadn't been checked for before — five of those came through
as single unchunked files and are now committed. A sixth (`palera1n-v1.4.2-source`,
an older version, superseded by the v2.4 source that did come through clean)
hit the exact same first-chunk block as the Dopamine builds — further
confirming the pattern is about chunk content, not these specific files.
**Update 2026-12-20 (vault run):** downloading the same tools straight from their GitHub releases on
Spencer's PC, Windows Defender blocked Dopamine 3.0.13 (.ipa and .tipa), the palera1n macOS binary and
both TrollInstallerX builds right after download. Dopamine 3.0.13 is the same file Drive refused to serve.
Two independent scanners blocking the same exploit tool makes "malware scanners flag exploit code" the
likely cause of the Drive failures too, more than chunk boundaries. Fix on the PC: a Defender exclusion
for the toolbox folder (owner's decision), then restore from Protection history.

Release binaries downloaded from official GitHub releases live in `toolbox/releases/<tool>/`, each with a
manifest.json entry (source URL, tag, SHA-256, size). Files not in the repo yet are listed under
`pending` in manifest.json. The full list of what's still needed is `toolbox/vault/VAULT_CHECKLIST.md`.

**Lesson for next time:** don't assume a Drive procurement pass is exhaustive
or static — it's worth re-sweeping Drive for new folders/files before
reporting something as "still missing," since Duet appears to add material
between sessions without flagging it.

## Archive completeness plan (set 2026-12-21)

Goal: hold every tool, version, dependency and firmware the hub could ever need,
so no recipe depends on a server that can disappear. Four layers:

1. **Tools: final build of every tool, every platform.** Sources: the vault (`toolbox/releases/`),
   The Apple Wiki's Legacy Archives on MEGA (full file index in `toolbox/vault/legacy_archives_index.json`,
   3,505 files, with MEGA node handles so any file can be re-fetched), developer GitHub releases and
   developer sites. Status: in progress (MEGA bundles, GitHub/dev-site fetch scripts on the PC).
   Known unrecoverable so far: mineekJB, to.panga, unthredera1n, unthredeh4il (Wayback retry pending).
2. **Runtime dependencies.** Anything a tool downloads while it runs, or a jailbreak installs after it
   lands, is archived next to the tool: Procursus/Elucubratus bootstraps, Cydia/Sileo/Zebra,
   Substrate/Substitute/libhooker/ElleKit, PreferenceLoader, the theme engines (WinterBoard, Anemone,
   SnowBoard), old iTunes builds with Apple Mobile Device Support, libimobiledevice, blob tools
   (tsschecker, blobsaver, img4tool), sideloaders (Sideloadly, AltServer). Source code for each is
   archived too (`deps-src__*` vault assets). Status: in progress (`get-deps.ps1` phase 1, then .deb
   selection from the APT indexes in phase 2).
3. **NON-NEGOTIABLE once storage exists: every IPSW for every jailbreakable device and version.**
   Today the matrix stores Apple CDN links (`toolbox/matrix/firmware_links.json`), not the files.
   That's multi-terabyte, so it waits for the AI server's storage, not GitHub. Also includes the
   firmware Apple no longer hosts (in the Legacy Archives index: Apple TV 1, iPhone 2G,
   iPod touch 1/2) and pre-patched IPSWs (GeekGrade). Do not drop or defer this past the storage build.
4. **NON-NEGOTIABLE once storage exists: every version of every tool.** Old jailbreaks are
   version-bound (a given iOS often needs one exact redsn0w/TaiG/Pangu build), so the final build
   alone isn't enough for a full archive. Everything is already indexed; bulk-pulling the
   Legacy Archives' Jailbreaks/Downgrades/Utilities/Exploits/Patches folders is ~41 GB, plus the
   Linux folder (~19 GB of iDroid/OpenELEC/etc. images for old devices). Same storage dependency as 3.

Layers 3 and 4 are blocked only on disk space. When the AI server's storage is online, they are
the first archive job, ahead of any new feature work on the toolbox. The jobs are built and wait for that disk:
`archive_fill kind=ipsw` (layer 3), `archive_fill kind=github` over `toolbox/vault/github_tool_repos.json` plus
`repo_mirror` for APT repos (layer 4), and `toolbox/vault/legacy_archives_missing.json` for the MEGA folders.

## Adding a tool

1. Drop the file in the matching device folder (create one if needed).
2. Add an entry to `/manifest.json`: device, chip, target iOS range, tool name,
   version, filename, sha256, original source URL (even if dead — provenance
   still matters), date archived, `environment_setup`, and any install notes
   (e.g. the AV-quarantine workaround, the zodttd Cydia repo cosmetic error).
3. Verify the checksum matches before committing: `sha256sum <file>`.

# Toolbox — staged jailbreak tools

This is the "staged toolbox, not live downloads" concept from the Platform Spec's
Autonomous jailbreak execution section, made literal: every jailbreak tool lives
here, pre-fetched and checksum-verified, instead of being re-downloaded (and
re-fought with AV/Gatekeeper) every time a device needs jailbreaking.

**What belongs here:** the actual jailbreak tool executables/installers — small
(typically well under 10MB), and often abandonware whose original host can
disappear at any time (sparkdev.me, Dynastic, old Reddit-linked mirrors, etc.).
Preserving these before they vanish is the point.

**What does NOT belong here:** IPSW firmware images, the full software/KB vault,
or anything in the multi-GB range. Git/GitHub is the wrong tool for that —
see `/manifest.json`'s `source_url` + `sha256` fields, which are designed to
describe a binary that lives in blob storage instead of in this repo. That
larger catalog (76 devices / 1,099 firmware rows / 203 tools / 868 recipes) is
Phase 2+/6+ work per the root `CLAUDE.md` — this toolbox is the small, git-safe
subset of it that's worth checking in directly, done now because "could
disappear any day" doesn't wait for a build phase.

## Structure

One folder per device/iOS-era target, named after the device + iOS the tool
targets (e.g. `ipod-touch-4-ios6/`). Each tool file sits alongside its entry in
`manifest.json` at the repo root.

## Adding a tool

1. Drop the file in the matching device folder (create one if needed).
2. Add an entry to `/manifest.json`: device, chip, target iOS range, tool name,
   version, filename, sha256, original source URL (even if dead — provenance
   still matters), date archived, and any install notes (e.g. the AV-quarantine
   workaround, the zodttd Cydia repo cosmetic error).
3. Verify the checksum matches before committing: `sha256sum <file>`.

Keep each file under ~20MB as a hard rule of thumb. Anything bigger doesn't
belong in git — flag it instead for the blob-storage catalog.

# Jailbird

Backend + fleet tooling for Spencer's Jailbreak Hub platform: one brand, one theme engine, one desktop command center, across every jailbroken device he owns (iPod Touch 4th gen, iPad 2, iPhone SE 1st gen, iPhone 11 Pro today; Android later).

Full living spec (architecture, device tiers, all build phases): https://claude.ai/artifact/Tct1qnu4XBVHh931bvrB8H
Read it before starting any phase past Phase 1 — this file only carries what must hold across every phase, not the whole plan.

## Architecture decisions that hold across every phase

- **Backend-first.** The backend (this repo, eventually) is the brain — device registry, theme manifest, feature flags, repo hosting. The on-device "Hub" app and the desktop "Command Center" are both thin clients against it. Nothing device-facing should carry logic that belongs server-side.
- **Every device record has a `platform` field (`ios` / `android`) from day one.** No Android device exists in the fleet yet, but this field must exist now so Android is an additive schema change later, not a migration. Do not hardcode iOS-only assumptions into the device model.
- **Three jailbreak-era theming formats, one asset pipeline.** iPod Touch 4th gen → WinterBoard, iPad 2 → Anemone, SE 1st gen/11 Pro → SnowBoard (or rootless Substrate tweaks on the 11 Pro). The backend emits all three package formats from one source asset set — never hand-duplicate a theme per era.
- **Repo format is boring on purpose.** Standard APT `Packages`+`Release` layout, read identically by Cydia/Sileo/Zebra. The leverage is in what's in front of it (Hub, Desktop Command Center), not the repo format itself.
- **Hosting:** Spencer's existing Hostinger/Render infrastructure, not GitHub Pages — this is a branded product, not a hobby repo page.

## Current phase: Phase 1 — backend skeleton

Per the spec's Build Phases table, Phase 1 has no gate — it can be built now, independent of device work.

**Scope for this phase, and only this phase:**
- A fleet registry service: devices check in (device ID, chip, iOS build, `platform`, installed packages, battery, last-seen) and the backend stores/serves that state.
- A device check-in endpoint (the API surface a device's Hub client — or, for now, a stub/curl — calls to register and report status).

**Explicitly out of scope for Phase 1** (do not build yet, even if related): the theme manifest API, feature flags, the APT repo itself, the Hub client, the Desktop Command Center UI, the remote agent/SSH daemon, the jailbreak playbook system, and anything Android. Those are Phases 2 onward in the spec — build them when their phase starts, each informed by re-reading the spec doc at that point, not pre-built now.

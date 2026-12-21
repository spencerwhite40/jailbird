# Jailbird

Backend + fleet tooling for Spencer's Jailbreak Hub platform: one brand, one theme engine, one desktop command center, for any jailbroken iOS device that gets plugged in or enrolls (Android later). **Device-agnostic:** nothing is built around a particular person's devices. Every behaviour keys off what the device reports (chip, iOS build, package scheme), looked up in `toolbox/devplatform`. Whatever hardware is on hand is test hardware, nothing more.

Full living spec (architecture, device tiers, all build phases): https://claude.ai/artifact/Tct1qnu4XBVHh931bvrB8H
Read it before starting any phase past Phase 1 — this file only carries what must hold across every phase, not the whole plan.

## Architecture decisions that hold across every phase

- **Backend-first.** The backend (this repo, eventually) is the brain — device registry, theme manifest, feature flags, repo hosting. The on-device "Hub" app and the desktop "Command Center" are both thin clients against it. Nothing device-facing should carry logic that belongs server-side.
- **Every device record has a `platform` field (`ios` / `android`) from day one.** No Android device exists in the fleet yet, but this field must exist now so Android is an additive schema change later, not a migration. Do not hardcode iOS-only assumptions into the device model.
- **Three jailbreak-era theming formats, one asset pipeline.** WinterBoard (iOS 2–9.3.6), Anemone (2: iOS 7–10; 3: iOS 11+) and SnowBoard (iOS 13+, rootful and rootless); which one a device gets comes from `toolbox/devplatform`, never from a device list. The backend emits every format from one source asset set — never hand-duplicate a theme per era.
- **Repo format is boring on purpose.** Standard APT `Packages`+`Release` layout, read identically by Cydia/Sileo/Zebra. The leverage is in what's in front of it (Hub, Desktop Command Center), not the repo format itself.
- **Home-hosted.** The backend runs on Spencer's own server at home and serves every device from there — no cloud host (not Render, not Hostinger hosting, not GitHub Pages). It starts on whatever machine is available and moves to the AI server unchanged, so nothing may depend on one OS.
- **Stack: Python 3.12 + FastAPI + SQLite (one database file), one process.** Same code on Windows and Linux. The MCP server uses the official MCP Python SDK in the same codebase; later device tools use pymobiledevice3 (pure-Python device access). PostgreSQL only if SQLite is ever outgrown.
- **Security model.** Each device enrolls and gets its own secret (Phase 1: admin call or desktop over USB; Phase 3 onward: the universal Hub app on first launch, with a one-time pairing code). Every check-in is HMAC-SHA256-signed over the request and a timestamp, so it can't be forged or replayed; revoking a device deletes its secret. Devices on iOS 9 and below can't validate modern certificates, so the server also listens on plain HTTP on the home network only — signed, not encrypted. Only admin-token holders (desktop app, MCP server; tokens in the local keychain) can call the API. The server listens on the home network only; remote access is decided in Phase 5.
- **Every capability is an MCP tool.** The Jailbird MCP server (spec: "AI control layer") is critical, not an add-on: anything the backend or desktop can do — read a device, run diagnostics, run a recipe step, SSH into a device or host, control the Mac — must also be exposed as an MCP tool so Claude Code can operate the whole fleet autonomously. When building any feature in any phase, design its MCP tool alongside it. The full contract — every tool, risk class and the scenario checklist — is `docs/mcp/MCP_TOOL_CATALOG.md`; a scenario it can't cover means a missing tool to add there. Irreversible actions (erase, restore, flash) stay behind an owner-configurable confirmation, and every action goes to the audit log.

## Building anything that runs on a device — mandatory, every phase

Before writing, building or packaging any code, tweak, theme or Hub client that runs on a device, look up that device + iOS in `/toolbox/devplatform` and follow it exactly:

- `toolbox/devplatform/DEV_PLATFORM.md` — the checklist and every rule, each quoting the archived document it rests on.
- `toolbox/devplatform/dev_profiles.json` (via `dev_platform_by_device.json`, or `toolbox/hosts/plan_for_device.py`, which includes it) — ARCHS, deployment target, Xcode window, Swift/C++ rules, available frameworks, package scheme (`iphoneos-arm` / `iphoneos-arm64` / `iphoneos-arm64e`), theme engines, and whether the device can reach the backend over HTTPS.
- `toolbox/devplatform/sources/` — the literal documentation (Apple Xcode release notes 1–27, Apple framework availability, The Apple Wiki incl. the former iPhone Dev Wiki, Theos, ElleKit, roothide, libroot, palera1n, Dopamine, Swift ABI docs, Let's Encrypt). If a rule and its source disagree, the source wins; fix the rule.

Non-negotiables that follow from it: the deployment target is the oldest iOS the binary must run on; devices below iOS 10 cannot validate Let's Encrypt, so the check-in endpoint (Phase 1) must offer them a transport they can use; Hub/client code for pre-iOS 7 devices is Objective-C only; never guess a device's package scheme — read it from the device. `python3 -I toolbox/devplatform/build_devplatform.py` fails if any cited text stops matching its source; run it after changing rules.

## `/toolbox` — archival, not phased

`/toolbox` and `/manifest.json` hold small-to-medium (under ~60MB in practice,
hard ceiling well below GitHub's 100MB block), checksum-verified jailbreak tool
binaries and source — not firmware or the full software vault. Scope is
comprehensive: every jailbreak tool worth preserving across any device/chip/iOS
era, not just the 4 devices in the active fleet (see `/toolbox/README.md`).
This is archival preservation (these tools' original hosts can disappear
permanently), so it's not gated by the Build Phases table like everything else
in this file: it's fine for it to exist, and grow, independent of whatever
phase is active. Do not delete files under `/toolbox` for being "out of
phase," and do not treat `/manifest.json`'s presence as a signal to start
building the playbook/ingestion system early — that system (Phase 6+) consumes
this catalog later; it doesn't need to exist for the catalog to be worth
keeping now. See `/toolbox/README.md` for what belongs here vs. what belongs in
blob storage instead, and for the `environment_setup` field each entry carries.

**Archive completeness is a standing requirement**, not a phase item: see "Archive completeness plan" in `/toolbox/README.md`. Layers 3 (every IPSW) and 4 (every version of every tool) are non-negotiable and start the moment the AI server's storage is online.

## Current phase: Phase 1 — backend skeleton

Per the spec's Build Phases table, Phase 1 has no gate — it can be built now, independent of device work.

**Scope for this phase, and only this phase:**
- A fleet registry service: devices check in (device ID, chip, iOS build, `platform`, installed packages, battery, last-seen, plus an open diagnostics payload so later diagnostics need no schema migration) and the backend stores/serves that state.
- Device enrollment (per-device secret) and a signed check-in endpoint (the API surface a device's Hub client — or, for now, a stub/curl — calls to register and report status), over HTTPS and over home-network-only HTTP for devices below iOS 10.
- The `fleet.*` read tools of the Jailbird MCP server (`fleet.list`, `fleet.get`, `fleet.select`, `fleet.health_history`), so the every-capability-is-an-MCP-tool rule holds from the first commit.

**Explicitly out of scope for Phase 1** (do not build yet, even if related): the theme manifest API, feature flags, the APT repo itself, the Hub client, the Desktop Command Center UI, the remote agent/SSH daemon, the jailbreak playbook system, and anything Android. Those are Phases 2 onward in the spec — build them when their phase starts, each informed by re-reading the spec doc at that point, not pre-built now.

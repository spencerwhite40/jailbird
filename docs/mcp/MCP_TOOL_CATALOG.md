# Jailbird MCP — complete tool catalog

The Jailbird MCP server is how Claude Code operates the whole project: every device, every host,
the backend, the vault and the knowledge base. Rule (CLAUDE.md): **every capability ships with
its MCP tool**. This file is the contract. A feature isn't done until its tools here exist, and a
scenario isn't covered until the checklist at the bottom maps it to tools.

## Ground rules

- **Transport.** One MCP server (stdio) on the machine running Claude Code, registered with Claude Code per machine
  (`claude mcp add jailbird --scope local -- <venv>/jailbird-mcp`; the backend setup script does it).
  MCP tool names use underscores (`fleet_list` for `fleet.list`): clients only accept `[A-Za-z0-9_-]`.
  It reaches targets through: USB (libimobiledevice / irecovery), SSH (jailbroken iOS,
  any Mac, Linux or Windows machine via OpenSSH), Screen Sharing (VNC) on Macs for GUI-only tools, the backend API,
  and small host agents where SSH alone can't do the job (USB passthrough into VMs, GUI automation
  on Windows).
- **Addressing.** Every target is a fleet-registry record (`device:<name>`, `host:<name>`). Tools take
  a target or a group selector (`chip=A9`, `tier=32bit`, `all`), never a raw cable or IP.
- **Risk classes** (enforced by the server, shown to Claude in every tool description):
  - `read` — no change anywhere. Always runs.
  - `change` — reversible change (install a package, apply a theme, edit a file with backup).
    Runs; logged.
  - `destructive` — data loss possible but recoverable from a backup the tool takes first.
    Runs after an automatic backup; logged.
  - `irreversible` — erase, restore, firmware flash, NAND/NVRAM writes, anything that can move a
    device past its last jailbreakable iOS. Owner-configurable: confirm (default) or automatic,
    per device or fleet-wide.
- **Every call** goes to the audit log with target, arguments, output and result. `dry_run: true` is
  accepted by every non-`read` tool and returns the exact commands without running them.
- **Kill switch.** `control.stop_all` halts every running action on every target.
- **Secrets never pass through the model.** Apple ID passwords, signing certificates, SSH keys and
  API tokens live in the OS keychain / a local vault the server reads directly. Tools take a
  secret *name*, never a value.

## Tool catalog

### `fleet` — registry and targeting
| Tool | What it does | Risk |
| --- | --- | --- |
| `fleet.list` | Every device and host: status, connection (USB/Wi-Fi/SSH/DFU), last check-in, tier | read |
| `fleet.get` | One record in full: identity, jailbreak state, installed packages, health history, notes | read |
| `fleet.register` / `fleet.update` / `fleet.retire` | Add, edit or retire a record (incl. `platform`: ios/android). Built: `fleet_register` (one-time pairing code → `ark enroll` on the device, JBP1-sealed), `fleet_retire` (revoke) | change |
| `fleet.select` | Resolve a group selector to targets | read |
| `fleet.health_history` | Battery/temperature/storage/crash trends over time | read |
| `fleet.alerts` | **Built** (`fleet_alerts`). Worst-first list: battery hot (warn/critical), worn, held on charge at full for days (always-plugged nodes), low and unplugged, devices gone silent; thresholds are owner settings | read |
| `fleet.notes` | Per-device pitfalls and history (the playbook's memory), read/append | change |

### `device` — any iOS device over USB, no jailbreak needed
| Tool | What it does | Risk |
| --- | --- | --- |
| `device.detect` | What's plugged in and in which mode (normal/recovery/DFU/pwned DFU) (built for normal mode: `device_list`) | read |
| `device.info` | All lockdown domains: identity, iOS, baseband, region, activation state, storage (built: `device_info`) | read |
| `device.pair` / `device.unpair` / `device.trust_status` | Trust status built (`device_trust_status`); pairing happens through autopair on first USB call. | change |
| `device.reboot` / `device.shutdown` | Power control (built: `device_power`, confirm required: a reboot ends tethered/semi-tethered jailbreaks) | destructive |
| `device.enter_recovery` / `device.exit_recovery` | Recovery mode by software (enter built: `device_power recovery`, confirm required) | change |
| `device.dfu_coach` | Live button-timing coach for DFU entry, confirms the mode by polling (the one physical step) | read |
| `device.screenshot` / `device.screen_stream` | Capture the screen (mounts the developer disk image when needed) (screenshot built: `device_screenshot`) | read |
| `device.apps` | **Built** (`device_apps` list, `device_app_install` .ipa/.tipa over USB with sha256, `device_app_remove` confirm-gated). | change |
| `device.profiles` | List built (`device_profiles`); install/remove later. | change |
| `device.files` | **Media partition built** (`device_files_list`, `device_files_pull` over AFC, sha256 returned); app containers later. | read/change |
| `device.backup` / `device.backup_restore` | **Backup built** (`device_backup`: background mobilebackup2 job with progress; encryption stays the device's own). Restore later. | read / destructive |
| `device.backup_extract` | Pull photos, messages, notes and other data out of a backup (data recovery) | read |
| `device.syslog` | **Built** (`device_syslog`: bounded live capture with a filter). | read |
| `device.wifi_connection` | Enable Wi-Fi sync/pairing so later calls work without the cable | change |
| `device.location_sim` / `device.battery_sim` | Developer-mode simulations where the iOS allows | change |

### `diag` — hardware diagnostics
| Tool | What it does | Risk |
| --- | --- | --- |
| `diag.full` | Everything readable for this device/iOS, stored as a snapshot (built: `diag_full`: identity, storage, battery health, crash list, dev profile, jailbreak plan; recorded as a `usb` check-in when the UDID is enrolled) | read |
| `diag.battery` | Cycle count, design vs. full-charge capacity, health %, temperature, voltage, current, charger, battery serial/date (built: `diag_battery`) | read |
| `diag.components` | Component serials (battery, display, cameras, biometrics) and mismatch flags | read |
| `diag.storage` | Capacity, usage by category, NAND/storage health where exposed | read |
| `diag.crashes` | Crash and kernel-panic logs, decoded with known hardware-fault signatures (list/pull built: `device_crash_reports`) | read |
| `diag.chip` | CPID, BDID, ECID, bootrom version, checkm8 eligibility (works in DFU on dead devices) | read |
| `diag.sensors` | All sensors, thermals, CPU/memory load (jailbroken) | read |
| `diag.stress` | CPU/GPU/battery/storage stress tests with live readings (jailbroken) | change |
| `diag.compare` | **Built** (`diag_compare`: first vs latest reading in a window, health loss per 30 days, temperature range, iOS change). | read |

### `jb` — jailbreak planning and execution
| Tool | What it does | Risk |
| --- | --- | --- |
| `jb.plan` | Best route for a device right now (matrix + recipes + host profiles + vault): stay, downgrade, upgrade, tethered fallbacks, with reasons (built: `jb_plan`, runs `toolbox/hosts/plan_for_device.py`; takes a fleet device) | read |
| `jb.recipe` | The full step list for a route, with environment setup and per-step checks | read |
| `jb.playbook` / `jb.playbooks` / `jb.record_run` | Versioned per-device playbook (identifier + build + host) frozen from the plan; new content = new untested version; a recorded passing real-device run marks it tested, the gate for unattended runs; runs also go to `toolbox/hosts/test_log.jsonl` (built: `jb_playbook`, `jb_playbooks`, `jb_record_run`) | change |
| `jb.prepare` | **Built** (`jb_prepare`: every file the playbook's tools need for its host OS, proven by SHA-256 from the repo or the home vault, missing ones reported; optional SFTP staging to a registered host with hashes re-checked there). | change |
| `jb.run_step` | Run one recipe step, verify its check, report | per step |
| `jb.run` | Run the whole recipe, pausing only at physical steps and `irreversible` gates; unattended only for tested playbooks (`playbooks.assert_unattended_ok`) | per step |
| `jb.verify` | **Built** (`jb_verify`: root, bootstrap markers, package managers, dpkg/apt, roothide jbroot, scheme of record, ARK agent). | read |
| `jb.rejailbreak` | Restore the jailbreak after a reboot (semi-tethered/semi-untethered) | change |
| `jb.untether_check` | Confirm a device survives reboot without help | change |
| `jb.safe_mode` / `jb.disable_tweaks` | **Safe mode built** (`device_agent safemode`; also `respring`, `theme-sync`, `checkin`, `status` through the ARK agent over SSH). | change |
| `jb.remove` | Remove the jailbreak (rootless removal / restore-rootfs) | irreversible |
| `jb.update_watch` | **Built** (`jb_update_watch`, schedule kind `routes`: re-plans devices, snapshots the route on each, reports and notifies changes). | read |

### `fw` — firmware, blobs, restores
| Tool | What it does | Risk |
| --- | --- | --- |
| `fw.list` | **Built** (`fw_list`: every IPSW with Apple signing status, hashes, URL, archived flag; CPID/BDID/boards). | read |
| `fw.signing_watch` | **Built** (`fw_signing_watch`: per fleet device, is its iOS still signed and what is signed now). | read |
| `fw.fetch` / `fw.verify` | **Built** (`fw_fetch` background download verified against published SHA-1/SHA-256 before it is kept, `fw_jobs`). | change / read |
| `fw.blobs_save` / `fw.blobs_list` / `fw.blobs_verify` | **Built** (`fw_blobs_save`: tsschecker per version, default every currently signed version, ECID/board from the USB read; `fw_blobs_list` with ticket type, generator and structure check). | change / read |
| `fw.nonce` | Read/set the generator (jailbroken / pwned DFU) | irreversible |
| `fw.restore` | Restore/upgrade/downgrade (idevicerestore, futurerestore, Legacy iOS Kit routes) | irreversible |
| `fw.custom_ipsw` | Build a custom/pre-patched IPSW for routes that need one | change |

### `ssh` — shell on anything
| Tool | What it does | Risk |
| --- | --- | --- |
| `ssh.exec` | Run a command on a device or host (classified by the server: read/change/destructive). Built for devices: `ssh_run` (backend's own key, installed by the agent at pairing; host key pinned on first use, changes refused; marked destructive until per-command classification lands) | varies |
| `ssh.shell` | Interactive session (streamed) | varies |
| `ssh.group` | Same command across a fleet selector (built: `ssh_run_group`, dry run by default, per-device results, audited) | destructive |
| `ssh.files` | Push/pull/edit files, with automatic backup before overwrite (built for devices: `ssh_file_get`, `ssh_file_put` over SFTP; overwrite = rename to `.ark-bak-<ts>` then atomic write) | change |
| `ssh.processes` | **Built** (`proc_list`, `proc_control` kill/restart). | change |
| `ssh.tunnel` | **USB tunnel built** (`device_usb_tunnel` start/stop/list: local port to a device port over usbmuxd, 127.0.0.1 only). Wi-Fi discovery later. | read |
| `ssh.keys` | Install/rotate SSH keys on a target (from the local vault). Built: pairing installs the backend key (tagged `ark-project`, replaced on re-pair); `ssh_settings` sets host/port/user or clears a host-key pin | change |
| `ssh.change_root_password` | Replace default jailbreak passwords (alpine) | change |

### `pkg` and `repo` — packages and the Jailbird repo
| Tool | What it does | Risk |
| --- | --- | --- |
| `pkg.list` / `pkg.search` | **Built** (`pkg_query`: list/search/show/sources over SSH, scheme-aware paths). | read |
| `pkg.install` / `pkg.remove` / `pkg.upgrade` | **Built** (`pkg_change`: update/install/remove/upgrade, apt simulation first by default, plan returned). | change |
| `pkg.sources` | **Built** (`pkg_sources`: add/remove repos in backend-owned sources.list.d/ark-<name>.list, scheme-aware, apt update after). | change |
| `repo.list` | Published and staged packages in the ARK repo (id, version, scheme, sha256) | read |
| `repo.build` | Build .debs for every package scheme (iphoneos-arm/arm64/arm64e) from a theme.json or package.json source, into staging | change |
| `repo.upload` | Stage a prebuilt .deb (dev pipeline output, mirrored package) | change |
| `repo.publish` | Staged → live; regenerate Packages (plain/gz/bz2/xz) and Release on the home server | change |
| `repo.remove` | Take a package off the repo; .debs go to trash/ (recoverable) | destructive |
| `repo.mirror` | **Built** (`repo_mirror`, `repo_mirror_jobs`: flat or dists APT repos into the home vault, each .deb checked against the repo's own Packages hashes and size, indexes kept, resumable, background). | change |

### `dev` — building things that run on devices
| Tool | What it does | Risk |
| --- | --- | --- |
| `dev.platform` | Device's dev profile: ARCHS, deployment target, Xcode window, frameworks, package scheme (from `toolbox/devplatform`; built: `dev_platform`, takes a fleet device too) | read |
| `dev.build` | Theos/Xcode/clang builds on the right host for that profile | change |
| `dev.sign` | ldid/codesign/ad-hoc or Apple ID signing (secret by name) | change |
| `dev.sideload` | Install an IPA via Sideloadly/AltServer/TrollStore, track the 7-day free-cert expiry | change |
| `dev.cert_refresh` | Re-sign and reinstall apps before their certificate expires | change |
| `dev.deploy` | Push a build to one device, a group or the fleet (via `repo` or direct) | change |
| `dev.debug` | Attach debugger, read console, symbolicate crashes | read |

### `theme` — Hub theming
| Tool | What it does | Risk |
| --- | --- | --- |
| `theme.list` / `theme.preview` | Theme sources, what's published, and a rendered preview per device era | read |
| `theme.apply` / `theme.rollback` | Apply to a device/group/fleet through the right engine, respring (built: `theme_push` to a fleet selector, devices apply at check-in; `theme_rollback`; `theme_assignments`) | change |
| `theme.build` | Emit WinterBoard, Anemone and SnowBoard packages from one source set (built: `theme_build`) | change |

### `mac`, `host`, `vm` — the computers around the fleet
| Tool | What it does | Risk |
| --- | --- | --- |
| `mac.exec` / `mac.applescript` | **Built** via `host_exec` on a macOS host (shell or AppleScript through osascript). | varies |
| `mac.apps` | Open/quit apps, list running apps | change |
| `mac.screen` / `mac.click` / `mac.type` | Screen capture and GUI control over Screen Sharing (for PwnageTool, old iTunes, etc.) | change |
| `mac.settings` | System settings via `defaults`/`systemsetup` (sharing, energy, Gatekeeper) | change |
| `host.list` / `host.profile` | Every computer with OS, arch, what it can run (feeds `jb.plan`; built: `host_profiles`) | read |
| `host.setup` | Make a host ready for a recipe: right iTunes + Apple Mobile Device Support, drivers, libimobiledevice, Python/toolchains, AV exclusions | change |
| `host.itunes_swap` | Install the exact iTunes build a tool needs, restore afterwards | change |
| `host.usb` | List/reset USB devices and drivers (Windows libusbK/WinUSB, Linux udev) | change |
| `host.exec` / `host.screen` / `host.click` / `host.type` | **exec built** (`host_add`, `host_list`, `host_exec`, `host_retire`: SSH with the backend key, host key pinned, audited); GUI control on the host stays with computer use. | varies |
| `host.packages` | Install/remove software on a host (winget/apt/brew) | change |
| `vm.list` / `vm.create` / `vm.start` / `vm.stop` / `vm.snapshot` | VMs for old Windows/macOS hosts | change |
| `vm.usb_passthrough` | Hand a device's USB connection into a VM (incl. DFU re-enumeration) | change |

### `vault` and `archive` — tools, dependencies, firmware
| Tool | What it does | Risk |
| --- | --- | --- |
| `vault.search` | Search every tool, version and dependency (vault + Legacy Archives index + release index) (built) | read |
| `vault.fetch` | Get any file on demand from wherever it lives, verify its hash (built for the home-server vault: `vault_fetch`, re-verified on arrival; `vault_stored` lists what's on hand) | change |
| `vault.verify` | Re-hash files against the manifest (built: `vault_verify`) | read |
| `vault.add` | Add a new tool/version with source, hash and environment_setup (built: `vault_import` checks a folder against `toolbox/vault/vault_index.json`: verified stored, truncated/corrupt refused, unknown only on request) | change |
| `vault.publish` | Upload to the vault's storage (GitHub release today, AI server later) | change |
| `archive.status` | Completeness per layer (tools, dependencies, every IPSW, every version) (built) | read |
| `archive.fill` | **Built** (`archive_fill` kind=github: every release asset of every tool repo, checked against GitHub's digest, into the vault; kind=ipsw: every IPSW per model with published hashes; byte budget and disk reserve; `archive_jobs`). | change |

### `knowledge` — everything the project knows
| Tool | What it does | Risk |
| --- | --- | --- |
| `knowledge.matrix` | Query the jailbreak matrix by device/iOS/tool (built: `knowledge_matrix`) | read |
| `knowledge.recipes` / `knowledge.devplatform` / `knowledge.sources` | Recipes, dev-platform rules and the archived primary documents behind them (built) | read |
| `knowledge.web` | Fetch and cite a web page (The Apple Wiki, GitHub, developer sites) | read |
| `knowledge.watch` | **Built as schedule kind `tools`**: newest release of every archived tool repo; a new one is audited (`knowledge.tool_release`) and notified, then `archive_fill` picks it up. | read |

### `backend`, `audit`, `control`, `notify`, `schedule`
| Tool | What it does | Risk |
| --- | --- | --- |
| `backend.status` / `backend.deploy` / `backend.logs` | **Status and logs built** (`backend_status`: uptime, listeners, kill switch, fleet, schedules, storage per area, free disk; `backend_logs`: rotated data/logs/backend.log tail with filter). Deploy = the setup scripts. | read / change |
| `audit.query` / `audit.replay` | **Query built** (`audit_query`: action prefix, device, actor, days). | read / per action |
| `control.stop_all` / `control.autonomy` | **Kill switch and owner autonomy setting built** (`control_stop_all`, `control_status`; every admin change refused with 423, reads and check-ins keep working; only the owner resumes, via CLI or Command Center; `jailbird control autonomy destructive dry_run_only|allow` makes every destructive tool report-only, shown in `control_status`, not changeable over MCP). | change |
| `notify.send` | **Built** (`notify_send`: info/action/decision/physical/critical; always in the audit log, delivered by ntfy or webhook once Spencer picks a channel in settings.json `notify`; the scheduler notifies on critical alerts and signing changes; works during a stop). | change |
| `schedule.add` / `schedule.list` / `schedule.remove` | **Built** (`schedule_add`, `schedule_list`, `schedule_remove`, `schedule_run`): blobs while signed, signing watch (changes audited as `schedule.signing_changed`), alerts; runs inside `jailbird serve`, paused by the kill switch. Cert refresh, health snapshots, re-jailbreak come with their tools. | change |

### `arkos` — what people see on a device

ARKOS is the on-device system: the same screens served to any browser at home (`/os/`), wrapped by the ARK app on
jailbroken devices. Spec: `docs/ARKOS.md`. ARKOS watches the site; no tool here switches power, fuel or water.

| Tool | What it does | Risk |
| --- | --- | --- |
| `arkos.home` | **Built** (`arkos_home`). The home board as data: day number, one headline per area with the worst flagged, open SOS and NEEDS SOMEONE counts, settings | read |
| `arkos.network` | **Built** (`arkos_network`). Every device with role, user, battery, health, last heard and its alerts | read |
| `arkos.alerts` | **Built** (`arkos_alerts`). Everything open at three levels: sos, needs (overdue person, critical device alert, sensor out of range), note (stock, upkeep, silent sensor) | read |
| `arkos.alert_ack` | **Built** (`arkos_alert_ack`). Take an open item for someone; `close` ends an SOS and posts All clear | change |
| `arkos.people` | **Built** (`arkos_people`). People and the sign-out board: in, out, where, due back, overdue | read |
| `arkos.person_set` | **Built** (`arkos_person_set`). Add or change a person: level admin/full/simple, PIN (hashed, never returned), family, active | change |
| `arkos.trip` | **Built** (`arkos_trip`). Sign someone out (place, back by), back in, or one more hour | change |
| `arkos.messages` | **Built** (`arkos_messages`). Read ALL, FAMILY, EMERGENCY or a direct channel | read |
| `arkos.message_send` | **Built** (`arkos_message_send`). Post to a channel as a named sender | change |
| `arkos.stores` | **Built** (`arkos_stores`). Stock by category and item: on hand, par, shelf, expiry, days left, days since counted | read |
| `arkos.stock_item_set` | **Built** (`arkos_stock_item_set`). Add or change an item (category, unit, shelf, par, expiry, retire) | change |
| `arkos.stock_log` | **Built** (`arkos_stock_log`). Record a use, an addition or a count; quantities are derived from these events | change |
| `arkos.stock_history` | **Built** (`arkos_stock_history`). Who took, added or counted what | read |
| `arkos.upkeep` | **Built** (`arkos_upkeep`). Upkeep jobs by urgency | read |
| `arkos.upkeep_set` | **Built** (`arkos_upkeep_set`). Add or change a job, or mark it done today | change |
| `arkos.events` | **Built** (`arkos_events`). The site's event and repair log | read |
| `arkos.event_add` | **Built** (`arkos_event_add`). Add an event or a repair | change |
| `arkos.sensors` | **Built** (`arkos_sensors`). Every sensor: latest value, age, state, days left for a stock that runs down | read |
| `arkos.sensor_set` | **Built** (`arkos_sensor_set`). Add or change a sensor and its limits; returns its token once | change |
| `arkos.ask` | **Built** (`arkos_ask`). Passages from the library and the site log that match a question, plus a short answer from a local model when one is set and the passages contain it | read |
| `arkos.library_status` | **Built** (`arkos_library_status`). What the Ask index holds | read |
| `arkos.library_index` | **Built** (`arkos_library_index`). Index new and changed library files | change |
| `arkos.log_read` | **Built** (`arkos_log_read`). One day of the day log: day number, tally, automatic facts, notes, days-since counters | read |
| `arkos.log_add` | **Built** (`arkos_log_add`). Add one signed line to today's log | change |
| `arkos.settings` | **Built** (`arkos_settings`). Site name, day 1, counters, on call, on watch, places, grace and escalation times, stock logging by name, library folders, local model, backup drive | change |
| `backend.backup` | **Built** (`backend_backup`, `backend_backups`). Copy the records now (integrity-checked, second drive when set); list the copies | change / read |
| `arkos.packages` | Not built. An ARKOS screen that installs from the ARK repo through the agent, so the stock package manager stays hidden. Needs a real device | — |
| `arkos.position` | Not built. Positions from LoRa handhelds. Needs the radios | — |

### `android` (reserved, later)
`adb.*`, `fastboot.*`, `magisk.*` — same patterns, added when the first Android device joins.

## Deliberately excluded

These stay out no matter the autonomy setting: bypassing Activation Lock or an unknown passcode
(fleet devices are Spencer's own; a locked one is restored, not bypassed), and running app-cracking
tools from the archive (Crackulous, Clutch-style decryptors are archived for history only).

## Scenario checklist — every scenario maps to tools

| Scenario | Tools |
| --- | --- |
| New device plugged in | `device.detect` → `device.info` → `diag.full` → `fleet.register` → `jb.plan` |
| Jailbreak it | `jb.plan` → `host.setup` → `jb.prepare` → `device.dfu_coach` (if needed) → `jb.run` → `jb.verify` → `pkg.install` (OpenSSH, Hub) → `fleet.update` |
| Lost jailbreak after reboot | `device.detect` → `jb.rejailbreak` → `jb.verify` |
| Tweak crash loop / boot loop | `jb.safe_mode` → `ssh.exec` / `pkg.remove` → `diag.crashes` |
| Stuck in recovery / dead device | `device.detect` → `diag.chip` → `fw.list` → `fw.restore` (irreversible gate) |
| Save blobs before Apple stops signing | `fw.signing_watch` → `fw.blobs_save` → `schedule.add` |
| Downgrade or upgrade to a jailbreakable version | `fw.list` → `fw.blobs_list` → `jb.plan` → `fw.restore` |
| Battery / hardware health check | `fleet.alerts` → `diag.battery` / `diag.components` / `diag.compare` → `fleet.health_history` |
| Recover photos or data from an old device | `device.backup` → `device.backup_extract` / `device.files` (DCIM) |
| Build and ship a tweak or app to the fleet | `dev.platform` → `dev.build` → `repo.build` → `repo.publish` → `pkg.install` / `dev.deploy` |
| Free-cert app about to expire | `schedule` → `dev.cert_refresh` |
| Push a theme to every device | `theme.build` → `repo.publish` → `theme.apply` (fleet) |
| A tool needs old iTunes / old Windows / old macOS | `host.profile` → `host.itunes_swap` or `vm.start` + `vm.usb_passthrough` |
| GUI-only tool on the Mac | `mac.apps` → `mac.screen` / `mac.click` / `mac.type` |
| Need a tool or version not on disk | `vault.search` → `vault.fetch` → `vault.verify` |
| New exploit released for a fleet chip | `knowledge.watch` → `jb.update_watch` → `notify.send` |
| Something went wrong, what happened? | `audit.query` → `device.syslog` / `diag.crashes` |
| Stop everything now | `control.stop_all` |
| Physical step needed and Spencer is away | `notify.send` → wait → `device.detect` confirms |

When a new scenario comes up that this table can't cover, the gap is a missing tool: add it here
and build it, don't work around it.

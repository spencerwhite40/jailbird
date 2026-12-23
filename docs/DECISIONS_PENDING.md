# Decisions waiting on Spencer

Each one has the code built to the point where only the choice is missing. Pick one line per section.

## 1. Phone notifications (`settings.json` → `notify`)

| Option | What it takes | Trade-off |
| --- | --- | --- |
| **ntfy, self-hosted on the home server** (recommended) | run ntfy next to the backend, subscribe in the ntfy phone app; `{"kind": "ntfy", "url": "http://<server>:2586/ark"}` | stays home-hosted; reaching the phone away from home needs item 2 |
| ntfy.sh (public server) | same app, a hard-to-guess topic; `{"kind": "ntfy", "url": "https://ntfy.sh/<long-random-topic>"}` | works anywhere today; message text passes a third party |
| webhook (Slack, Discord, Home Assistant…) | `{"kind": "webhook", "url": "…"}` | whatever service you already watch |
| nothing | — | everything stays in the audit log and the Command Center |

## 2. Reaching the fleet away from home

| Option | Trade-off |
| --- | --- |
| **Tailscale or WireGuard on the home server and your phone/laptop** (recommended) | nothing opens to the internet; add the VPN range to `extra_allowed_cidrs` |
| Port-forward the HTTPS listener | simplest, but exposes the admin API to the internet; not recommended |
| Home only | devices away from home stop checking in; nothing to set up |

## 3. Devices that stay plugged in (battery swelling)

`fleet_alerts` already reports any device held at 95%+ on charge for 72 h, or running hot. The fix is yours to pick:

| Option | Trade-off |
| --- | --- |
| **Smart plug on a timer** (e.g. charge 2 h, off 4 h) | works on every iOS era, no tweak; needs a plug per node or a shared strip |
| A charge-limit tweak (e.g. one that stops charging at 80%) | per device, only where such a tweak exists for that iOS |
| Rotate nodes / pull the battery on permanent nodes | cheap; pulling a battery is a hardware job and some models won't boot without one |

## 4. Archive downloads still to finish

- **Saurik/Telesphoreo repo, batches 4 to 12**: run `repo_mirror` from the home server (no browser), or allow
  *Automatic downloads* for one site in Chrome and run `toolbox/vault/snapshot_saurik_apt.js` there.
- **Legacy Archives (MEGA), 44 folders, about 46 GB**: done 2026-12-23 with MEGAcmd on the PC (`get-mega.ps1`); all 44 match the
  index by file count and bytes. Hashes in `toolbox/vault/archive_hashes_2026-12-23.tsv`.
- **Layer 3 and 4 jobs** (`archive_fill`): start when the AI server's disk is online.

## 5. ARKOS choices for the people who will use it

Each is a setting (`arkos_settings`), with the default shown. None blocks anything.

| Choice | Default | Why it is yours |
| --- | --- | --- |
| Stock use logged by name (`stores_by_name`) | on | "Who took what" helps find mistakes and can cause resentment |
| Who is on call for NEEDS SOMEONE items (`on_call`) | nobody named | Untaken items go to everyone after `escalate_minutes` (10) |
| Grace before someone late is overdue (`grace_minutes`) | 15 | Shorter is safer and noisier |
| The sign-out places (`places`) | North field, Creek, Barn, Woodlot, Gate | Should be the real places on the land |
| A local model for Ask (`model`) | none: Ask shows the matching passages | Needs the AI server running an OpenAI-compatible endpoint |
| Second drive for backups (`backup_dir`) | none | A copy that leaves the server |

People should be told two things plainly: messages are kept on the site server, where an admin with access could
read them; and a phone away from the buildings cannot send an SOS (the radio can).


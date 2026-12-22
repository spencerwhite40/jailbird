# ARKOS

ARKOS is what a person sees and uses on an ARK device. ARK Project is the platform (backend, repo, fleet tooling);
ARKOS is the system on top of it that turns a jailbroken phone or tablet into part of a closed, self-hosted site
network. Design source: the "ARK field design" document (owner's Claude Doc, 2026-12-22). This file carries what
must hold across every ARKOS slice.

## What it is for

A site with no outside network: a few homes, a shared power plant, a storehouse, people moving around a large
property. ARKOS does five jobs and keeps a day log:

| Area | The question it answers |
| --- | --- |
| Site (systems + network) | Is the place keeping us alive, and is ARK itself healthy? |
| Stores | What do we have, and when does it run out? |
| People | Who is in, who is out, who is overdue? |
| Messages | Can we reach each other? |
| Ask | What do we know? (library search, with a model when one is reachable) |
| Day log | How long has it been, and what happened? |

## Decisions that hold across every slice

- **One interface, served as web pages.** The backend (and later every Pi post) serves the same screens at `/os/`
  to any browser on the home network. The ARK app on a jailbroken device is a shell around those pages that adds
  what a browser cannot: home screen replacement, SOS on hardware buttons, sign-in, an offline cache. An Android
  phone, a Steam Deck or a laptop uses ARKOS from a browser with no app at all.
- **Three levels, Basic first.** Basic: HTML 4 tables, no scripts, no style sheets, no web fonts, no images, timed
  refresh. It must work on the oldest browser in the fleet and is tested on a real iOS 6 device before anything is
  designed on top. Standard and Full add live updates, charts, maps and camera scanning; they never replace Basic.
  `backend/jailbird_server/arkos/html.py` is the Basic level and its header states the rules.
- **Both listeners.** Devices below iOS 10 cannot validate the home certificate chain, so `/os/` is also served on
  the legacy HTTP listener. Nothing from `/v1/admin/` is.
- **Watch, don't control.** ARKOS observes the site. People act at the equipment, where a manual switch always
  works. No ARKOS screen switches power, fuel or water.
- **Records live on the server and are copied to every post.** A station tablet is where an area is worked, never
  the only copy.
- **Everything a person enters is an event.** A stock use, a count, a note, a sign-out: each is its own dated row
  and totals are derived, so two devices that were offline never overwrite each other.
- **Every number shows its age**, and resources are shown as days left with a date, not as a percentage alone.
- **Three alert levels only:** SOS (everyone, loud), NEEDS SOMEONE (a named person and the stations, until
  acknowledged, then escalates), NOTE (on the board, silent).
- **Quiet when fine.** The home board shows one headline per area and lights only the worst.
- **Areas not built yet are shown dimmed, never hidden.**
- **Every capability is an MCP tool** (`arkos_*`), as everywhere else in this repo.
- **Out of WiFi a phone cannot reach anyone.** It has no long-range radio. SOS and position away from the buildings
  come from the LoRa handheld a person carries; a phone-to-radio Bluetooth bridge is a later option, not a promise.

## Device roles

Roles come from what a device reports and what an admin assigns, never from a device list.

| Role | Hardware | Screens |
| --- | --- | --- |
| Storehouse station | Any tablet on permanent power, in heated space by the storehouse | Stock records, log use, add, count, history |
| Power and network station | Any tablet on permanent power, outside the battery room | Power, site sensors, upkeep, events, network, add a device |
| Handheld | A phone per person (GPS wanted) | Home, people, messages, site, stores, ask, day log, sign-in, SIMPLE mode |
| Reader | A handheld without GPS or with a weak battery | Library, messages, SOS |
| Sentry | An old phone with a camera, on power | Reports to the network screen |
| Compute | Steam Deck or a newer phone | Answers Ask when the server is down |

## Build order

1. **Slice 1 — built.** Home board, network screen, day log at the Basic level; `arkos_home`, `arkos_network`,
   `arkos_log_read`, `arkos_log_add`, `arkos_settings`.
2. People board and messages (sign-out, overdue alert, channels).
3. Stores (items, use, add, count, days left, ages).
4. Ask, search only (full-text search of the library with sources), then the server model, then peer devices.
5. The ARK app shell per iOS era: home screen replacement, sign-in, hardware SOS, offline cache.
6. A Pi post serving the same screens, with a LoRa radio.
7. Event and repair log, upkeep.
8. Systems: sensor boards, then the inverter link.
9. LoRa between posts, handhelds, position.
10. Sentry cameras, store-point scanning, Standard and Full levels.

## Waiting on real hardware

- `/os/` opened on a real iOS 6 device over the legacy listener (the Basic level is written to old HTML rules but
  has only been drawn by a current browser so far).
- Hardware-button SOS and home screen replacement, per iOS era.
- Holding a station tablet's charge between 40% and 60%.

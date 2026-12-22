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

## What is built

Everything below is served at `/os/` on both listeners at the Basic level, has an admin API under `/v1/admin/os/`
and `arkos_*` MCP tools, and is covered by `backend/tests/test_arkos*.py`.

| Area | Built | Module |
| --- | --- | --- |
| Home board | One headline per area, worst lit; SOS banner on every page; SIMPLE home for the simple level; day and night screens | `core.py`, `html.py` |
| Sign-in | People with levels (admin, full, simple) and PINs (hashed, slowed after wrong guesses); signed cookie sessions that work over the legacy listener; open mode until the first person is added | `auth.py` |
| People | Sign-out with place and return time, back, one more hour, overdue after a grace period | `people.py` |
| Messages | ALL, FAMILY, EMERGENCY and direct channels, unread counts | `messages.py` |
| SOS and open items | SOS without sign-in; three levels; take and all-clear; told to the person on call, then everyone after the escalation time | `board.py` |
| Stores | Items, use/add/count events, derived quantity, days left after 14 days of history, low and expiring, undo, count by shelf, find, history, logging with or without names | `stores.py` |
| Ask | Full-text index of the library folders and the site log; passages with sources; optional short answer from a local model, from the passages only; safety topics show sources first | `library.py` |
| Site | Sensor readings intake with per-sensor tokens, limits, stale detection, days left for stocks that run down; upkeep jobs; event and repair log | `sensors.py`, `upkeep.py` |
| Day log | Day number, tally, facts gathered from every area, signed notes, days-since counters | `core.py` |
| Backups | Integrity-checked copy of the records, kept N deep, copied to a second drive; restore | `backup.py` |

## Build order from here

1. **The ARK app shell per iOS era**: home screen replacement, hidden stock apps, hardware SOS (three-second hold,
   five-second cancel), offline cache, sign-in at the lock screen. Needs real devices.
2. **A Pi post** serving the same screens from its own copy of the records, with a LoRa radio. Records already
   carry random ids and an origin so two nodes can be merged. Needs the Pi and radios.
3. **Packages screen**: install from the ARK repo through the agent, so the stock package manager stays hidden.
   Needs a real device.
4. **Sensor boards and the inverter link**: the receiving half is built (`POST /v1/reading`). Needs the boards and
   an inverter with an open data protocol.
5. **LoRa between posts, handhelds, positions on the people board.** Needs the radios.
6. **Peer compute for Ask** (Steam Deck or a newer phone answering when the server is down). Needs the hardware.
7. **Standard and Full levels**: live updates, charts, maps, camera scanning.
8. **Sentry cameras.**

## Waiting on real hardware

- `/os/` opened on a real iOS 6 device over the legacy listener (the Basic level is written to old HTML rules but
  has only been drawn by a current browser so far). Sign-in there depends on the old browser keeping a cookie.
- Ask with a real local model (the model client is tested against a stand-in, not a model).
- Hardware-button SOS and home screen replacement, per iOS era.
- Holding a station tablet's charge between 40% and 60%.

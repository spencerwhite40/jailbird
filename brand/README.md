# ARK Project — brand

The project is **ARK Project**; the on-device app is **ARK** (formerly "Jailbreak Hub"). The repo and the Python
package keep the working name `jailbird`.

**Mark:** a big ark — deep hull with upswept prow and stern, deck house with a peaked roof and a row of windows —
built out of green phosphor 0/1 glyphs on terminal black, riding binary water. At home-screen icon sizes
(below 256px) the same silhouette is drawn as CRT scanlines, since single glyphs can't be read that small.

**Look:** hacker terminal. Phosphor green on black, monospace type, `>_` prompt and block cursor. Flat colors and
16-color palette PNGs so assets stay light on iOS 2–9 devices and don't band on old LCDs.

| Token | Hex | Use |
| --- | --- | --- |
| black | `#050906` | backgrounds |
| green | `#33FF66` | primary: mark, wordmark, labels |
| green_highlight | `#B4FFC4` | mark edges |
| green_mid | `#1FBE4E` | frames, secondary text, plank seams |
| green_dim | `#125C28` | binary texture, water, tagline |

Font: DejaVu Sans Mono Bold (assets); Menlo / Courier on device. Tagline: `> preserve. jailbreak. control.`

## Everything is generated — don't hand-edit outputs

`python3 brand/build_brand.py` writes, from one geometry:

- `brand/out/` — `ark-mark.svg` (vector, ~5 KB), app icons 1024/512/180/120/114/60/57, transparent mark,
  wordmark lockup, wallpaper, `CydiaIcon.png` + `@2x`
- `brand/palette.json` — the tokens above, for the Hub and Desktop Command Center
- `themes/ark/` — the ARK theme source (terminal-style icons for ~50 stock and jailbreak apps, wallpaper,
  lock screen) that `jailbird repo build themes/ark` packages for every engine and scheme
- `backend/jailbird_server/repo/assets/CydiaIcon*.png` — the repo icon every package manager shows

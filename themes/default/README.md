# Jailbird default theme (source)

The one source asset set for the Jailbird theme. `backend` builds it into theme packages for every era:
`jailbird repo theme themes/default` → one .deb per scheme (rootful / rootless / roothide), each laid out for
WinterBoard (`Icons/`), Anemone and SnowBoard (`IconBundles/`). Never hand-edit a built theme; change this folder.

- `theme.json` — package id, display name, version, author, description
- `icons/<app bundle id>.png` — square master icons, 1024px
- `wallpaper.png`, `lockscreen.png` — optional, full-resolution

These icons are original placeholder art. Final brand assets replace them when the brand work lands.

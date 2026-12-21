"""ARK Project brand: one geometry, every asset. Run: python3 brand/build_brand.py

Look: a big ark built out of green phosphor binary on terminal black. Lightweight on purpose —
flat colors, no gradients that band on old screens, PNGs small enough for iOS 2-era devices.
Large sizes (>=256px) show the 0/1 glyphs; smaller ones (home-screen icons, Cydia icon) use a CRT-scanline
silhouette of the same shape, because single glyphs can't be read at that size.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# Palette (terminal phosphor). Also written to brand/palette.json for the Hub/desktop apps.
BLACK = (5, 9, 6)
GREEN = (51, 255, 102)        # #33FF66 primary phosphor
GREEN_HI = (180, 255, 196)    # edge highlight
GREEN_DIM = (18, 92, 40)      # texture / water
GREEN_MID = (31, 190, 78)


def bez(p0, p1, p2, n=24):
    return [((1-t)**2*p0[0]+2*(1-t)*t*p1[0]+t*t*p2[0], (1-t)**2*p0[1]+2*(1-t)*t*p1[1]+t*t*p2[1])
            for t in (i/n for i in range(n+1))]


def geometry(s: float = 1.0):
    """Ark on a 1024 grid: deep hull with upswept prow (right) and stern (left), deck house with a
    peaked roof and a row of windows."""
    top = (bez((44, 262), (130, 470), (250, 470)) + [(774, 470)] + bez((774, 470), (894, 470), (980, 262))[1:])
    bottom = (bez((980, 262), (1000, 350), (944, 450))[1:] + bez((944, 450), (870, 724), (650, 732))[1:]
              + [(374, 732)] + bez((374, 732), (154, 724), (80, 450))[1:] + bez((80, 450), (24, 350), (44, 262))[1:])
    hull = top + bottom
    keel = [(330, 700), (694, 700), (660, 752), (364, 752)]
    house = [(276, 472), (276, 300), (512, 196), (748, 300), (748, 472)]
    windows = [(x, 334, x + 58, 392) for x in range(318, 700, 86)]
    sc = lambda pts: [(x * s, y * s) for x, y in pts]  # noqa: E731
    return sc(hull), sc(keel), sc(house), [tuple(v * s for v in w) for w in windows]


def mask(size: int) -> Image.Image:
    s = size / 1024
    hull, keel, house, windows = geometry(s)
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    for poly in (hull, keel, house):
        d.polygon(poly, fill=255)
    for w in windows:
        d.rectangle(w, fill=0)
    # deck seam between house and hull
    d.rectangle((276 * s, 468 * s, 748 * s, 480 * s), fill=0)
    return m


def binary_layer(size: int, cell: int, seed: int = 7) -> Image.Image:
    """Green 0/1 glyphs filling the ark; edges bright; waterline of dim binary under the hull."""
    rnd = random.Random(seed)
    m = mask(size)
    edge = m.filter(ImageFilter.MaxFilter(3)).point(lambda v: 255 if v else 0)
    inner = m.filter(ImageFilter.MinFilter(max(3, (cell // 3) * 2 + 1)))
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, int(cell * 1.05))
    s = size / 1024
    for gy in range(0, size, cell):
        for gx in range(0, size, int(cell * 0.62)):
            cx, cy = gx + cell * 0.3, gy + cell * 0.5
            if not (0 <= cx < size and 0 <= cy < size):
                continue
            ch = rnd.choice("01")
            inside = m.getpixel((int(cx), int(cy))) > 0
            if inside:
                deep = inner.getpixel((int(cx), int(cy))) > 0
                col = GREEN if deep else GREEN_HI
                yy = cy / s
                if deep and (abs(yy - 560) < cell / s * 0.5 or abs(yy - 645) < cell / s * 0.5):
                    col = GREEN_MID                      # plank seams
                elif deep and rnd.random() < 0.12:
                    col = GREEN_MID
                d.text((gx, gy), ch, font=font, fill=col + (255,))
            else:
                # water: three wavy bands under the hull
                wy = (cy / s - 780) / 50
                wave = math.sin(cx / s / 60 + wy * 1.7) * 10
                if 0 <= wy < 4 and abs(((cy / s - 780 - wave) % 50) - 25) < 16 and 40 < cx / s < 984:
                    alpha = int(200 - wy * 55)
                    d.text((gx, gy), ch, font=font, fill=GREEN_DIM + (alpha,))
    _ = edge
    return img


def scanline_layer(size: int) -> Image.Image:
    m = mask(size * 4)
    sl = Image.new("L", m.size, 0)
    d = ImageDraw.Draw(sl)
    step = max(4, m.size[1] // 64)
    for y in range(0, m.size[1], step):
        d.rectangle((0, y, m.size[0], y + int(step * 0.62)), fill=255)
    from PIL import ImageChops
    a = ImageChops.multiply(m, sl).resize((size, size), Image.LANCZOS)
    img = Image.new("RGBA", (size, size), GREEN + (0,))
    img.putalpha(a)
    return img


def glow(layer: Image.Image, radius: float) -> Image.Image:
    small = layer.resize((layer.width // 4 or 1, layer.height // 4 or 1))
    g = small.filter(ImageFilter.GaussianBlur(radius / 4)).resize(layer.size, Image.BILINEAR)
    a = g.getchannel("A").point(lambda v: int(v * 0.55))
    g.putalpha(a)
    out = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    out.alpha_composite(g)
    out.alpha_composite(layer)
    return out


def ark_mark(size: int, background: bool = True) -> Image.Image:
    """The mark. background=True: app-icon square on terminal black (corners left for iOS to round)."""
    big = size >= 256
    render = 1024 if big else size
    art = binary_layer(render, 21) if big else scanline_layer(size)
    art = glow(art, render * 0.02) if big else art
    if big and render != size:
        art = art.resize((size, size), Image.LANCZOS)
    if not background:
        return art
    bg = Image.new("RGBA", (size, size), BLACK + (255,))
    # faint frame, like a terminal window border
    d = ImageDraw.Draw(bg)
    w = max(1, size // 64)
    d.rectangle((w, w, size - 1 - w, size - 1 - w), outline=GREEN_DIM + (255,), width=w)
    bg.alpha_composite(art)
    return bg


def wordmark(width: int = 1600, height: int = 560) -> Image.Image:
    img = Image.new("RGBA", (width, height), BLACK + (255,))
    mark = ark_mark(480, background=False)
    img.alpha_composite(mark, (40, (height - 480) // 2))
    d = ImageDraw.Draw(img)
    big = ImageFont.truetype(FONT, 230)
    small = ImageFont.truetype(FONT, 64)
    x = 560
    d.text((x, 90), "ARK", font=big, fill=GREEN)
    cursor_x = x + d.textlength("ARK", font=big) + 18
    d.rectangle((cursor_x, 120, cursor_x + 70, 300), fill=GREEN)
    d.text((x + 6, 350), "P R O J E C T", font=small, fill=GREEN_MID)
    d.text((x + 8, 440), "> preserve. jailbreak. control.", font=ImageFont.truetype(FONT, 34), fill=GREEN_DIM)
    return img


def wallpaper(w: int, h: int, seed: int = 3) -> Image.Image:
    """Dim binary rain + faint ark watermark. Flat colors only (no banding on old LCDs)."""
    rnd = random.Random(seed)
    img = Image.new("RGB", (w, h), BLACK)
    d = ImageDraw.Draw(img)
    d.fontmode = "1"            # crisp pixel glyphs: CRT look, and a far smaller PNG for old devices
    cell = max(14, w // 40)
    font = ImageFont.truetype(FONT, cell)
    for x in range(0, w, int(cell * 0.9)):
        run = rnd.randint(h // 6, h)
        start = rnd.randint(-h // 2, h // 2)
        for y in range(start, start + run, cell):
            if 0 <= y < h:
                fade = 1 - (y - start) / run
                col = tuple(int(BLACK[i] + (GREEN_DIM[i] - BLACK[i]) * fade * 0.8) for i in range(3))
                d.text((x, y), rnd.choice("01"), font=font, fill=col)
    size = int(w * 0.8)
    mark = ark_mark(size, background=False)
    a = mark.getchannel("A").point(lambda v: int(v * 0.30))
    mark.putalpha(a)
    img = img.convert("RGBA")
    img.alpha_composite(mark, ((w - size) // 2, int(h * 0.30)))
    return img.convert("RGB").quantize(16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)  # flat palette: small, no banding


APPS = {  # bundle id -> terminal label. Covers stock apps from iOS 2 through current.
    "com.apple.mobilesafari": "WEB", "com.apple.MobileSMS": "MSG", "com.apple.mobilephone": "TEL",
    "com.apple.Preferences": "CFG", "com.apple.mobilemail": "MAIL", "com.apple.camera": "CAM",
    "com.apple.mobileslideshow": "IMG", "com.apple.AppStore": "PKG", "com.apple.mobilecal": "CAL",
    "com.apple.MobileAddressBook": "PPL", "com.apple.mobilenotes": "TXT", "com.apple.Music": "SND",
    "com.apple.mobileipod": "SND", "com.apple.MobileStore": "SHOP", "com.apple.Maps": "MAP",
    "com.apple.Maps.mapspreview": "MAP", "com.apple.weather": "WX", "com.apple.stocks": "STK",
    "com.apple.mobiletimer": "CLK", "com.apple.calculator": "CALC", "com.apple.youtube": "VID",
    "com.apple.videos": "VID", "com.apple.tv": "VID", "com.apple.VoiceMemos": "REC",
    "com.apple.compass": "NAV", "com.apple.reminders": "TODO", "com.apple.facetime": "CALL",
    "com.apple.Health": "HLT", "com.apple.findmy": "FIND", "com.apple.podcasts": "POD",
    "com.apple.iBooks": "BOOK", "com.apple.news": "NEWS", "com.apple.DocumentsApp": "FILE",
    "com.apple.shortcuts": "RUN", "com.apple.Passbook": "PASS", "com.apple.gamecenter": "GAME",
    "com.apple.mobilegarageband": "AUD", "com.apple.Bridge": "WTCH", "com.apple.Home": "HOME",
    "com.apple.Translate": "XLAT", "com.apple.Fitness": "FIT", "com.apple.measure": "MEAS",
    "com.saurik.Cydia": "APT", "org.coolstar.SileoStore": "APT", "xyz.willy.Zebra": "APT",
    "com.opa334.Dopamine": "JB", "com.spark.snowboard": "SKIN",
}


def app_icon(label: str, seed: int, size: int = 512) -> Image.Image:
    """Hacker terminal icon: black, phosphor frame, faint binary field, prompt + label."""
    rnd = random.Random(seed)
    img = Image.new("RGB", (size, size), BLACK)
    d = ImageDraw.Draw(img)
    cell = size // 16
    f = ImageFont.truetype(FONT, cell)
    for y in range(0, size, cell):
        for x in range(0, size, int(cell * 0.62)):
            if rnd.random() < 0.55:
                d.text((x, y), rnd.choice("01"), font=f, fill=(12, 40, 20))
    w = size // 20
    d.rectangle((w // 2, w // 2, size - w // 2 - 1, size - w // 2 - 1), outline=GREEN_MID, width=w)
    fs = {2: 0.42, 3: 0.34, 4: 0.26}.get(len(label), 0.24)
    lf = ImageFont.truetype(FONT, int(size * fs))
    tw = d.textlength(label, font=lf)
    x, y = (size - tw) / 2, size * 0.40 - size * fs / 2
    d.text((x, y), label, font=lf, fill=GREEN)
    pf = ImageFont.truetype(FONT, int(size * 0.13))
    d.text((size * 0.14, size * 0.70), ">_", font=pf, fill=GREEN_MID)
    d.rectangle((size * 0.42, size * 0.72, size * 0.50, size * 0.82), fill=GREEN)
    return img


def theme_source(dest: Path) -> None:
    """Writes the ARK theme source (themes/ark) that backend's theme pipeline packages for every era."""
    import json
    icons = dest / "icons"
    icons.mkdir(parents=True, exist_ok=True)
    for i, (bid, label) in enumerate(sorted(APPS.items())):
        app_icon(label, i).save(icons / f"{bid}.png")
    wallpaper(1290, 2796).save(dest / "wallpaper.png")
    wallpaper(1290, 2796, seed=11).save(dest / "lockscreen.png")
    (dest / "theme.json").write_text(json.dumps({
        "id": "com.arkproject.theme", "name": "ARK", "version": "1.0.0", "author": "ARK Project",
        "maintainer": "ARK Project", "palette_colors": 16,
        "description": "ARK Project terminal theme: phosphor green on black. One source, every engine "
                       "(WinterBoard, Anemone, SnowBoard) and every scheme (rootful, rootless, roothide)."}, indent=2) + "\n")


def svg_mark() -> str:
    """Vector mark: binary rows clipped to the ark. Tiny, scales anywhere (desktop app, web, print)."""
    hull, keel, house, windows = geometry()
    pts = lambda p: " ".join(f"{x:.0f},{y:.0f}" for x, y in p)  # noqa: E731
    rnd = random.Random(7)
    rows = "\n".join(f'<text x="44" y="{y}">{"".join(rnd.choice("01") for _ in range(76))}</text>'
                     for y in range(210, 770, 21))
    win = "".join(f'<rect x="{a:.0f}" y="{b:.0f}" width="{c-a:.0f}" height="{e-b:.0f}"/>' for a, b, c, e in windows)
    water = "\n".join(f'<text x="48" y="{y}" opacity="{o}">{"".join(rnd.choice("01") for _ in range(66))}</text>'
                      for y, o in ((800, .8), (850, .6), (900, .4), (950, .2)))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" role="img" aria-label="ARK Project">
<title>ARK Project</title>
<defs>
 <mask id="ark" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">
  <rect width="1024" height="1024" fill="#000"/>
  <g fill="#fff"><polygon points="{pts(hull)}"/><polygon points="{pts(keel)}"/><polygon points="{pts(house)}"/></g>
  <g fill="#000">{win}<rect x="276" y="468" width="472" height="12"/></g>
 </mask>
</defs>
<rect width="1024" height="1024" fill="#050906"/>
<g font-family="DejaVu Sans Mono, Menlo, Consolas, monospace" font-weight="700" font-size="22" letter-spacing="-0.5">
 <g fill="#33FF66" mask="url(#ark)">
{rows}
 </g>
 <g fill="#125C28">
{water}
 </g>
</g>
</svg>
'''


def main() -> None:
    OUT.mkdir(exist_ok=True)
    (OUT / "ark-mark.svg").write_text(svg_mark())
    for px in (1024, 512, 180, 120, 114, 60, 57):
        ark_mark(px).convert("RGB").save(OUT / f"ark-icon-{px}.png")
    ark_mark(1024, background=False).save(OUT / "ark-mark-transparent-1024.png")
    ark_mark(64).convert("RGB").save(OUT / "CydiaIcon.png")          # repo icon (Cydia/Sileo/Zebra)
    ark_mark(128).convert("RGB").save(OUT / "CydiaIcon@2x.png")
    wordmark().convert("RGB").save(OUT / "ark-wordmark.png")
    wallpaper(1290, 2796).save(OUT / "ark-wallpaper.png")
    import json
    theme_source(HERE.parent / "themes" / "ark")
    res = HERE.parent / "hub" / "app" / "Resources"   # ARK app icons, every size iOS 3 through current asks for
    res.mkdir(parents=True, exist_ok=True)
    for name, px in (("Icon", 57), ("Icon@2x", 114), ("Icon-60@2x", 120), ("Icon-60@3x", 180), ("Icon-72", 72),
                     ("Icon-72@2x", 144), ("Icon-76", 76), ("Icon-76@2x", 152), ("Icon-83.5@2x", 167),
                     ("Icon-Small", 29), ("Icon-Small@2x", 58), ("Icon-Small@3x", 87)):
        ark_mark(px).convert("RGB").save(res / f"{name}.png")
    (HERE.parent / "backend" / "jailbird_server" / "repo" / "assets").mkdir(exist_ok=True)
    for n in ("CydiaIcon.png", "CydiaIcon@2x.png"):
        (HERE.parent / "backend" / "jailbird_server" / "repo" / "assets" / n).write_bytes((OUT / n).read_bytes())
    (HERE / "palette.json").write_text(json.dumps({
        "name": "ARK Project", "font": "monospace (DejaVu Sans Mono Bold / Menlo / Courier on old iOS)",
        "black": "#050906", "green": "#33FF66", "green_highlight": "#B4FFC4", "green_mid": "#1FBE4E",
        "green_dim": "#125C28"}, indent=2) + "\n")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build executable recipes for every jailbreak tool and restore route.

Sources (each recipe records which one it came from):
  - ios.cfw.guide  (github.com/cfw-guide/ios.cfw.guide, en_US)  jailbreak + restore guides
  - Legacy iOS Kit wiki (github.com/LukeZGD/Legacy-iOS-Kit.wiki)  32-bit / A5-A13 restore routes
  - AppleDB (github.com/littlebyteorg/appledb)  which guide applies to which device+firmware

Usage:
  python3 build_recipes.py <appledb> <ios.cfw.guide repo> <Legacy-iOS-Kit.wiki repo>

Outputs (next to this script):
  recipes.json            all recipes, recipe.schema.json format
  HOST_ENVIRONMENTS.md    per recipe: what computer setup it needs (OS, iTunes, runtimes, 32-bit, compat mode)
Extraction is heuristic (parsed from markdown). Every field that was inferred rather than
read verbatim is marked so in the schema; HOST_FACTS holds facts verified by hand.
"""
import glob, json, os, re, subprocess, sys

APPLEDB, CFW, LIKWIKI = sys.argv[1], sys.argv[2], sys.argv[3]
OUT = os.path.dirname(os.path.abspath(__file__))
CFW_EN = os.path.join(CFW, "docs", "en_US")
CFW_BASE = "https://ios.cfw.guide"
LIK_BASE = "https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/"


def git_rev(p):
    return subprocess.run(["git", "-C", p, "log", "-1", "--format=%H %cs"], capture_output=True, text=True).stdout.strip()


# --- hand-verified host facts (override / add to what parsing finds) ----------------------
HOST_FACTS = {
    "palera1n": [
        {"fact": "macOS build (palera1n-macos-x86_64 v2.4) declares minimum macOS 10.8 (LC_VERSION_MIN_MACOSX): runs on Intel Macs from 10.8, including 10.12.6.",
         "verified": "binary inspection of toolbox/releases/palera1n/palera1n-macos-x86_64"},
    ],
    "redsn0w": [
        {"fact": "32-bit Intel binary: will not run on macOS 10.15 Catalina or later. USB issues may occur on macOS 10.11+ and Windows 10+.",
         "verified": "The Apple Wiki, Redsn0w page"},
        {"fact": "On this project's hardware, Windows failed to catch an iPhone 3G in DFU where the MacBook Air (10.12.6) did.",
         "verified": "observed, Dec 17-18 2026"},
    ],
    "p0sixspwn": [
        {"fact": "The macOS app (p0sixspwn-v1.0.8-mac.zip) is a 32-bit Intel (Mach-O i386) binary only. "
                 "It cannot run on macOS 10.15 Catalina or later, or on any Apple Silicon Mac.",
         "verified": "binary inspected with `file` (toolbox/ipod-touch-4-ios6/p0sixspwn-v1.0.8-mac.zip)"},
    ],
}

# --- markdown helpers -------------------------------------------------------------------
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)[^)]*\)")
RLINK = re.compile(r'<router-link to="([^"]+)">([^<]+)</router-link>')


def inline_includes(text, depth=0):
    if depth > 3:
        return text
    def rep(m):
        p = os.path.join(CFW, m.group(1).lstrip("./"))
        if os.path.isdir(p):
            return ""
        try:
            return inline_includes(open(p, encoding="utf-8").read(), depth + 1)
        except OSError:
            return ""
    return re.sub(r"!!!include\(([^)]+)\)!!!", rep, text)


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    fm, body = {}, text
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip()
    return fm, body


def clean(s):
    s = RLINK.sub(lambda m: m.group(2), s)
    return re.sub(r"\s+", " ", s).strip()


def links_in(s):
    out = [{"label": a, "url": (CFW_BASE + b if b.startswith("/") else b)} for a, b in LINK.findall(s)]
    out += [{"label": b, "url": CFW_BASE + a} for a, b in RLINK.findall(s)]
    return out


DEVICE_WORDS = re.compile(r"\b(on your (iOS )?device|tap|Settings|home ?screen|DFU|hold|press|button|"
                          r"Safari|passcode|Trust This Computer|swipe|respring|open the .* app)\b", re.I)
COMPUTER_WORDS = re.compile(r"\b(download|extract|unzip|terminal|run `|run the|command|install .*(on your computer|iTunes)|"
                            r"Sideloadly|AltServer|AltStore|drag|cd |\.exe|\.dmg|python|sudo|chmod|xattr)\b", re.I)


def actor(text):
    d, c = bool(DEVICE_WORDS.search(text)), bool(COMPUTER_WORDS.search(text))
    if "DFU" in text or re.search(r"\b(hold|press)\b.*\bbutton", text, re.I):
        return "device_user"          # physical buttons: a human must do it
    if d and not c:
        return "device_user"
    if c and not d:
        return "computer"
    return "either"


def steps_from(block):
    """Numbered list items (with their indented sub-bullets) in reading order."""
    steps, cur = [], None
    for line in block.splitlines():
        m = re.match(r"^(\d+)\.\s+(.*)", line)
        if m:
            cur = {"n": len(steps) + 1, "text": m.group(2)}
            steps.append(cur)
            continue
        if cur is not None and re.match(r"^\s{2,}(-|\*|\d+\.)\s+", line):
            cur.setdefault("details", []).append(re.sub(r"^\s+(-|\*|\d+\.)\s+", "", line))
        elif cur is not None and line.strip() == "":
            continue
        elif cur is not None and not line.startswith(" ") and not re.match(r"^\d+\.", line):
            cur = None
    out = []
    for s in steps:
        full = s["text"] + " " + " ".join(s.get("details", []))
        out.append({"n": s["n"], "text": clean(s["text"]),
                    **({"details": [clean(x) for x in s["details"]]} if s.get("details") else {}),
                    "links": links_in(full), "actor": actor(full)})
    return out


def admonitions(body):
    out = []
    for kind, inner in re.findall(r"^:::\s*(danger|warning|tip|info)[^\n]*\n(.*?)\n:::\s*$", body, re.S | re.M):
        t = clean(inner)
        if t:
            out.append({"level": kind, "text": t})
    return out


def requirements(body):
    reqs = []
    for m in re.finditer(r"^#+\s*Requirements\s*\n(.*?)(?=^#|\Z|^:::)", body, re.S | re.M):
        for line in m.group(1).splitlines():
            if re.match(r"^\s*-\s+", line):
                reqs.append({"text": clean(re.sub(r"^\s*-\s+", "", line)), "links": links_in(line)})
    for s in re.findall(r"([^\n]*You will need[^\n]*)", body):
        reqs.append({"text": clean(s), "links": links_in(s)})
    return reqs


# --- host environment extraction ---------------------------------------------------------
MAC_NAMES = ["Cheetah", "Puma", "Jaguar", "Panther", "Tiger", "Leopard", "Snow Leopard", "Lion", "Mountain Lion",
             "Mavericks", "Yosemite", "El Capitan", "Sierra", "High Sierra", "Mojave", "Catalina", "Big Sur",
             "Monterey", "Ventura", "Sonoma", "Sequoia", "Tahoe"]
ENV_PATTERNS = {
    "itunes_versions": re.compile(r"iTunes\s+(?:version\s+)?(\d+(?:\.\d+)+)", re.I),
    "macos_versions": re.compile(r"(?:macOS|OS X|Mac OS X)\s+(\d+\.\d+(?:\.\d+)?)", re.I),
    "macos_names": re.compile(r"(?:macOS|OS X)\s+(" + "|".join(sorted(MAC_NAMES, key=len, reverse=True)) + r")", re.I),
    "windows_versions": re.compile(r"Windows\s+(XP|Vista|7|8\.1|8|10|11)\b", re.I),
}
FLAGS = {
    "needs_32bit_or_old_os": re.compile(r"32-bit|i386|older|or older|or earlier", re.I),
    "compat_mode": re.compile(r"compatibility mode|Modalità compatibilità", re.I),
    "wine_unsupported": re.compile(r"Wine (will not|won't|does not|doesn't) work", re.I),
    "virtual_machine": re.compile(r"\bvirtual machine\b|\bVM\b|VMware|VirtualBox|Parallels|UTM", re.I),
    "linux_live_usb": re.compile(r"live USB|palen1x|odysseyn1x|bootable USB", re.I),
    "rosetta": re.compile(r"Rosetta", re.I),
    "python3": re.compile(r"python ?3", re.I),
    "python2": re.compile(r"python ?2", re.I),
    "java": re.compile(r"\bJava\b", re.I),
    "sideloader": re.compile(r"Sideloadly|AltStore|AltServer|Cydia Impactor|Impactor", re.I),
    "trollstore": re.compile(r"TrollStore", re.I),
    "safari_on_device": re.compile(r"\bSafari\b", re.I),
    "itunes_uninstall_reinstall": re.compile(r"Uninstall .*Apple|appwiz\.cpl", re.I),
}


def host_os_of(name, body):
    t = (name + " " + body[:400]).lower()
    oses = []
    if re.search(r"\bmac(os)?\b|os x", t):
        oses.append("macos")
    if "windows" in t:
        oses.append("windows")
    if "linux" in t:
        oses.append("linux")
    if not oses and re.search(r"safari|on-device|no computer|trollstore", t):
        oses.append("device_only")
    return oses


def env_of(text):
    env = {}
    for k, rx in ENV_PATTERNS.items():
        vals = sorted(set(m if isinstance(m, str) else m[0] for m in rx.findall(text)))
        if vals:
            env[k] = vals
    flags = [k for k, rx in FLAGS.items() if rx.search(text)]
    if flags:
        env["flags"] = flags
    return env


def split_tabs(body):
    """Return [(tab_name, tab_body)] for the guide's main tab groups; ('', body) if none."""
    tabs = list(re.finditer(r'^::::\s*tab\s+name="([^"]+)"[^\n]*\n(.*?)^::::\s*$', body, re.S | re.M))
    if not tabs:
        return [("", body)]
    pre = body[:tabs[0].start()]
    out = [(m.group(1), pre + "\n" + m.group(2)) for m in tabs]
    return out


def parse_page(path, source_url, origin):
    raw = open(path, encoding="utf-8").read()
    fm, body = frontmatter(raw)
    body = inline_includes(body)
    variants = []
    for name, tb in split_tabs(body):
        st = steps_from(tb)
        if not st:
            continue
        variants.append({"name": name or "default", "host_os": host_os_of(name, tb), "host_env": env_of(name + "\n" + tb),
                         "steps": st,
                         "step_actors": {a: sum(1 for s in st if s["actor"] == a) for a in ("computer", "device_user", "either")}})
    return {"title": fm.get("title") or os.path.basename(path), "source": {"url": source_url, "origin": origin},
            "package_manager": fm.get("pkgman"), "requirements": requirements(body),
            "notices": admonitions(body), "host_env_page": env_of(body), "variants": variants}


# --- index ios.cfw.guide pages by permalink ------------------------------------------------
cfw_pages = {}
for p in glob.glob(os.path.join(CFW_EN, "**", "*.md"), recursive=True):
    fm, _ = frontmatter(open(p, encoding="utf-8").read())
    if fm.get("permalink"):
        cfw_pages[fm["permalink"].rstrip("/")] = p

recipes = []
TYPE_MAP = {"untethered": "untethered", "semi-untethered": "semi-untethered", "semi-tethered": "semi-tethered",
            "tethered": "tethered"}


def norm_type(t):
    return TYPE_MAP.get((t or "").lower().replace("(safari)", "").strip())


def rid(*parts):
    return re.sub(r"[^a-z0-9]+", "-", "-".join(p for p in parts if p).lower()).strip("-")


# --- jailbreak recipes (one per AppleDB guide entry; stub when a tool has none) ---------------
for f in sorted(glob.glob(os.path.join(APPLEDB, "jailbreakFiles", "*.json"))
                + glob.glob(os.path.join(APPLEDB, "jailbreakFiles", "legacy", "*.json"))):
    d = json.load(open(f, encoding="utf-8"))
    info = d.get("info", {})
    guides = [g for g in (info.get("guide") or []) if g.get("url")]
    base = {"kind": "jailbreak", "tool": d["name"], "jailbreak_type": norm_type(info.get("type")),
            "via_safari": "(safari)" in (info.get("type") or "").lower(),
            "website": (info.get("website") or {}).get("url"), "latest_version": info.get("latestVer"),
            "appledb_notes": info.get("notes")}
    if not guides:
        recipes.append({"id": rid("jb", d["name"]), **base, "status": "needs_authoring",
                        "status_reason": "No install guide on ios.cfw.guide; steps must be written from the tool's own docs",
                        "applies_to": {"scope": "tool_compatibility"}, "variants": [], "requirements": [], "notices": []})
        continue
    for g in guides:
        url = g["url"].rstrip("/")
        scoped = {"devices": g.get("devices"), "firmwares": g.get("firmwares")} if (g.get("devices") or g.get("firmwares")) else {}
        page = cfw_pages.get(url)
        r = {"id": rid("jb", d["name"], url.strip("/")), **base,
             "guide_name": g.get("name") or g.get("text"),
             "applies_to": {"scope": "guide_scoped" if scoped else "tool_compatibility", **scoped},
             "post_install_package_manager": g.get("pkgman")}
        if page:
            parsed = parse_page(page, CFW_BASE + url, "ios.cfw.guide")
            r.update({"status": "parsed_from_guide" if parsed["variants"] else "guide_has_no_numbered_steps", **parsed})
        else:
            r.update({"status": "needs_authoring", "status_reason": f"Guide {url} not found in ios.cfw.guide en_US",
                      "variants": [], "requirements": [], "notices": []})
        recipes.append(r)

# --- restore-route recipes -------------------------------------------------------------------
ROUTES = {
    # route method (as in build_paths.py) -> list of (source page, origin)
    "signed_restore": [("/updating-blobless", "cfw")],
    "ota_downgrade": [("OTA-Downgrade", "lik"), ("Restore-32-bit-Device", "lik"), ("Restore-A7-Device-to-iOS-10.3.3", "lik")],
    "blobless_legacy": [("Restore-iPhone-4-and-older", "lik")],
    "powdersn0w": [("powdersn0w", "lik"), ("Restore-iPhone-4-and-older", "lik"), ("Restore-32-bit-Device", "lik")],
    "dra_v6": [("DRA-v6", "lik"), ("Restore-32-bit-Device", "lik")],
    "touch4_ios7": [("touch4-ios7", "lik")],
    "touch3_ipad1_ios6_7": [("touch3-ios6", "lik")],
    "tethered_32bit": [("Restore-Downgrade", "lik"), ("checkm8-a5", "lik")],
    "blobs_32bit": [("Restore-32-bit-Device", "lik"), ("Saving-SHSH-blobs", "lik")],
    "futurerestore": [("/futurerestore", "cfw"), ("futurerestore", "lik")],
    "turdus_merula_tethered": [("/turdusmerula-tethered-macos", "cfw"), ("/turdusmerula-tethered-linux", "cfw")],
    "turdus_merula_blobs": [("/turdusmerula-macos", "cfw"), ("/turdusmerula-linux", "cfw")],
    "a12a13_tethered": [("A12-A13-Tethered", "lik"), ("usbliter8", "lik")],
}
for method, srcs in ROUTES.items():
    for page, origin in srcs:
        if origin == "cfw":
            path = cfw_pages.get(page)
            url = CFW_BASE + page
        else:
            path = os.path.join(LIKWIKI, page + ".md")
            url = LIK_BASE + page
        if not path or not os.path.exists(path):
            recipes.append({"id": rid("route", method, page), "kind": "restore", "route": method, "status": "needs_authoring",
                            "status_reason": f"Source page {page} not found", "variants": [], "requirements": [], "notices": []})
            continue
        parsed = parse_page(path, url, "ios.cfw.guide" if origin == "cfw" else "Legacy iOS Kit wiki")
        recipes.append({"id": rid("route", method, page), "kind": "restore", "route": method,
                        "status": "parsed_from_guide" if parsed["variants"] else "guide_has_no_numbered_steps",
                        "applies_to": {"scope": "route_rules", "see": "matrix/paths_by_device.json"}, **parsed})

# --- tools the matrix picks whose steps live under another name, or nowhere --------------------
def step(n, text, actor, details=None):
    return {"n": n, "text": text, "actor": actor, "links": [], **({"details": details} if details else {})}

ALIASES = {
    # matrix tool name: (source page, origin, note)
    "Fugu14": ("/installing-unc0ver-fugu14", "cfw",
               "Fugu14 is installed as an untether alongside unc0ver (arm64e, iOS 14.3-14.5.1)."),
    "Legacy iOS Kit": ("Jailbreaking-with-Legacy-iOS-Kit", "lik",
                       "Ramdisk method, no restore needed. Untethered. A5(X) needs checkm8-a5 except iOS 5.0-6.1.2 (g1lbertJB)."),
    "Dopamine (pwnerblu fork)": ("A12-A13-Tethered", "lik",
                                 "Only for A12/A13 devices on Legacy iOS Kit tethered restores (iOS 15-16); regular Dopamine crashes there."),
    "Taurine 1.1.3": ("A12-A13-Tethered", "lik", "Only Taurine 1.1.3 on A12/A13 tethered restores, iOS 14.0-14.3."),
    "Legacy iOS Kit (custom IPSW jailbreak)": ("touch4-ios7", "lik", "Jailbreak is built into the custom IPSW for iPod touch 4 on iOS 7."),
    "Seas0nPass": ("Apple-TV-2-and-3", "lik", "Apple TV 2/3: Legacy iOS Kit performs this jailbreak today (uses blackb0x resources); the original tool isn't needed."),
    "EtasonATV": ("Apple-TV-2-and-3", "lik", "Apple TV 2/3: Legacy iOS Kit performs this jailbreak today; the original tool isn't needed."),
    "unthredeh4il": ("Apple-TV-2-and-3", "lik", "Apple TV 2/3: Legacy iOS Kit performs this jailbreak today; the original tool isn't needed."),
    "opensn0w": ("Apple-TV-2-and-3", "lik", "Apple TV 2/3: Legacy iOS Kit performs this jailbreak today; the original tool isn't needed."),
}
# checkra1n: English guides were removed from ios.cfw.guide; recovered from its git history (commit c030da0, 2026-06-24)
RECOVERED = os.path.join(OUT, "recovered", "checkra1n")
CHECKRA1N_PAGES = [("ra1n-macos.md", "macOS"), ("ra1n-linux.md", "Linux")]
EXTRA_NOTICES = {
    "Fugu14": [{"level": "danger", "text": "Recovery if the untether bootloops (Fugu14 README): boot to Recovery, `irecovery -s`, then `setenv boot-args no_untether`, `saveenv`, `reboot`. If still stuck: `setenv boot-args untether_force_restore`, `saveenv`, `reboot`. Never enable the 'fast untether'."}],
}
recipes = [r for r in recipes if not (r.get("tool") in ALIASES and r["status"] == "needs_authoring")]
for tool, (page, origin, note) in ALIASES.items():
    path = cfw_pages.get(page) if origin == "cfw" else os.path.join(LIKWIKI, page + ".md")
    url = (CFW_BASE + page) if origin == "cfw" else (LIK_BASE + page)
    parsed = parse_page(path, url, "ios.cfw.guide" if origin == "cfw" else "Legacy iOS Kit wiki")
    parsed["notices"] = EXTRA_NOTICES.get(tool, []) + parsed["notices"]
    recipes.append({"id": rid("jb", tool, page), "kind": "jailbreak", "tool": tool, "alias_note": note,
                    "status": "parsed_from_guide" if parsed["variants"] else "guide_has_no_numbered_steps",
                    "applies_to": {"scope": "tool_compatibility"}, **parsed})

recipes = [r for r in recipes if r.get("tool") != "checkra1n" or r["status"] == "parsed_from_guide"]
for fname, label in CHECKRA1N_PAGES:
    parsed = parse_page(os.path.join(RECOVERED, fname), CFW_BASE + "/installing-odysseyra1n/" + label.lower(), "ios.cfw.guide (recovered from git history c030da0, 2026-06-24)")
    for v in parsed["variants"]:
        if v["name"] == "default":
            v["name"] = label
            v["host_os"] = [label.lower()]
    recipes.append({"id": rid("jb", "checkra1n", "odysseyra1n", label), "kind": "jailbreak", "tool": "checkra1n",
                    "jailbreak_type": "semi-tethered", "status": "parsed_from_guide" if parsed["variants"] else "guide_has_no_numbered_steps",
                    "applies_to": {"scope": "tool_compatibility"}, "alias_note": "iOS devices; for Apple TV use the installing-checkra1n-tv guides", **parsed})
for page, label in (("/installing-checkra1n-tv/macos", "macOS"), ("/installing-checkra1n-tv/linux", "Linux")):
    if page in cfw_pages:
        parsed = parse_page(cfw_pages[page], CFW_BASE + page, "ios.cfw.guide")
        for v in parsed["variants"]:
            if v["name"] == "default":
                v["name"] = label; v["host_os"] = [label.lower()]
        recipes.append({"id": rid("jb", "checkra1n", "tv", label), "kind": "jailbreak", "tool": "checkra1n", "jailbreak_type": "semi-tethered",
                        "status": "parsed_from_guide" if parsed["variants"] else "guide_has_no_numbered_steps",
                        "applies_to": {"scope": "family", "family": "Apple TV"}, **parsed})

# Apple Watch proof-of-concept tools: catalogued, never run by the hub
for tool in ("OverCl0ck", "jelbrekTime"):
    recipes = [r for r in recipes if r.get("tool") != tool]
    recipes.append({"id": rid("jb", tool), "kind": "jailbreak", "tool": tool, "status": "research_only",
                    "status_reason": "Proof-of-concept for early watchOS; no usable public jailbreak. Catalogued for completeness; the hub must not attempt it.",
                    "applies_to": {"scope": "tool_compatibility"}, "variants": [], "requirements": [], "notices": []})

# A12/A13 tethered jailbreaks: the Legacy iOS Kit page uses bullets, so its documented steps are structured here.
A12_SRC = {"url": LIK_BASE + "A12-A13-Tethered", "origin": "Legacy iOS Kit wiki (documented; structured by hand)"}
A12_BOOT = [step(1, "Pwn the device with the usbliter8 board (Waveshare RP2350 USB-A): device in DFU into the board's USB-A port, wait for steady green LED", "device_user"),
            step(2, "Move the device to the computer and run `./restore.sh --just-boot --build-id=<target build>` (Legacy iOS Kit 'Just Boot'); needed after every reboot", "computer")]
A12_TROLL = [step(3, "iOS 14-15: install TrollStore with the TrollHelperOTA method (ios.cfw.guide/installing-trollstore-trollhelperota). iOS 16: Legacy iOS Kit main menu > Install TrollStore (TrollRestore). iOS 13: no TrollStore, sideload instead", "either")]
for tool, jb in (("Dopamine (pwnerblu fork)", [
        step(4, "Download the pwnerblu Dopamine fork IPA from github.com/pwnerblu/Dopamine/releases (NOT regular Dopamine: it crashes on these restores)", "computer"),
        step(5, "Install the IPA through TrollStore, open it, tap Jailbreak", "device_user")]),
                 ("Taurine 1.1.3", [
        step(4, "Download Taurine 1.1.3 only: github.com/Odyssey-Team/Taurine/releases/download/1.1.3/Taurine-1.1.3.ipa (works on 14.0-14.3 only; newer versions hang at 'waiting for amfidebilitate')", "computer"),
        step(5, "Install through TrollStore, open, tap Jailbreak; on ERR_JAILBREAK force-close and retry (don't switch Taurine versions)", "device_user")])):
    recipes = [r for r in recipes if r.get("tool") != tool]
    recipes.append({"id": rid("jb", tool, "a12-a13-tethered"), "kind": "jailbreak", "tool": tool, "jailbreak_type": "semi-untethered",
                    "status": "authored_from_doc", "applies_to": {"scope": "route_rules", "see": "paths_by_device.json a12a13_tethered"},
                    "source": A12_SRC,
                    "requirements": [{"text": "Device restored with Legacy iOS Kit's A12/A13 tethered restore; usbliter8 board; macOS or Linux", "links": []}],
                    "notices": [{"level": "warning", "text": "Tethered restore: passcode and Face/Touch ID can't be set up (BPR); haptic Home button may not work."}],
                    "variants": [{"name": "macOS/Linux (Legacy iOS Kit)", "host_os": ["macos", "linux"], "host_env": {"flags": ["trollstore"]},
                                  "steps": A12_BOOT + A12_TROLL + jb,
                                  "step_actors": {"computer": 3, "device_user": 2, "either": 1}}]})

# redsn0w: no current guide anywhere. Steps authored from the tool's own flow; host facts from The Apple Wiki.
recipes = [r for r in recipes if r.get("tool") != "redsn0w"]
REDSN0W_STEPS = [
    step(1, "Download redsn0w 0.9.15b3 for this host (the final release) and verify it against manifest.json", "computer"),
    step(2, "Download the IPSW for the device's exact iOS version from firmware_links.json (needed for older iOS and for tethered 'Just boot')", "computer"),
    step(3, "Close iTunes/Finder sync. Launch redsn0w (macOS: right-click > Open; Windows: Run as administrator)", "computer"),
    step(4, "Click Jailbreak (for iOS 3.x and some 4.x: Extras > Select IPSW first and point it at the IPSW)", "computer"),
    step(5, "Tick 'Install Cydia' (optionally 'Install SSH' for file access), then Next", "computer"),
    step(6, "Follow redsn0w's DFU wizard: device off and plugged in, hold Power 3s, then Power+Home 10s, release Power and keep Home ~15s until redsn0w sees DFU", "device_user",
         ["Windows DFU detection is unreliable for some devices: switch to the Mac if it never catches (observed on iPhone 3G)"]),
    step(7, "Wait while redsn0w uploads the RAM disk and kernel; the device reboots on its own", "either"),
    step(8, "Confirm Cydia on the home screen and reboot once: if it no longer boots jailbroken, it's tethered on this unit (new bootrom) - use Extras > Just boot after every reboot", "device_user"),
]
recipes.append({
    "id": "jb-redsn0w", "kind": "jailbreak", "tool": "redsn0w", "jailbreak_type": "untethered",
    "status": "authored_unverified",
    "status_reason": "No step-by-step guide exists anymore. Steps written from the tool's own flow; confirm on the first real run before the hub automates it.",
    "applies_to": {"scope": "tool_compatibility"},
    "source": {"url": "https://theapplewiki.com/wiki/Redsn0w", "origin": "The Apple Wiki (host facts, versions) + authored steps"},
    "requirements": [{"text": "redsn0w 0.9.15b3; Windows XP or later, or Mac OS X 10.4.4+ on an Intel Mac below 10.15", "links": []}],
    "notices": [{"level": "warning", "text": "Untethered on old-bootrom units only for many versions (e.g. iPhone 3GS old bootrom); new-bootrom units are tethered. Read bootrom_revision with device_probe.sh first."},
                {"level": "warning", "text": "redsn0w can't jailbreak A5 (S5L8940) or newer devices."}],
    "variants": [
        {"name": "macOS (Intel, 10.4.4 to 10.14)", "host_os": ["macos"], "host_env": {"flags": ["needs_32bit_or_old_os"], "macos_versions": ["10.4.4", "10.14"]},
         "steps": REDSN0W_STEPS, "step_actors": {"computer": 5, "device_user": 2, "either": 1}},
        {"name": "Windows (XP or later)", "host_os": ["windows"], "host_env": {"windows_versions": ["XP", "7", "10"]},
         "steps": REDSN0W_STEPS, "step_actors": {"computer": 5, "device_user": 2, "either": 1}},
    ],
})

# --- hand-verified facts ---------------------------------------------------------------------
for r in recipes:
    if r.get("tool") in HOST_FACTS:
        r["host_facts_verified"] = HOST_FACTS[r["tool"]]

meta = {"sources": {"ios.cfw.guide": git_rev(CFW), "Legacy-iOS-Kit.wiki": git_rev(LIKWIKI), "appledb": git_rev(APPLEDB)},
        "schema": "recipe.schema.json"}
# ---------- authored recipes for tools/routes with no numbered guide (legacy_authored.py) ----------
import importlib.util as _ilu, os as _os, re as _re
_spec = _ilu.spec_from_file_location("legacy_authored", _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "legacy_authored.py"))
_LA = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_LA)
_ROOT = _os.path.abspath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", ".."))
_bad = []
for _r in _LA.RECIPES + _LA.ROUTE_RECIPES:
    for _f in _r.get("facts", []):
        _p = _os.path.join(_ROOT, _f["file"])
        _raw = open(_p, encoding="utf-8", errors="replace").read() if _os.path.exists(_p) else ""
        _ren = _re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", _raw).replace("'''", "").replace("''", "")
        _ren = _re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", "", _ren, flags=_re.S)
        _ren = _re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", _ren).replace("\xa0", " ")
        if _f["quote"] not in _raw and _f["quote"] not in _ren:
            _bad.append((_r["id"], _f["file"], _f["quote"][:60]))
if _bad:
    for _b in _bad: print("FACT FAILED:", *_b)
    raise SystemExit(1)
for _r in _LA.RECIPES + _LA.ROUTE_RECIPES:
    for _v in _r["variants"]:
        _v["step_actors"] = {a: sum(1 for x in _v["steps"] if x["actor"] == a) for a in ("computer", "device_user", "either")}
_byid = {r["id"]: r for r in recipes}
_unmatched = []
for _r in _LA.RECIPES + _LA.ROUTE_RECIPES:
    _old = _byid.get(_r["id"])
    if _old is None:
        _unmatched.append(_r["id"]); continue
    _keep = {k: _old[k] for k in ("via_safari", "website", "latest_version", "appledb_notes", "applies_to", "route") if k in _old}
    _old.clear(); _old.update(_r); _old.update(_keep)
if _unmatched: print("authored recipes with no matrix entry:", _unmatched)

with open(os.path.join(OUT, "recipes.json"), "w", encoding="utf-8") as f:
    json.dump({"meta": meta, "recipes": recipes}, f, ensure_ascii=False, indent=1)

# --- HOST_ENVIRONMENTS.md --------------------------------------------------------------------
md = ["# Host environments per recipe", "",
      "What the *computer* side needs for each recipe: OS and versions, iTunes version, runtimes, 32-bit/compat-mode quirks.",
      "Extracted from the guide text (heuristic). `Verified` lines were checked by hand.",
      f"Sources: ios.cfw.guide @ {meta['sources']['ios.cfw.guide']}, Legacy iOS Kit wiki @ {meta['sources']['Legacy-iOS-Kit.wiki']}.", ""]
for r in sorted(recipes, key=lambda r: (r["kind"], (r.get("tool") or r.get("route") or "").lower(), r["id"])):
    label = r.get("tool") or r.get("route")
    md.append(f"## {label}  `{r['id']}`")
    md.append(f"- Status: {r['status']}" + (f" ({r['status_reason']})" if r.get("status_reason") else ""))
    if r.get("source"):
        md.append(f"- Source: {r['source']['url']}")
    for v in r.get("variants", []):
        env = v["host_env"]
        bits = []
        if v["host_os"]:
            bits.append("host: " + "/".join(v["host_os"]))
        for k in ("macos_names", "macos_versions", "windows_versions", "itunes_versions"):
            if env.get(k):
                bits.append(k.replace("_", " ") + ": " + ", ".join(env[k]))
        if env.get("flags"):
            bits.append("flags: " + ", ".join(env["flags"]))
        acts = v["step_actors"]
        bits.append(f"steps: {acts['computer']} computer / {acts['device_user']} at device / {acts['either']} either")
        md.append(f"- Variant **{v['name']}**: " + "; ".join(bits))
    for req in r.get("requirements", [])[:6]:
        md.append(f"  - Requirement: {req['text']}")
    for hf in r.get("host_facts_verified", []):
        md.append(f"- Verified: {hf['fact']} ({hf['verified']})")
    md.append("")
with open(os.path.join(OUT, "HOST_ENVIRONMENTS.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")

from collections import Counter
print("recipes:", len(recipes), Counter(r["kind"] for r in recipes))
print("status:", Counter(r["status"] for r in recipes))
print("variants:", sum(len(r.get("variants", [])) for r in recipes),
      "steps:", sum(len(v["steps"]) for r in recipes for v in r.get("variants", [])))

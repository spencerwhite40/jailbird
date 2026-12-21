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

# --- hand-verified facts ---------------------------------------------------------------------
for r in recipes:
    if r.get("tool") in HOST_FACTS:
        r["host_facts_verified"] = HOST_FACTS[r["tool"]]

meta = {"sources": {"ios.cfw.guide": git_rev(CFW), "Legacy-iOS-Kit.wiki": git_rev(LIKWIKI), "appledb": git_rev(APPLEDB)},
        "schema": "recipe.schema.json"}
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

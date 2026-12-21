#!/usr/bin/env python3
"""Build the jailbreak recipe matrix: every iOS device x every firmware it ran
-> every jailbreak tool that works on it, ranked.

Source: AppleDB (https://github.com/littlebyteorg/appledb), the community
database behind appledb.dev. Its jailbreakFiles list, per tool, the exact
device identifiers and firmware build numbers the tool supports.

Ranking (best first), per the hub's rule "favor no-computer-after-setup":
  0 Untethered        survives reboot, nothing to do
  1 Semi-untethered   after reboot, tap an app on the device; no computer
  2 Semi-tethered     after reboot, needs a computer to re-jailbreak
  3 Tethered          needs a computer just to boot
  4 Unknown/other
Ties within a tier break on AppleDB's own `priority` (lower = recommended),
then on how recent the tool's support is.

Usage: python3 build_matrix.py /path/to/appledb  (outputs next to this script)
"""
import csv, glob, json, os, subprocess, sys

APPLEDB = sys.argv[1] if len(sys.argv) > 1 else "appledb"
OUT = os.path.dirname(os.path.abspath(__file__))

TIER = {"untethered": 0, "semi-untethered": 1, "semi-tethered": 2, "tethered": 3}
TIER_NAME = {0: "untethered", 1: "semi-untethered", 2: "semi-tethered", 3: "tethered", 4: "unknown"}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def tier_of(t):
    t = (t or "").lower().replace("(safari)", "").strip()
    return TIER.get(t, 4)


def vkey(v):
    out = []
    for part in (v or "0").split(" ")[0].split("."):
        out.append(int(part) if part.isdigit() else 0)
    return out


# --- devices -----------------------------------------------------------------
devices = {}
FAMILIES = ("iPhone", "iPad", "iPod touch", "Apple TV", "Apple Watch", "HomePod", "iBridge",
            "iPod", "iPod nano", "iPod mini", "iPod Shuffle")
for fam in FAMILIES:
    for p in glob.glob(os.path.join(APPLEDB, "deviceFiles", fam, "*.json")):
        d = load(p)
        ids = d.get("identifier")
        for ident in (ids if isinstance(ids, list) else [ids]):
            if not ident:
                continue
            devices[ident] = {
                "identifier": ident, "name": d.get("name"), "family": fam,
                "soc": d.get("soc") if isinstance(d.get("soc"), (str, type(None))) else ", ".join(d.get("soc")),
                "arch": d.get("arch") if isinstance(d.get("arch"), (str, type(None))) else ", ".join(d.get("arch")),
            }

# --- firmwares -----------------------------------------------------------------
firmwares = {}  # (device, build) -> fw record
for osdir in ("iOS", "iPadOS", "tvOS", "watchOS", "audioOS", "bridgeOS", "iPodOS"):
    for p in glob.glob(os.path.join(APPLEDB, "osFiles", osdir, "**", "*.json"), recursive=True):
        d = load(p)
        if d.get("internal"):
            continue
        for dev in d.get("deviceMap", []):
            if dev not in devices:
                continue
            firmwares[(dev, d["build"])] = {
                "os": d.get("osStr"), "version": d.get("version"), "build": d["build"],
                "beta": bool(d.get("beta") or d.get("rc")), "released": d.get("released"),
            }

# --- tools -------------------------------------------------------------------
tools = []
for p in sorted(glob.glob(os.path.join(APPLEDB, "jailbreakFiles", "*.json"))
                + glob.glob(os.path.join(APPLEDB, "jailbreakFiles", "legacy", "*.json"))):
    d = load(p)
    info = d.get("info", {})
    pairs = set()
    for c in d.get("compatibility", []):
        for dev in c.get("devices", []):
            for b in c.get("firmwares", []):
                pairs.add((dev, b))
    raw_type = info.get("type")
    tools.append({
        "name": d["name"], "type": raw_type, "tier": tier_of(raw_type),
        "via_safari": "(safari)" in (raw_type or "").lower(),
        "priority": d.get("priority") if d.get("priority") is not None else 50,
        "website": (info.get("website") or {}).get("url"),
        "latest_version": info.get("latestVer"),
        "notes": info.get("notes"),
        "source_file": os.path.relpath(p, APPLEDB),
        "pairs": pairs,
    })

# --- per-version type overrides + verification ---------------------------------------
# AppleDB gives ONE type per tool. OVERRIDES fix the versions/devices where reality differs,
# each with a source. VERIFIED lists where a tool's type is confirmed by its own guide/README.
# Rows whose type rests only on AppleDB's label get recipe_type_verified=false and rank below
# confirmed tools of the same tier.
CFW = sys.argv[2] if len(sys.argv) > 2 else None

OVERRIDES = [
    # tool, from, to, effective type, verified, reason, device filter (None|set|"arm64"|"armv7"), extra step
    ("Carbon", "9.3.5", "9.3.6", "untethered", True,
     "ios.cfw.guide using-carbon: untethered on 9.3.5/9.3.6 only after installing the untether package ('Untethering (9.3.5/9.3.6)')",
     None, "Install the untether package after jailbreaking"),
    ("Socket", "10.3.2", "10.3.4", "semi-untethered", True,
     "ios.cfw.guide installing-socket + AppleDB note: iPad 4 on 10.3.2-10.3.4 is not untethered by default; enabling it fails to boot ~7% of the time",
     {"iPad3,4", "iPad3,5", "iPad3,6"}, "Optional: enable 'Install Untether' in Socket (accepts ~7% boot failures)"),
    ("kok3shi9", "9.2", "9.3.4", "untethered", True,
     "ios.cfw.guide installing-kok3shi9: 'kokeshi 9.2-9.3.4 Untether' package, 64-bit only",
     "arm64", "Install 'kokeshi 9.2-9.3.4 Untether' from kok3shidoll.github.io/kokeshi9 in Cydia"),
    ("JailbreakMe 4.0", "9.1", "9.3.4", "untethered", True,
     "ios.cfw.guide using-jailbreakme-4.0: with EverUntether, untethered on every 32-bit device on 9.1-9.3.4",
     "armv7", "Use the untethered page (lukezgd.github.io/jbme4/untethered.html)"),
    ("Home Depot", "9.1", "9.3.4", "untethered", True,
     "ios.cfw.guide installing-homedepot + AppleDB note: untethered through add-on package on 9.1-9.3.4",
     None, "Install the untether package in Cydia after jailbreaking"),
    ("Legacy iOS Kit", "4.2.9", "4.2.10", "semi-tethered", True,
     "Legacy iOS Kit wiki/Restore-Downgrade: jailbreak is untethered except 4.2.9 and 4.2.10 (semi-tethered)", None, None),
    ("redsn0w", "2.0", "3.1.3", "untethered", False,
     "Bootrom-dependent: untethered on old-bootrom units (iPod touch 2 non-MC, iPhone 3GS old bootrom); new-bootrom units are tethered (Dev Team release notes via techpp/softpedia). Read bootrom_revision with device_probe first.",
     {"iPod2,1", "iPhone2,1"}, "Check bootrom_revision (device_probe.sh) before choosing"),
    ("redsn0w", "4.2.9", "4.2.10", "untethered", False,
     "Unconfirmed on iPhone 4 CDMA 4.2.9/4.2.10: Legacy iOS Kit's own jailbreak is semi-tethered on these two builds and JailbreakMe 3.0 doesn't support them",
     {"iPhone3,3"}, None),
    ("JailbreakMe 2.0", "4.0", "4.9", "untethered", False,
     "AppleDB note: broken on iOS 4 due to TLS changes; would need the page served locally over plain HTTP (unverified)",
     None, "Host the exploit page on the LAN over HTTP; public site fails on iOS 4 TLS"),
]

# Tools whose type is confirmed by their own guide or README (statement quoted in UNTETHER_VERIFICATION.md)
VERIFIED_MANUAL = {
    "Fugu14": "github.com/LinusHenze/Fugu14 README: 'Untethered iOS 14 Jailbreak', arm64e on 14.3-14.5.1",
    "Legacy iOS Kit": "Legacy iOS Kit wiki/Restore-Downgrade: 'The jailbreak will be untethered' (except 4.2.9/4.2.10)",
    "EverPwnage": "ios.cfw.guide installing-everpwnage: untethered on 32-bit 7.0 to 9.3.6",
    "Lyncis": "ios.cfw.guide using-lyncis: untethered on 32-bit 7.1 to 7.1.2",
    "JailbreakMe 3.0": "ios.cfw.guide using-jailbreakme-saffron: 'JailbreakMe Saffron is an untethered jailbreak'",
    "JailbreakMe 2.0": "ios.cfw.guide using-jailbreakme-star: 'JailbreakMe Star is an untethered jailbreak'",
    "Pangu": "ios.cfw.guide installing-pangu7: 'Pangu7 is an untethered jailbreak'",
    "evasi0n": "ios.cfw.guide installing-evasi0n6: 'Evasi0n is an untethered jailbreak'",
    "limera1n": "ios.cfw.guide installing-limera1n: 'untethered jailbreak in most cases'",
    "Phœnix": "ios.cfw.guide installing-phoenix: not persistent after reboot (semi-untethered)",
}


def guide_verified_types():
    """Tool -> (type, sentence) from '<Tool> is a(n) [semi-]untethered jailbreak' / 'not persistent' statements."""
    out = {}
    if not CFW:
        return out
    import re as _re
    for p in glob.glob(os.path.join(CFW, "docs", "en_US", "jailbreak", "**", "*.md"), recursive=True):
        t = open(p, encoding="utf-8").read()
        t = _re.sub(r"<router-link[^>]*>([^<]*)</router-link>", r"\1", t)
        t = _re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
        for m in _re.finditer(r"(?:^|[.\n]\s*)([A-Za-z0-9œ][A-Za-z0-9œ\.\-]*(?: [A-Za-z0-9œ\.\-]+){0,3}?) is (?:generally )?an? (semi-untethered|untethered|semi-tethered|tethered) jailbreak", t):
            out.setdefault(m.group(1).strip().lower(), (m.group(2), os.path.relpath(p, CFW)))
        for m in _re.finditer(r"the ([A-Za-z0-9œ\.\- ]{2,40}?) jailbreak is not .persistent", t):
            out.setdefault(m.group(1).strip().lower(), ("semi-untethered", os.path.relpath(p, CFW)))
        for m in _re.finditer(r"(?:^|\n)\s*Unlike most modern jailbreaks, ([A-Za-z0-9 ]+) is persistent", t):
            out.setdefault(m.group(1).strip().lower(), ("untethered", os.path.relpath(p, CFW)))
    return out


GUIDE_TYPES = guide_verified_types()


def tool_verified(name, tier):
    if name in VERIFIED_MANUAL:
        return True, VERIFIED_MANUAL[name]
    g = GUIDE_TYPES.get(name.lower())
    if g and TIER.get(g[0]) == tier:
        return True, f"ios.cfw.guide {g[1]} states '{g[0]}'"
    if g:
        return False, f"CONFLICT: ios.cfw.guide {g[1]} says '{g[0]}', AppleDB label differs"
    return False, "AppleDB tool-level label only"


def vtuple(v):
    return tuple(vkey(v))


def dev_match(filt, dev):
    if filt is None:
        return True
    if isinstance(filt, set):
        return dev in filt
    return devices.get(dev, {}).get("arch", "").startswith(filt) if filt == "arm64" else devices.get(dev, {}).get("arch") in ("armv7", "armv7s", "armv6")


def effective(t, version, dev):
    for name, lo, hi, typ, verified, why, filt, extra in OVERRIDES:
        if t["name"] == name and vtuple(lo) <= vtuple(version) <= vtuple(hi) and dev_match(filt, dev):
            return TIER[typ], verified, why, extra
    ok, why = tool_verified(t["name"], t["tier"])
    return t["tier"], ok, (None if ok else why), None


# --- join ------------------------------------------------------------------------
rows = []
for (dev, build), fw in firmwares.items():
    hits = []
    for t in tools:
        if (dev, build) in t["pairs"]:
            tier, verified, why, extra = effective(t, fw["version"], dev)
            hits.append({"name": t["name"], "tier": tier, "verified": verified, "why": why, "extra": extra,
                         "via_safari": t["via_safari"], "priority": t["priority"]})
    hits.sort(key=lambda t: (t["tier"], not t["verified"], t["priority"], t["name"].lower()))
    dv = devices[dev]
    rows.append({
        "device": dev, "device_name": dv["name"], "family": dv["family"],
        "soc": dv["soc"], "arch": dv["arch"],
        "os": fw["os"], "version": fw["version"], "build": build, "beta": fw["beta"],
        "jailbreakable": bool(hits),
        "recipe": hits[0]["name"] if hits else None,
        "recipe_type": TIER_NAME[hits[0]["tier"]] if hits else None,
        "recipe_via_safari": hits[0]["via_safari"] if hits else None,
        "recipe_type_verified": hits[0]["verified"] if hits else None,
        "recipe_note": hits[0]["why"] if hits else None,
        "recipe_extra_step": hits[0]["extra"] if hits else None,
        "alternatives": [{"tool": t["name"], "type": TIER_NAME[t["tier"]], "verified": t["verified"]} for t in hits[1:]],
    })

rows.sort(key=lambda r: (r["family"], r["device"], vkey(r["version"]), r["build"]))

commit = subprocess.run(["git", "-C", APPLEDB, "log", "-1", "--format=%H %cs"],
                        capture_output=True, text=True).stdout.strip()

tool_index = [{k: v for k, v in t.items() if k != "pairs"} | {"pair_count": len(t["pairs"])} for t in tools]

with open(os.path.join(OUT, "jailbreak_matrix.json"), "w", encoding="utf-8") as f:
    json.dump({"source": "AppleDB littlebyteorg/appledb @ " + commit,
               "ranking": "untethered > semi-untethered > semi-tethered > tethered; tie-break AppleDB priority",
               "rows": rows}, f, ensure_ascii=False, separators=(",", ":"))
with open(os.path.join(OUT, "tools_index.json"), "w", encoding="utf-8") as f:
    json.dump(tool_index, f, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "jailbreak_matrix.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["device", "device_name", "soc", "os", "version", "build", "beta",
                "recipe", "recipe_type", "alternatives"])
    for r in rows:
        w.writerow([r["device"], r["device_name"], r["soc"], r["os"], r["version"], r["build"],
                    r["beta"], r["recipe"] or "", r["recipe_type"] or "",
                    "; ".join(f'{a["tool"]} ({a["type"]})' for a in r["alternatives"])])

# --- untether verification report --------------------------------------------------------
from collections import defaultdict
seen = defaultdict(lambda: {"best": 0, "alt": 0, "verified": set(), "notes": set()})
for r in rows:
    if r["beta"]:
        continue
    if r["recipe_type"] == "untethered":
        e = seen[r["recipe"]]; e["best"] += 1; e["verified"].add(r["recipe_type_verified"])
        if r["recipe_note"]: e["notes"].add(r["recipe_note"])
    for a in r["alternatives"]:
        if a["type"] == "untethered":
            e = seen[a["tool"]]; e["alt"] += 1; e["verified"].add(a["verified"])
rep = ["# Untethered claims: verification", "",
       "Every tool the matrix treats as untethered on at least one release build, with the evidence.",
       "`confirmed` = the tool's own guide or README states it. `label only` = AppleDB's tool-level label, not yet confirmed.",
       "Per-version corrections are in build_matrix.py OVERRIDES and listed at the bottom.", "",
       "| Tool | Picked as best | Listed as alternative | Status | Evidence |", "|---|---|---|---|---|"]
for name in sorted(seen, key=lambda n: -(seen[n]["best"] * 10 + seen[n]["alt"])):
    e = seen[name]
    tool = next((t for t in tools if t["name"] == name), None)
    ok, why = tool_verified(name, 0)
    ovs = [o for o in OVERRIDES if o[0] == name and o[3] == "untethered" and o[4]]
    if e["verified"] == {True}:
        status = "confirmed"
    elif True in e["verified"]:
        status = "confirmed for some versions"
    else:
        status = "conflict" if why.startswith("CONFLICT") else "label only"
    ev = VERIFIED_MANUAL.get(name) or (why if ok else "")
    if ovs:
        ev = "; ".join(f"{o[1]}-{o[2]}: {o[5]}" for o in ovs) + (f"; {ev}" if ev else "")
    if not ev:
        ev = why
    rep.append(f"| {name} | {e['best']} | {e['alt']} | {status} | {ev} |")
rep += ["", "## Per-version overrides", "", "| Tool | Versions | Devices | Type there | Verified | Extra step | Source |", "|---|---|---|---|---|---|---|"]
for name, lo, hi, typ, ver, why, filt, extra in OVERRIDES:
    rep.append(f"| {name} | {lo}-{hi} | {', '.join(sorted(filt)) if isinstance(filt, set) else (filt or 'all')} | {typ} | {'yes' if ver else 'no'} | {extra or ''} | {why} |")
with open(os.path.join(OUT, "UNTETHER_VERIFICATION.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(rep) + "\n")

# summary to stdout
from collections import Counter
print("source:", commit)
print("devices:", len(devices), "device x firmware rows:", len(rows), "tools:", len(tools))
rel = [r for r in rows if not r["beta"]]
print("release-build rows:", len(rel), "jailbreakable:", sum(r["jailbreakable"] for r in rel))
print("best-recipe tier (release builds):", Counter(r["recipe_type"] for r in rel))
print("top recipes:", Counter(r["recipe"] for r in rel if r["recipe"]).most_common(25))

# --- compact view: per device, contiguous release-version ranges by recipe ----
ranges = {}
for r in rows:
    if r["beta"]:
        continue
    ranges.setdefault(r["device"], []).append(r)
compact = []
md = ["# Jailbreak recipes by device (release builds)", "",
      f"Generated from AppleDB @ {commit}. Ranking: untethered > semi-untethered > semi-tethered > tethered.",
      "Each line is a run of consecutive iOS versions that share the same best recipe. Full detail and alternatives: `jailbreak_matrix.json`.", ""]
fam_seen = None
for dev in sorted(ranges, key=lambda d: (devices[d]["family"], d)):
    rs = sorted(ranges[dev], key=lambda r: (vkey(r["version"]), r["build"]))
    runs = []
    for r in rs:
        key = (r["recipe"], r["recipe_type"])
        if runs and runs[-1]["key"] == key:
            runs[-1]["to"] = r["version"]
        else:
            runs.append({"key": key, "from": r["version"], "to": r["version"]})
    dv = devices[dev]
    compact.append({"device": dev, "name": dv["name"], "soc": dv["soc"],
                    "ranges": [{"from": x["from"], "to": x["to"], "recipe": x["key"][0], "type": x["key"][1]} for x in runs]})
    if dv["family"] != fam_seen:
        md += ["", f"## {dv['family']}", ""]
        fam_seen = dv["family"]
    md.append(f"**{dv['name']}** ({dev}, {dv['soc']})")
    for x in runs:
        span = x["from"] if x["from"] == x["to"] else f"{x['from']} - {x['to']}"
        what = f"{x['key'][0]} ({x['key'][1]})" if x["key"][0] else "no public jailbreak"
        md.append(f"- {span}: {what}")
    md.append("")
with open(os.path.join(OUT, "recipes_by_device.json"), "w", encoding="utf-8") as f:
    json.dump(compact, f, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "RECIPES_BY_DEVICE.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")
print("compact view written:", len(compact), "devices")

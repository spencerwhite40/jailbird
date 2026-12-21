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
for fam in ("iPhone", "iPad", "iPod touch"):
    for p in glob.glob(os.path.join(APPLEDB, "deviceFiles", fam, "*.json")):
        d = load(p)
        devices[d["identifier"]] = {
            "identifier": d["identifier"], "name": d.get("name"), "family": fam,
            "soc": d.get("soc"), "arch": d.get("arch"),
        }

# --- firmwares -----------------------------------------------------------------
firmwares = {}  # (device, build) -> fw record
for osdir in ("iOS", "iPadOS"):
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

# --- per-version type overrides ----------------------------------------------
# AppleDB gives ONE type per tool. Some tools are only untethered on part of their
# range. Each override names the versions where the real behaviour is worse than
# the tool-level label. Conservative rule: if an untether isn't confirmed for a
# range, treat it as semi-untethered there and flag it unverified.
OVERRIDES = [
    # tool, from, to, effective type, verified?, reason
    ("Carbon", "9.3.5", "9.3.6", "semi-untethered", True,
     "ios.cfw.guide: Carbon is untethered only on 8.0-9.3.4; 9.3.5/9.3.6 must re-run the exploit after every reboot"),
    ("EverPwnage", "9.1", "9.3.6", "semi-untethered", False,
     "Untether reported for 8.0-9.0.2 only (EverPwnage v1.1); AppleDB lists later versions without confirming the untether there"),
]

def vtuple(v):
    return tuple(vkey(v))

def effective(t, version):
    for name, lo, hi, typ, verified, why in OVERRIDES:
        if t["name"] == name and vtuple(lo) <= vtuple(version) <= vtuple(hi):
            return TIER[typ], verified, why
    return t["tier"], True, None

# --- join ------------------------------------------------------------------------
rows = []
for (dev, build), fw in firmwares.items():
    hits = []
    for t in tools:
        if (dev, build) in t["pairs"]:
            tier, verified, why = effective(t, fw["version"])
            hits.append({"name": t["name"], "tier": tier, "verified": verified, "why": why,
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

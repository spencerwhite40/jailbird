#!/usr/bin/env python3
"""Stage 2: restore paths (downgrade / upgrade / sideways) + firmware links.

Run AFTER build_matrix.py:
    python3 build_matrix.py /path/to/appledb
    python3 build_paths.py  /path/to/appledb

What it adds
------------
1. firmware_links.json  device -> build -> Apple's official IPSW URL(s), SHA-256,
   size, whether the link is still live, and OTA links for OTA-signed targets.
2. paths_by_device.json device -> every restore route it supports: method, the
   exact target versions/builds, whether the device boots on its own afterward,
   what it requires (nothing / SHSH blobs / a hardware board), caveats, and the
   jailbreak recipe waiting at each destination.
3. Every row of jailbreak_matrix.json gains `plan`: the best way to end up
   jailbroken starting from that device+version, comparing "stay and jailbreak"
   against every route. Two answers: best with no requirements, and best overall.

Route rules come from Legacy iOS Kit's README + wiki (LukeZGD/Legacy-iOS-Kit),
turdus merula's release notes / ios.cfw.guide, and AppleDB's signing snapshot.
Each rule cites its source in RULE_SOURCES. Signing status is a SNAPSHOT: the hub
must re-check live with Apple's TSS server before acting on it.
"""
import csv, glob, json, os, sys

APPLEDB = sys.argv[1] if len(sys.argv) > 1 else "appledb"
OUT = os.path.dirname(os.path.abspath(__file__))
TIER = {"untethered": 0, "semi-untethered": 1, "semi-tethered": 2, "tethered": 3}
TIER_NAME = {v: k for k, v in TIER.items()}
REQ_RANK = {"none": 0, "blobs": 1, "hardware": 2, "blobs+hardware": 3}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def vkey(v):
    out = []
    for part in (v or "0").split(" ")[0].split("."):
        out.append(int(part) if part.isdigit() else 0)
    while len(out) < 3:
        out.append(0)
    return tuple(out)


matrix = load(os.path.join(OUT, "jailbreak_matrix.json"))
rows = matrix["rows"]
row_by_db = {(r["device"], r["build"]): r for r in rows}
release = {}
for r in rows:
    if not r["beta"]:
        release.setdefault(r["device"], []).append(r)
for d in release:
    release[d].sort(key=lambda r: (vkey(r["version"]), r["build"]))
soc = {r["device"]: r["soc"] for r in rows}
names = {r["device"]: r["device_name"] for r in rows}

# --- firmware links + signing snapshot ------------------------------------------
links = {}           # device -> build -> info
signed = {}          # device -> set(builds)
OTA_TARGETS = {"6.1.3", "8.4.1", "10.3.3"}
for osdir in ("iOS", "iPadOS", "tvOS", "watchOS", "audioOS", "bridgeOS", "iPodOS"):
    for p in glob.glob(os.path.join(APPLEDB, "osFiles", osdir, "**", "*.json"), recursive=True):
        d = load(p)
        if d.get("internal"):
            continue
        b, ver = d.get("build"), d.get("version")
        if not b:
            continue
        s = d.get("signed")
        if s:
            for dev in (d.get("deviceMap", []) if s is True else s):
                signed.setdefault(dev, set()).add(b)
        for src in d.get("sources", []):
            t = src.get("type")
            if t not in ("ipsw", "ota"):
                continue
            if t == "ota" and ver not in OTA_TARGETS:
                continue  # 257k OTA entries; only keep the ones downgrade routes use
            for dev in src.get("deviceMap", []):
                if dev not in soc:
                    continue
                e = links.setdefault(dev, {}).setdefault(b, {"version": ver, "ipsw": [], "ota": []})
                for l in src.get("links", []):
                    e[t].append({"url": l["url"], "live": l.get("active", False),
                                 "sha256": (src.get("hashes") or {}).get("sha2-256"),
                                 "size": src.get("size"),
                                 **({"prerequisite_build": src.get("prerequisiteBuild")} if t == "ota" else {})})


def ipsw_url(dev, build):
    e = links.get(dev, {}).get(build)
    if not e or not e["ipsw"]:
        return None
    live = [l for l in e["ipsw"] if l["live"]] or e["ipsw"]
    return live[0]["url"]


# --- device groups --------------------------------------------------------------
def by_soc(*socs):
    return {d for d, s in soc.items() if s in socs}

A5 = by_soc("A5", "A5X")
A6 = by_soc("A6", "A6X")
A7 = by_soc("A7")
A8 = by_soc("A8", "A8X")
A9A10 = by_soc("A9", "A9X", "A10", "A10X")
A11 = by_soc("A11")
A12A13_LIK = {"iPhone11,2", "iPhone11,4", "iPhone11,6", "iPhone11,8", "iPhone12,1", "iPhone12,3",
              "iPhone12,5", "iPhone12,8", "iPad11,1", "iPad11,2", "iPad11,3", "iPad11,4"}
OLD_BLOBLESS = {"iPhone1,1", "iPhone1,2", "iPhone2,1", "iPod1,1", "iPod2,1"}
BIT32 = {d for d, s in soc.items() if s in ("A4", "A5", "A5X", "A6", "A6X") or (s or "").startswith("Samsung")}
TETHERED_32 = {"iPhone3,2", "iPhone3,3", "iPod3,1", "iPod4,1"} | A5 | A6

RULE_SOURCES = {
    "signed_restore": "AppleDB osFiles `signed` snapshot (littlebyteorg/appledb); re-check live via TSS",
    "ota_downgrade": "Legacy iOS Kit README + wiki/OTA-Downgrade (LukeZGD/Legacy-iOS-Kit)",
    "blobless_legacy": "Legacy iOS Kit README: iPhone 2G/3G/3GS, iPod touch 1/2 all versions without blobs",
    "powdersn0w": "Legacy iOS Kit wiki/powdersn0w",
    "dra_v6": "Legacy iOS Kit wiki/DRA-v6",
    "touch4_ios7": "Legacy iOS Kit wiki/touch4-ios7",
    "touch3_ipad1_ios6_7": "Legacy iOS Kit wiki/touch3-ios6 (SundanceInH2A, ipad-1-ios-7)",
    "tethered_32bit": "Legacy iOS Kit README + wiki/Restore-Downgrade 'Other (Tethered)'; wiki/checkm8-a5",
    "blobs_32bit": "Legacy iOS Kit README: restore with SHSH blobs, 3GS through iPhone 5C / iPad 1-4 / touch 2-5",
    "futurerestore": "Legacy iOS Kit wiki/futurerestore",
    "turdus_merula_tethered": "turdus merula release (r/jailbreak, sep.lol); ios.cfw.guide/turdusmerula-tethered",
    "turdus_merula_blobs": "turdus merula release (r/jailbreak, sep.lol); ios.cfw.guide/turdusmerula",
    "a12a13_tethered": "Legacy iOS Kit wiki/A12-A13-Tethered + wiki/usbliter8",
}


def opt(dev, method, target_row, boot, req, tool, caveats=None, target_ipsw_device=None,
        target_build=None, target_version=None, recipe_override=None, base_ipsw=None):
    """One restore route to one destination, with the recipe that waits there."""
    if target_row is not None:
        target_build, target_version = target_row["build"], target_row["version"]
        recipe, rtype = target_row["recipe"], target_row["recipe_type"]
    else:
        recipe, rtype = None, None
    if recipe_override:
        recipe, rtype = recipe_override
    jb_tier = TIER.get(rtype, 9) if recipe else 9
    overall = max(jb_tier, TIER[boot]) if recipe else 9
    return {
        "method": method, "tool": tool,
        "target_version": target_version, "target_build": target_build,
        "target_ipsw": ipsw_url(target_ipsw_device or dev, target_build),
        **({"base_ipsw": base_ipsw} if base_ipsw else {}),
        "boot_after_restore": boot, "requires": req,
        "recipe": recipe, "recipe_type": rtype,
        "overall": TIER_NAME.get(overall, "not jailbreakable"),
        "_overall": overall, "caveats": caveats or [], "source": RULE_SOURCES[method],
    }


def rows_between(dev, lo=None, hi=None):
    out = []
    for r in release.get(dev, []):
        if lo and vkey(r["version"]) < vkey(lo):
            continue
        if hi and vkey(r["version"]) > vkey(hi):
            continue
        out.append(r)
    return out


def paths_for(dev):
    P = []
    s = soc.get(dev)
    # 1. Apple-signed restores (includes leftover OTA-signed windows)
    for b in sorted(signed.get(dev, ())):
        r = row_by_db.get((dev, b))
        if not r or r["beta"]:
            continue
        latest = release[dev][-1]["build"] == b
        if r["version"] in OTA_TARGETS and not latest and dev not in ("iPhone5,3", "iPhone5,4"):
            P.append(opt(dev, "ota_downgrade", r, "untethered", "none", "Legacy iOS Kit",
                         ["OTA-signed: can't be done from iTunes/Finder; Legacy iOS Kit does it"]))
        else:
            P.append(opt(dev, "signed_restore", r, "untethered", "none", "Finder/iTunes/idevicerestore",
                         [] if latest else ["Signing snapshot only; confirm with TSS before restoring"]))
    # 2. Truly blobless legacy devices
    if dev in OLD_BLOBLESS:
        for r in rows_between(dev):
            P.append(opt(dev, "blobless_legacy", r, "untethered", "none", "Legacy iOS Kit",
                         ["Newer hardware revisions may reject very old versions (error: Unable to find AppleNANDFTL)"]))
    # 3. powdersn0w
    if dev in ("iPhone3,1", "iPhone3,3"):
        for r in rows_between(dev, hi="7.1.1"):
            P.append(opt(dev, "powdersn0w", r, "untethered", "none", "Legacy iOS Kit",
                         ["Uses signed iOS 7.1.2 as base; Clear NVRAM needed when going back below iOS 9"],
                         base_ipsw=ipsw_url(dev, next((x["build"] for x in release[dev] if x["version"] == "7.1.2"), None))))
    if dev in ("iPad1,1", "iPod3,1"):
        for r in rows_between(dev, hi="5.1"):
            P.append(opt(dev, "powdersn0w", r, "untethered", "none", "Legacy iOS Kit",
                         ["Uses signed iOS 5.1.1 as base"]))
    if dev in A5 | A6:  # every A5/A5X/A6/A6X device, iOS 7 blobs as base
        blob = "iOS 7.1.x SHSH blobs" if dev in ("iPad3,1", "iPad3,2", "iPad3,3", "iPhone4,1") else "iOS 7.0.x or 7.1.x SHSH blobs"
        for r in rows_between(dev, hi="9.3.5"):
            P.append(opt(dev, "powdersn0w", r, "untethered", "blobs", "Legacy iOS Kit", [f"Needs {blob}"]))
    # 4. DRA v6 (no blobs: iOS 6 still signed for these)
    if dev in ("iPad2,1", "iPad2,2", "iPad2,3", "iPhone4,1"):
        cav = ["iPad 2 cellular (iPad2,2/2,3) is experimental with low boot success"] if dev in ("iPad2,2", "iPad2,3") else []
        if dev == "iPhone4,1":
            cav.append("Some iPhone 4S units can't run iOS 6 and get stuck in DFU; test a 6.1.3 restore first")
        for r in rows_between(dev, hi="9.3.5"):
            P.append(opt(dev, "dra_v6", r, "untethered", "none", "Legacy iOS Kit", cav))
    if dev == "iPod4,1":
        for r in rows_between(dev, hi="6.1.5"):
            P.append(opt(dev, "dra_v6", r, "untethered", "none", "Legacy iOS Kit",
                         ["Some iPod touch 4 units don't boot after restore (cause unknown)"]))
        # 5. iOS 7 on iPod touch 4 (beyond Apple's support)
        for r in rows_between("iPhone3,3", lo="7.0", hi="7.1.2"):
            P.append(opt(dev, "touch4_ios7", None, "untethered", "none", "Legacy iOS Kit",
                         ["Unofficial upgrade using iPhone 4 CDMA firmware; slow but features work",
                          "Jailbreak comes from Legacy iOS Kit's jailbreak option in the custom IPSW (Cydia + tweaks confirmed working)"],
                         target_ipsw_device="iPhone3,3", target_build=r["build"], target_version=r["version"],
                         recipe_override=("Legacy iOS Kit (custom IPSW jailbreak)", "untethered")))
    # 6. iOS 6/7 on iPod touch 3 / iPad 1 (beyond Apple's support)
    if dev in ("iPod3,1", "iPad1,1"):
        donor = "iPhone2,1" if dev == "iPod3,1" else "iPad2,1"
        hi = "6.1.6" if dev == "iPod3,1" else "7.1.2"
        for r in rows_between(donor, lo="6.0", hi=hi):
            P.append(opt(dev, "touch3_ipad1_ios6_7", None, "untethered", "none", "Legacy iOS Kit (SundanceInH2A)",
                         ["Unofficial upgrade; some devices have boot issues", "Jailbreak on this target is not documented: treat as unverified"],
                         target_ipsw_device=donor, target_build=r["build"], target_version=r["version"]))
    # 7. Tethered restore to any version (32-bit)
    if dev in TETHERED_32:
        hw = dev in A5
        for r in rows_between(dev):
            P.append(opt(dev, "tethered_32bit", r, "tethered", "hardware" if hw else "none", "Legacy iOS Kit",
                         (["A5(X): tether boot needs checkm8-a5 hardware (Raspberry Pi Pico RP2040)"] if hw else [])
                         + ["Computer needed to boot after every reboot (Just Boot)"]))
    # 8. Restore with your own SHSH blobs (32-bit)
    if dev in BIT32 and dev not in ("iPhone1,1", "iPod1,1"):
        for r in rows_between(dev):
            P.append(opt(dev, "blobs_32bit", r, "untethered", "blobs", "Legacy iOS Kit / idevicerestore",
                         ["Needs SHSH blobs saved for this exact device and version"]))
    # 9. futurerestore with blobs (A7/A8/A11; A9/A10 should use turdus merula)
    if dev in A7 | A8:
        # Target must work with the latest signed SEP. Conservative window: same major as latest signed (12.x).
        for r in rows_between(dev, lo="12.0"):
            P.append(opt(dev, "futurerestore", r, "untethered", "blobs", "futurerestore (via Legacy iOS Kit)",
                         ["Needs SHSH blobs for this version",
                          "UNVERIFIED window: assumed SEP-compatible only within iOS 12.x; confirm against a SEP/BB compatibility chart"]))
    if dev in A11:
        for r in rows_between(dev, lo="14.3", hi="15.8.8") + rows_between(dev, lo="16.6"):
            P.append(opt(dev, "futurerestore", r, "untethered", "blobs", "futurerestore (via Legacy iOS Kit)",
                         ["Needs SHSH blobs for this version (iOS 16+ also needs Cryptex data saved with the blob)",
                          "Window per Legacy iOS Kit: 14.3-15.x and 16.6+ blobs"]))
    # 10. turdus merula (A9/A10, SEP exploit)
    if dev in A9A10:
        for r in rows_between(dev, lo="9.0", hi="18.3.2"):
            P.append(opt(dev, "turdus_merula_tethered", r, "tethered", "none", "turdus merula",
                         ["Computer needed to boot after every reboot", "checkra1n/palera1n need extra steps on tethered-downgraded devices",
                          "macOS or Linux only"]))
        for r in rows_between(dev, lo="9.0", hi="18.4"):
            cav = ["Needs SHSH2 blobs for this version"]
            if vkey(r["version"]) >= vkey("16.0"):
                cav.append("iOS 16+ also needs a valid Cryptex1 ticket")
            if vkey(r["version"]) < vkey("10.0"):
                cav.append("For 9.x: tether-downgrade to 10.2.1 first")
            if s in ("A10", "A10X") and vkey(r["version"]) < vkey("11.0"):
                cav.append("Some A10(X) devices are incompatible with iOS 10 targets")
            P.append(opt(dev, "turdus_merula_blobs", r, "untethered", "blobs", "turdus merula", cav))
    # 11. A12/A13 tethered (usbliter8)
    if dev in A12A13_LIK:
        lo = "14.0" if s == "A12" else "13.4"
        for r in rows_between(dev, lo=lo, hi="16.6.1"):
            v = vkey(r["version"])
            if v >= vkey("15.0"):
                ov = ("Dopamine (pwnerblu fork)", "semi-untethered")
            elif vkey("14.0") <= v <= vkey("14.3"):
                ov = ("Taurine 1.1.3", "semi-untethered")
            elif v < vkey("14.0"):
                ov = ("Amethyst", "semi-untethered")
            else:
                ov = (None, None)
            P.append(opt(dev, "a12a13_tethered", r, "tethered", "hardware", "Legacy iOS Kit (a12a13 / usbliter8)",
                         ["Needs usbliter8 board (Waveshare RP2350 USB-A)", "Passcode and Face/Touch ID can't be set up (BPR)",
                          "Use the listed jailbreak build: regular Dopamine crashes on these restores"],
                         recipe_override=ov if ov[0] else None))
    return P


METHOD_RANK = {"signed_restore": 0, "ota_downgrade": 1, "blobless_legacy": 2, "dra_v6": 2, "powdersn0w": 2,
               "blobs_32bit": 3, "futurerestore": 3, "turdus_merula_blobs": 3,
               "touch4_ios7": 4, "touch3_ipad1_ios6_7": 4,
               "tethered_32bit": 5, "turdus_merula_tethered": 5, "a12a13_tethered": 5}

def rank(o):
    # better = lower overall tier, fewer requirements, official before unofficial, newer iOS
    return (o["_overall"], REQ_RANK[o["requires"]], METHOD_RANK[o["method"]], tuple(-x for x in vkey(o["target_version"])))


ROUTE_FAMILIES = ("iPhone", "iPad", "iPod touch")   # route rules were written for these only
fam_of = {r["device"]: r["family"] for r in rows}
paths = {}
for dev in sorted(release):
    if fam_of.get(dev) not in ROUTE_FAMILIES:
        paths[dev] = []
        continue
    ps = paths_for(dev)
    ps.sort(key=rank)
    paths[dev] = ps

# --- per-row plan: stay vs move -------------------------------------------------
def stay(r):
    t = TIER.get(r["recipe_type"], 9) if r["recipe"] else 9
    return {"action": "stay", "recipe": r["recipe"], "recipe_type": r["recipe_type"],
            "overall": TIER_NAME.get(t, "not jailbreakable"), "_overall": t, "requires": "none",
            "wipes_device": False}

def move(o):
    return {"action": o["method"], "tool": o["tool"], "target_version": o["target_version"],
            "target_build": o["target_build"], "target_ipsw": o["target_ipsw"],
            "recipe": o["recipe"], "recipe_type": o["recipe_type"], "overall": o["overall"],
            "_overall": o["_overall"], "requires": o["requires"], "wipes_device": True,
            "boot_after_restore": o["boot_after_restore"]}

for r in rows:
    st = stay(r)
    ps = paths.get(r["device"], [])
    free = next((o for o in ps if o["requires"] == "none"), None)
    anyp = ps[0] if ps else None
    best_free = st if not free or free["_overall"] >= st["_overall"] else move(free)
    best_any = best_free if not anyp or anyp["_overall"] >= best_free["_overall"] else move(anyp)
    for p in (best_free, best_any):
        p.pop("_overall", None)
    r["plan"] = {"best_no_requirements": best_free,
                 **({"best_with_blobs_or_hardware": best_any} if best_any is not best_free else {})}
    r["ipsw"] = ipsw_url(r["device"], r["build"])

for dev in paths:
    for o in paths[dev]:
        o.pop("_overall", None)

matrix["rows"] = rows
matrix["plan_rule"] = ("Compare staying on current iOS + its recipe vs every restore route. Score = worse of "
                       "(boot after restore, jailbreak type); then fewer requirements; then newer iOS. Restores wipe the device.")
matrix["signing_snapshot"] = "AppleDB `signed` fields at the commit in `source`; re-check live via TSS"
with open(os.path.join(OUT, "jailbreak_matrix.json"), "w", encoding="utf-8") as f:
    json.dump(matrix, f, ensure_ascii=False, separators=(",", ":"))
with open(os.path.join(OUT, "paths_by_device.json"), "w", encoding="utf-8") as f:
    json.dump({"source": matrix["source"], "rule_sources": RULE_SOURCES, "devices": paths}, f, ensure_ascii=False, separators=(",", ":"))
with open(os.path.join(OUT, "firmware_links.json"), "w", encoding="utf-8") as f:
    json.dump(links, f, ensure_ascii=False, separators=(",", ":"))

# readable summary: best reachable plan per device
from collections import Counter
md = ["# Best reachable jailbreak per device", "",
      "For each device: the best place to end up, comparing every restore route (downgrade, upgrade, unofficial upgrade).",
      "`no requirements` = needs nothing but a computer. `with blobs/hardware` = needs saved SHSH blobs or an exploit board.",
      "Full route list per device: `paths_by_device.json`.", ""]
fam = None
devfam = {r["device"]: r["family"] for r in rows}
cnt = Counter()
for dev in sorted(paths, key=lambda d: (devfam[d], d)):
    if devfam[dev] != fam:
        fam = devfam[dev]
        md += ["", f"## {fam}", ""]
    ps = paths[dev]
    free = next((o for o in ps if o["requires"] == "none" and o["recipe"]), None)
    anyp = next((o for o in ps if o["recipe"]), None)
    # best you can get by simply staying on some version (if the device is already there)
    stays = [r for r in release[dev] if r["recipe"]]
    best_stay = min(stays, key=lambda r: (TIER.get(r["recipe_type"], 4), tuple(-x for x in vkey(r["version"])))) if stays else None
    line = f"**{names[dev]}** ({dev}, {soc[dev]}): "
    if best_stay:
        line += f"if already on a jailbreakable version, stay (best: {best_stay['recipe']}, {best_stay['recipe_type']}). "
    if free:
        line += f"Route with no requirements → {free['method']} to {free['target_version']}, {free['recipe']} ({free['overall']})"
        cnt[free["overall"]] += 1
    else:
        line += "No requirement-free restore route" + (" to a jailbreakable version" if best_stay else "; no public jailbreak")
        cnt["none"] += 1
    if anyp and anyp is not free and (not free or TIER.get(anyp["overall"], 9) < TIER.get(free["overall"], 9)):
        line += f"; with {anyp['requires']} → {anyp['method']} to {anyp['target_version']}, {anyp['recipe']} ({anyp['overall']})"
    md.append(line)
with open(os.path.join(OUT, "BEST_REACHABLE.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")

print("devices with routes:", sum(1 for d in paths if paths[d]), "route options:", sum(len(v) for v in paths.values()))
print("firmware link entries:", sum(len(v) for v in links.values()))
print("best requirement-free outcome per device:", cnt)

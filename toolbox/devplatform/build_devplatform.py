"""Join the sourced dev-platform rules onto every iPhone/iPad/iPod touch firmware row.

Usage: python3 -I build_devplatform.py   (run from toolbox/devplatform)
Inputs : rules.json, sources/ (archive), ../matrix/jailbreak_matrix.json
Outputs: CITATIONS_VERIFIED.json, xcode_debug_floor.json, dev_profiles.json, dev_platform_by_device.json,
         DEV_PLATFORM.md (the guide every future build must follow)
Fails (exit 1) if any rule's citation no longer matches its archived source text.
"""
import json, os, re, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.join(HERE, "sources")
rules = json.load(open(os.path.join(HERE, "rules.json")))["rules"]

# ---------- 1. verify every citation against the archive ----------
verified, bad = [], []
for r in rules:
    for c in r["cite"]:
        p = os.path.join(S, c["file"])
        if not os.path.exists(p):
            bad.append((r["id"], c["file"], "FILE MISSING")); continue
        text = open(p, encoding="utf-8", errors="replace").read()
        m = re.search(c["match"], text, re.S if ".*" in c["match"] else 0)
        if not m:
            bad.append((r["id"], c["file"], "NO MATCH: " + c["match"])); continue
        line = text[:m.start()].count("\n") + 1
        full = text.split("\n")[line - 1].strip()
        origin = next((l[8:].strip() for l in text.split("\n")[:3] if l.startswith("Source: ")), None)
        verified.append({"rule": r["id"], "file": c["file"], "line": line, "quote": full[:400], "origin": origin})
if bad:
    for b in bad: print("CITATION FAILED:", *b)
    sys.exit(1)
json.dump(verified, open(os.path.join(HERE, "CITATIONS_VERIFIED.json"), "w"), indent=1)

def V(s):
    return tuple(int(p) for p in re.findall(r"\d+", str(s))[:3]) or (0,)
def ge(a, b): return V(a) >= V(b)
def le(a, b): return V(a) <= V(b)

# ---------- 2. Xcode on-device debugging floors, parsed from Apple's own notes ----------
floor = {}
for f in glob.glob(os.path.join(S, "apple/docc/xcode-release-notes/*.md")):
    t = open(f, encoding="utf-8").read()
    m = re.search(r"Xcode ([0-9.]+)[^.]*?supports on-device debugging (?:for|in) iOS ([0-9.]+)", t)
    if m: floor[m.group(1)] = {"ios_min_debug": m.group(2), "source": "sources/" + os.path.relpath(f, S)}
xr = json.load(open(os.path.join(S, "xcodereleases_xcode_releases.json")))["releases"]
def vkey(v):
    t = [int(p) for p in v.split(".")]
    while len(t) > 1 and t[-1] == 0: t.pop()
    return tuple(t)
req = {vkey(x["xcode"]): x for x in xr}
for v, d in floor.items():
    x = req.get(vkey(v)) or {}
    if V(d["ios_min_debug"]) >= (15, 4) and vkey(v)[:2] == (13, 3) or vkey(v)[:2] == (13, 4):
        d["ambiguous"] = "Apple's note gives the SDK version (15.4/15.5) as the debug floor; earlier and later Xcodes say iOS 9/11. Not used for range decisions."
    d.update({"requires_macos": x.get("requires_macos"), "ios_sdk": (x.get("ios_sdks") or [None])[0], "swift": x.get("swift")})
json.dump(dict(sorted(floor.items(), key=lambda kv: [int(p) for p in kv[0].split(".")])), open(os.path.join(HERE, "xcode_debug_floor.json"), "w"), indent=1)

# ---------- 3. per-(arch, iOS) profile ----------
avail = json.load(open(os.path.join(S, "apple/framework_availability.json")))
fw = []
for k, v in avail.items():
    ios = next((p for p in (v.get("platforms") or []) if p.get("name") == "iOS"), None)
    if ios and ios.get("introducedAt"): fw.append((v.get("title") or k, ios["introducedAt"], ios.get("deprecatedAt")))
debug_list = sorted(((v, d["ios_min_debug"]) for v, d in floor.items() if not d.get("ambiguous")), key=lambda x: V(x[0]))

SUP = json.load(open(os.path.join(S, "apple/support-xcode.json")))
def dep_range(row, os_name="iOS"):
    m = re.search(os_name + r"\s+([0-9.]+)\s*[–-]\s*([0-9.]+)", row["Deployment Targets"].replace("\xa0", " "))
    return (m.group(1), m.group(2)) if m else None
XC_DEP = [(r["Xcode Version"].replace("Xcode", "").replace("*", "").strip(), dep_range(r)) for r in SUP]

def norm_arch(a):
    a = (a or "").split(".")[0]
    return {"armv8": "arm64"}.get(a, a)

def profile(arch, ios):
    p = {"arch": arch, "ios": ios, "rules": [], "build": {}, "language": {}, "frameworks": {}, "tweak": {}, "theming": {}, "network": {}, "debug": {}, "porting_guide": None}
    R = lambda rid: p["rules"].append(rid)
    b = p["build"]
    # architecture + toolchain
    if arch == "armv6":
        b.update(ARCHS="armv6", xcode="<= 4.4.1 (Xcode 4.5+ cannot emit armv6)", theos_TARGET="iphone:clang:<old sdk>:%s" % ios); R("ARCH-ARMV6")
    elif arch in ("armv7", "armv7s"):
        b.update(ARCHS="armv7 armv7s" if arch == "armv7s" else "armv7",
                 xcode="<= 13.4.1 official (Xcode 14 dropped armv7); <= 26.6 via Theos ld-classic; never Xcode 27+",
                 theos_TARGET="iphone:clang:latest:%s" % ios); R("ARCH-32BIT-END")
        if arch == "armv7s": R("ARCH-ARMV7S")
    elif arch == "arm64":
        b.update(ARCHS="arm64", xcode=">= 5.0.1", theos_TARGET="iphone:clang:latest:%s" % ios); R("ARCH-ARM64-MIN")
    elif arch == "arm64e":
        R("ARCH-ARM64-MIN"); R("ARCH-ARM64E")
        if le(ios, "13.7"):
            b.update(ARCHS="apps/CLI: arm64; tweaks in system processes: arm64 arm64e", xcode="arm64e: Xcode 11.7 (old ABI) — Xcode 12+ arm64e will NOT load on iOS 12–13", theos_TARGET="iphone:clang:<sdk>:%s with DEVELOPER_DIR=Xcode-11.7" % ios); R("ARCH-ARM64E-ABI-SPLIT")
        else:
            b.update(ARCHS="apps/CLI: arm64; tweaks in system processes: arm64 arm64e", xcode=">= 12 (new arm64e ABI); link on macOS only", theos_TARGET="iphone:clang:latest:%s" % ios); R("TOOL-NO-WINDOWS-NEW-ABI")
    if le(ios, "4.1"): b["ARCHS_must_include"] = "armv6"; R("ARCH-ARMV6-SLICE-IOS41")
    if V(ios) < (4, 3): b["xcode"] = "<= 4.4.1 (Xcode 4.5+ cannot target below iOS 4.3)"; R("DEPLOY-MIN-XCODE45")
    b["IPHONEOS_DEPLOYMENT_TARGET"] = ios
    ok = [x for x, rg in XC_DEP if rg and ge(ios, rg[0])]
    b["xcode_deployment_ok_14plus"] = ok or "none of Xcode 14+ (their iOS floors are 11/12/15): use Xcode <= 13.4.1"
    R("DEPLOY-RANGE-XCODE14PLUS")
    if ge(ios, "15.0"): b["note"] = "deployment target >= 15 emits chained fixups — only valid because this device is on iOS >= 15"
    R("LINK-CHAINED-FIXUPS")
    # language
    L = p["language"]
    L["objective_c"] = "yes"
    L["cxx_stdlib"] = "libc++" if ge(ios, "5.0") else "libstdc++ (needs Xcode <= 9)"; R("LANG-OBJC-CXX")
    if V(ios) < (7,):
        L["swift"] = "NO — Swift needs iOS 7+; use Objective-C"
    elif V(ios) < (12, 2):
        L["swift"] = "yes, with runtime embedded (apps) or Depends: firmware (>= 12.2) | ${LIBSWIFT} (tweaks)"
    else:
        L["swift"] = "yes, runtime ships with iOS"
    R("LANG-SWIFT-FLOOR")
    if arch in ("armv7", "armv7s"): R("LANG-SWIFT-ARMV7-XCODE13"); L["swift_xcode_note"] = "avoid Xcode 13.0/13.1 for 32-bit Swift"
    L["swift_concurrency"] = ("yes (Xcode 13.2+ back-deploys to iOS 13)" if ge(ios, "13.0") else "no — use GCD/callbacks"); R("LANG-SWIFT-CONCURRENCY")
    # frameworks
    F = p["frameworks"]
    F["available"] = sorted(t for t, i, d in fw if ge(ios, i))
    F["not_available"] = sorted("%s (iOS %s+)" % (t, i) for t, i, d in fw if not ge(ios, i))
    F["ui"] = "UIKit" + (" or SwiftUI" if ge(ios, "13.0") else " only (SwiftUI needs iOS 13)")
    R("UI-FRAMEWORK-AVAILABILITY")
    if le(ios, "6.1.6"): F["interface_builder"] = "Xcode 9+ won't compile IB for iOS <= 6: build UI in code or use Xcode <= 8"; R("UI-IB-IOS6")
    if V(ios) < (8,): F["embedded_frameworks"] = "not supported (< iOS 8): link statically"; R("UI-EMBEDDED-FRAMEWORKS")
    # tweak / packaging
    T = p["tweak"]
    T["hook_api"] = "Cydia Substrate API (substrate.h / Logos) — implemented by Substrate, Substitute, libhooker, ElleKit"; R("TWEAK-HOOK-API")
    if ge(ios, "15.0"):
        T["schemes"] = {
            ("rootless (Dopamine, palera1n default)" if arch == "arm64" else "rootless (Dopamine)"): {"THEOS_PACKAGE_SCHEME": "rootless", "deb_Architecture": "iphoneos-arm64", "prefix": "/var/jb", "paths": "rootless.h ROOT_PATH()/ROOT_PATH_NS()"},
            "roothide (Dopamine-roothide)": {"THEOS_PACKAGE_SCHEME": "roothide", "deb_Architecture": "iphoneos-arm64e", "prefix": "randomized", "paths": "jbroot()"}}
        R("TWEAK-ROOTLESS"); R("TWEAK-ROOTHIDE"); R("TWEAK-SCHEMES-IOS15")
        if arch == "arm64":
            T["schemes"]["rootful (palera1n fakefs, checkm8 A8-A11 only)"] = {"THEOS_PACKAGE_SCHEME": "(unset)", "deb_Architecture": "iphoneos-arm", "prefix": "/"}; R("TWEAK-ROOTFUL")
        T["which_one"] = "read it from the device (Hub device-read): /var/jb present = rootless; randomized jbroot = roothide; writable / = rootful"
    else:
        T["schemes"] = {"rootful": {"THEOS_PACKAGE_SCHEME": "(unset)", "deb_Architecture": "iphoneos-arm", "prefix": "/"}}; R("TWEAK-ROOTFUL")
    pm = ["Cydia"] if V(ios) < (15,) else []
    if ge(ios, "9.0"): pm.append("Zebra")
    if ge(ios, "12.0"): pm.append("Sileo")
    T["package_managers"] = pm; R("PKG-MANAGERS")
    # theming
    eng = []
    if le(ios, "9.3.6"): eng.append("WinterBoard")
    if ge(ios, "6.0") and V(ios) < (11,): eng.append("Anemone 2" + (" (installable per Depends; developer targets iOS 7-10)" if V(ios) < (7,) else ""))
    if ge(ios, "11.0") and V(ios) < (15,): eng.append("Anemone 3 (libhooker jailbreaks only, rootful)")
    if ge(ios, "13.0") and le(ios, "26.0"): eng.append("SnowBoard 2.x")
    p["theming"] = {"engines": eng}; R("THEME-ENGINES")
    # network
    N = p["network"]
    N["lets_encrypt_X1_trusted"] = ge(ios, "10.0"); N["lets_encrypt_X2_trusted"] = ge(ios, "16.0")
    if V(ios) < (10,): N["checkin_transport"] = "HTTP on LAN or a legacy-trusted chain — Let's Encrypt HTTPS will fail"; R("NET-TLS-ROOTS")
    N["ATS"] = "applies when built with iOS 9+ SDK: add NSAppTransportSecurity exception for HTTP backend"; R("NET-ATS")
    # debug
    xs = [v for v, m in debug_list if ge(ios, m)]
    p["debug"] = {"newest_xcode_documented_to_debug_this_ios": xs[-1] if xs else None,
                  "xcode_versions_documented": xs,
                  "note": ("Apple notes only state floors from Xcode 10 on" + ("" if xs else "; no Xcode 10+ debugs this iOS — use on-device debugserver/lldb or Xcode <= 9"))}
    R("TOOL-ONDEVICE-DEBUG"); R("TOOL-HOST-MACOS")
    # porting guide
    major = V(ios)[0]
    g = {15: "15_16", 16: "15_16"}.get(major, str(major))
    gp = "sources/theapplewiki/dev/Updating_extensions_for_iOS_%s.wiki" % g
    p["porting_guide"] = gp if os.path.exists(os.path.join(HERE, gp)) else None
    if p["porting_guide"]: R("PORT-PER-ERA")
    p["rules"] = sorted(set(p["rules"]))
    return p

M = json.load(open(os.path.join(HERE, "../matrix/jailbreak_matrix.json")))["rows"]

# ---------- other Apple platforms ----------
OSFLOOR = {}
for f in glob.glob(os.path.join(S, "apple/docc/xcode-release-notes/*.md")):
    t = open(f, encoding="utf-8").read()
    m = re.search(r"Xcode ([0-9.]+)[^.]*?on-device debugging (?:for|in) iOS [0-9.]+ and later, tvOS ([0-9.]+) and later,? (?:and )?watchOS ([0-9.]+) and later", t)
    if m: OSFLOOR[m.group(1)] = {"tvOS": m.group(2), "watchOS": m.group(3)}

def other_profile(fam, dev, arch, osname, ver):
    p = {"family": fam, "os": osname, "arch": arch, "version": ver, "rules": [], "build": {}, "network": {}, "notes": []}
    R = lambda rid: p["rules"].append(rid)
    if dev == "AppleTV1,1":
        p["build"] = {"arch": "i386", "sdk": "Mac OS X 10.4-era (Tiger) toolchain", "ios_rules": "do not apply"}; R("PLAT-ATV1")
    elif dev in ("AppleTV2,1", "AppleTV3,1", "AppleTV3,2"):
        ios_like = profile("armv7", "4.3" if V(ver) < (4, 3) else ver) if False else None
        p["build"] = {"ARCHS": "armv7", "sdk": "iPhoneOS (the device runs a packaged iOS)", "deb_Architecture": "iphoneos-arm (inferred, unsourced)",
                      "note": "apply the iOS armv7 rules for the iOS version this Apple TV Software build is based on"}
        R("PLAT-ATV-IOS"); R("ARCH-32BIT-END")
    elif osname == "tvOS":
        ok = [x for x, rg in XC_DEP_OS("tvOS") if rg and ge(ver, rg[0])]
        dbg = [x for x, f in sorted(OSFLOOR.items(), key=lambda kv: V(kv[0])) if ge(ver, f["tvOS"])]
        p["build"] = {"ARCHS": "arm64e" if arch == "arm64e" else "arm64", "theos_TARGET": "appletv:clang:latest:%s" % ver,
                      "deb_Architecture": "appletvos-arm64e" if arch == "arm64e" else "appletvos-arm64", "scheme": "rootful (palera1n)",
                      "xcode_deployment_ok_14plus": ok or "none of Xcode 14+ — use Xcode <= 13.4.1", "xcode_debug_documented": dbg[-1] if dbg else None}
        R("PLAT-TVOS"); R("DEPLOY-RANGE-XCODE14PLUS"); R("TOOL-ONDEVICE-DEBUG")
        if arch == "arm64e": R("ARCH-ARM64E")
    elif fam == "Apple Watch":
        target = {"armv7k": "watchos-armv7k", "arm64_32": "watchos-arm64-32"}.get(arch)
        ok = [x for x, rg in XC_DEP_OS("watchOS") if rg and ge(ver, rg[0])]
        p["build"] = {"ARCHS": arch, "theos_TARGET": "watchos:clang:latest:%s" % ver,
                      "deb_Architecture": target or "none defined (no Procursus/Theos watchOS target for %s)" % arch,
                      "xcode_deployment_ok_14plus": ok or "none of Xcode 14+ — use Xcode <= 13.4.1", "status": "research-only: no mainstream public watchOS jailbreak in the matrix"}
        R("PLAT-WATCHOS"); R("DEPLOY-RANGE-XCODE14PLUS")
    elif fam == "HomePod":
        p["build"] = {"ARCHS": arch, "sdk": "none public; CLI binaries against iPhoneOS/AppleTVOS SDK ABI", "deb_Architecture": "none defined"}; R("PLAT-AUDIOOS")
    elif fam == "iBridge":
        p["build"] = {"ARCHS": "arm64", "sdk": "iPhoneOS SDK with --target=arm64-apple-bridgeos%s" % V(ver)[0], "deb_Architecture": "bridgeos-arm64", "scheme": "rootful (palera1n)"}; R("PLAT-BRIDGEOS")
    p["rules"] = sorted(set(p["rules"]))
    return p

def XC_DEP_OS(osn):
    return [(r["Xcode Version"].replace("Xcode", "").replace("*", "").strip(), dep_range(r, osn)) for r in SUP]

other_profiles, other_by_device = {}, {}
for r in M:
    fam = r["family"]
    if fam not in ("Apple TV", "Apple Watch", "HomePod", "iBridge") or not r.get("version"): continue
    arch = (r.get("arch") or "").split(".")[0].replace("armv8", "arm64")
    m = re.match(r"[0-9.]+", r["version"])
    if not m: continue
    dev = r["device"]
    key = "%s|%s|%s|%s" % (fam, dev if fam == "Apple TV" and r["os"] == "Apple TV Software" else r["os"], arch, m.group(0))
    if key not in other_profiles: other_profiles[key] = other_profile(fam, dev, arch, r["os"], m.group(0))
    other_by_device.setdefault(dev, {"name": r["device_name"], "family": fam, "soc": r.get("soc"), "arch": arch, "os": r["os"], "versions": {}})["versions"][r["version"] + (" (" + r["build"] + ")" if r.get("build") else "")] = key
json.dump(other_profiles, open(os.path.join(HERE, "dev_profiles_other_platforms.json"), "w"), indent=1)
json.dump(other_by_device, open(os.path.join(HERE, "dev_platform_by_device_other.json"), "w"), indent=1)
print("other platforms: profiles", len(other_profiles), "devices", len(other_by_device))
FAM = {"iPhone", "iPad", "iPod touch"}
profiles, by_device = {}, {}
for r in M:
    if r["family"] not in FAM or not r.get("version"): continue
    arch = norm_arch(r.get("arch"))
    ver = re.match(r"[0-9.]+", r["version"])
    if not ver: continue
    key = "%s|%s" % (arch, ver.group(0))
    if key not in profiles: profiles[key] = profile(arch, ver.group(0))
    by_device.setdefault(r["device"], {"name": r["device_name"], "family": r["family"], "soc": r.get("soc"), "arch": arch, "versions": {}})["versions"][r["version"] + (" (" + r["build"] + ")" if r.get("build") else "")] = key
json.dump(profiles, open(os.path.join(HERE, "dev_profiles.json"), "w"), indent=1)
json.dump(by_device, open(os.path.join(HERE, "dev_platform_by_device.json"), "w"), indent=1)
print("citations verified:", len(verified), "| debug floors:", len(floor), "| profiles:", len(profiles), "| devices:", len(by_device), "| rows:", sum(len(d["versions"]) for d in by_device.values()))

# ---------- 4. DEV_PLATFORM.md ----------
FORUMS = {}
fa = os.path.join(S, "forums/apple/INDEX.json")
if os.path.exists(fa):
    def relevant(t):
        body = open(os.path.join(S, t["file"]), encoding="utf-8").read().lower()
        qs = [l for l in body.split("\n") if l.startswith("found by searches:")]
        qs = qs[0][len("found by searches:"):].split(";") if qs else []
        for q in qs:
            words = [w for w in re.findall(r"[a-z0-9+_.']+", q.lower()) if len(w) > 3 and w not in ("older", "newer", "build", "device", "target")]
            if not words or "(named" in q: return True
            if sum(w in body for w in words) / len(words) >= 0.75: return True
        return False
    for t in sorted(json.load(open(fa)), key=lambda t: (not t["accepted_by_apple"], -t["apple_posts"])):
        if not relevant(t): continue
        for rid in t["rules"]:
            FORUMS.setdefault(rid if rid in {x["id"] for x in rules} else {"DEPLOY-MIN": "DEPLOY-RANGE-XCODE14PLUS"}.get(rid, rid), []).append(
                "Apple Forums %s: %s — `sources/%s`%s" % (t["thread"], t["title"][:90], t["file"], (" · Apple answer accepted" if t["accepted_by_apple"] else (" · %d Apple post(s)" % t["apple_posts"] if t["apple_posts"] else ""))))
fg = os.path.join(S, "forums/github/INDEX.json")
if os.path.exists(fg):
    for t in sorted(json.load(open(fg)), key=lambda t: -t["comments"]):
        for rid in t["rules"]:
            FORUMS.setdefault(rid, []).append("GitHub %s: %s — `sources/%s` (%d comments)" % (t["issue"].split("github.com/")[1], t["title"][:90], t["file"], t["comments"]))
cites = {}
for c in verified: cites.setdefault(c["rule"], []).append(c)
out = ["# Dev platform: how to build for any device in the fleet", "",
       "Generated by `build_devplatform.py`. Do not edit by hand. Every rule below quotes the archived document it rests on (`sources/`); the build fails if a quote stops matching.", "",
       "## The checklist (every build, every device)", "",
       "1. Look the device + iOS up in `dev_platform_by_device.json` and open its profile in `dev_profiles.json` (or call `plan_for_device.py`, which includes it).",
       "2. Set `ARCHS` and `IPHONEOS_DEPLOYMENT_TARGET` / Theos `TARGET` exactly as the profile's `build` says. The deployment target is the **oldest** iOS the binary must run on, never newer.",
       "3. Use an Xcode inside the profile's `build.xcode` window. Old windows need an old Mac or the old toolchain via `DEVELOPER_DIR` (see `xcode_debug_floor.json` for each Xcode's required macOS).",
       "4. Language: Objective-C always works. Swift only where `language.swift` allows it, with the runtime handled as stated. No Swift Concurrency below iOS 13.",
       "5. Frameworks: only what is in `frameworks.available`. Below iOS 13 the UI is UIKit, nothing else.",
       "6. Tweaks: hook through the Substrate API (`substrate.h` / Logos). Package for the scheme the device's jailbreak uses (`tweak.schemes`): rootful `iphoneos-arm`, rootless `iphoneos-arm64` + `/var/jb`, roothide `iphoneos-arm64e` + `jbroot()`. `make clean` between schemes.",
       "7. Themes: build once from the shared asset set, package per engine in `theming.engines`.",
       "8. Networking: devices below iOS 10 cannot validate Let's Encrypt. The Hub client talks to the backend over a transport the profile allows; HTTP needs an ATS exception when built with the iOS 9+ SDK.",
       "9. Read the era's porting guide (`porting_guide`) before touching SpringBoard/system code.",
       "10. Debug with an Xcode the profile lists, or on-device (debugserver/lldb) when none does.", "",
       "## Rules and their sources", ""]
for r in rules:
    out.append("### %s — %s" % (r["id"], r["category"]))
    out.append("")
    out.append(r["statement"])
    out.append("")
    if r.get("applies"): out.append("Applies when: `%s`" % json.dumps(r["applies"]))
    out.append("Require: `%s`" % json.dumps(r["require"]))
    out.append("")
    disc = FORUMS.get(r["id"], [])
    for c in cites.get(r["id"], []):
        q = c["quote"].replace("|", "/")
        out.append("- `sources/%s:%d`%s — %s" % (c["file"], c["line"], (" (" + c["origin"] + ")") if c.get("origin") else "", q[:300] + ("…" if len(q) > 300 else "")))
    if disc:
        out.append("")
        out.append("Developer discussion (archived; context, not authority):")
        for d in disc[:8]:
            out.append("- " + d)
    out.append("")
# era table
out += ["## Cheat sheet by CPU and iOS major", "", "| CPU | iOS | ARCHS | Xcode window | Swift | UI | Package scheme(s) | Let's Encrypt OK |", "|---|---|---|---|---|---|---|---|"]
seen = set()
for key, p in sorted(profiles.items(), key=lambda kv: (["armv6", "armv7", "armv7s", "arm64", "arm64e"].index(kv[1]["arch"]) if kv[1]["arch"] in ["armv6", "armv7", "armv7s", "arm64", "arm64e"] else 9, V(kv[1]["ios"]))):
    k2 = (p["arch"], V(p["ios"])[0], p["arch"] == "arm64e" and le(p["ios"], "13.7"))
    if k2 in seen: continue
    seen.add(k2)
    out.append("| %s | %s.x | %s | %s | %s | %s | %s | %s |" % (p["arch"], V(p["ios"])[0], p["build"]["ARCHS"], p["build"]["xcode"], p["language"]["swift"].split(",")[0].split(" —")[0], p["frameworks"]["ui"].split(" (")[0], ", ".join(s.split(" (")[0] for s in p["tweak"]["schemes"]), "yes" if p["network"]["lets_encrypt_X1_trusted"] else "**no**"))
out += ["", "## Known gaps (not yet sourced)", "",
        "- SnowBoard releases before the current 2.x (for iOS below 13) are not archived; the current package supports iOS 13.0–26.0.",
        "- Apple's support table starts at Xcode 14; deployment floors for Xcode 4.5–13 come from their release notes where stated (4.5: iOS 4.3; 5.0.1 arm64: 5.1.1; 9: no 32-bit slice at iOS 11).",
        "- Dopamine's README (current main) lists arm64 support for iOS 15–18.7.1; older Dopamine releases were A12+ only. Check the release you install.",
        "- Apple TV 2/3 package architecture `iphoneos-arm` is inferred from their iOS userland; no captured source states it.",
        "- Apple Watch models that AppleDB lists as arm64e have no Procursus/Theos watchOS package target for that architecture.",
        "- HomePod (audioOS) has no public SDK or package architecture; only CLI binaries built against the iOS/tvOS ABI.", ""]
open(os.path.join(HERE, "DEV_PLATFORM.md"), "w").write("\n".join(out))
print("DEV_PLATFORM.md written")

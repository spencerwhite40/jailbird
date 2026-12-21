#!/usr/bin/env python3
"""Environment resolver: host computer + recipe + target device -> exact setup and fallback ladder.

    python3 resolve_env.py <host_profile.json> <recipe_id> [device_identifier] [--md]

host_profile.json comes from host_probe.ps1 (Windows) or host_probe.sh (macOS/Linux), or from
profiles/*.json (Spencer's machines; values marked "assumed" until the probe is run on each).

Output: blockers (this host can't run this recipe as-is), setup actions in order, and a fallback
ladder: what to try next when an attempt fails, best-odds first. Every item carries its source and
a confidence:
    observed    happened in Spencer's own runs
    documented  stated by the tool's guide (ios.cfw.guide / Legacy iOS Kit wiki)
    community   widely reported, not in the official guide; verify
    unverified  our inference; the test plan should confirm or kill it
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
RECIPES = os.path.join(HERE, "..", "recipes", "recipes.json")
MATRIX_ROWS = os.path.join(HERE, "..", "matrix", "jailbreak_matrix.json")

SRC_CFW_CHECKM8 = "ios.cfw.guide palera1n/checkra1n/palen1x guides"
SRC_LIK_TS = "Legacy iOS Kit wiki/Troubleshooting"
SRC_LIK_PWN = "Legacy iOS Kit wiki/Pwning-Using-Another-iOS-Device"
SRC_LIK_A5 = "Legacy iOS Kit wiki/checkm8-a5"
SRC_LIK_A12 = "Legacy iOS Kit wiki/usbliter8"
OBS = "Spencer's runs, Dec 2026"

# --- device hardware traits ------------------------------------------------------------------------
def device_traits(ident, soc):
    s = soc or ""
    fam = re.match(r"[A-Za-z]+", ident or "").group(0) if ident else ""
    num = tuple(int(x) for x in re.findall(r"\d+", ident or "0,0")[:2]) if ident else (0, 0)
    t = {"identifier": ident, "soc": soc}
    # bootrom exploit available to the host
    if s.startswith("Samsung") or s in ("A4",):
        t["bootrom"] = "limera1n-era (pwnDFU from any host, no extra hardware)"
        t["bootrom_class"] = "limera1n"
    elif s in ("A5", "A5X"):
        t["bootrom"] = "checkm8 needs external hardware (Pi Pico RP2040 / Arduino) to pwn; or kDFU from a jailbroken state"
        t["bootrom_class"] = "checkm8_a5_hw"
    elif s in ("A6", "A6X", "A7", "A8", "A8X", "A9", "A9X", "A10", "A10X", "A11"):
        t["bootrom"] = "checkm8 from the host"
        t["bootrom_class"] = "checkm8"
    elif s in ("A12", "A12X", "A12Z", "A13"):
        t["bootrom"] = "usbliter8 (needs RP2350 board); tethered only"
        t["bootrom_class"] = "usbliter8"
    else:
        t["bootrom"] = "none public"
        t["bootrom_class"] = "none"
    # connector
    thirty = (fam == "iPhone" and num <= (4, 1)) or (fam == "iPod" and num[0] <= 4) or (fam == "iPad" and num <= (3, 3))
    usbc = fam == "iPad" and num[0] >= 8 and ident not in ("iPad11,1", "iPad11,2", "iPad11,3", "iPad11,4", "iPad11,6", "iPad11,7", "iPad12,1", "iPad12,2")
    t["connector"] = "30-pin" if thirty else ("USB-C" if usbc else "Lightning")
    # DFU button procedure (person at the device)
    if fam == "iPhone" and num >= (10, 1) or (fam == "iPhone" and num[0] >= 11) or (fam == "iPad" and usbc):
        t["dfu_buttons"] = "Tap Volume Up, tap Volume Down, hold Side ~10s until black, then keep Side + hold Volume Down 5s, release Side, keep Volume Down ~10s"
    elif fam == "iPhone" and num[0] == 9 or ident == "iPod9,1":
        t["dfu_buttons"] = "Hold Side + Volume Down 8-10s, release Side, keep Volume Down ~5-10s"
    else:
        t["dfu_buttons"] = "Hold Power + Home ~10s, release Power, keep Home ~10s (screen stays black)"
    t["bit"] = 32 if (s.startswith("Samsung") or s in ("A4", "A5", "A5X", "A6", "A6X")) else 64
    return t

# --- recipe traits -----------------------------------------------------------------------------------
CHECKM8_TOOLS = {"checkra1n", "palera1n", "odysseyra1n", "palen1x", "odysseyn1x", "gaster"}
LIMERA1N_TOOLS = {"redsn0w", "greenpois0n", "limera1n", "sn0wbreeze", "PwnageTool", "blackra1n"}
PWNDFU_ROUTES = {"powdersn0w", "dra_v6", "touch4_ios7", "touch3_ipad1_ios6_7", "tethered_32bit", "blobs_32bit",
                 "futurerestore", "turdus_merula_tethered", "turdus_merula_blobs", "a12a13_tethered", "blobless_legacy",
                 "ota_downgrade"}
MAC_LINUX_ONLY = {"palera1n", "checkra1n"}
MAC_LINUX_ROUTES = {"powdersn0w", "dra_v6", "touch4_ios7", "touch3_ipad1_ios6_7", "tethered_32bit", "blobs_32bit",
                    "blobless_legacy", "ota_downgrade", "futurerestore", "turdus_merula_tethered", "turdus_merula_blobs",
                    "a12a13_tethered"}


VER = r"\d+\.\d+(?:\.\d+)?"


def _vk(v):
    return tuple(int(x) for x in v.split("."))[:3] + (0,) * (3 - len(v.split(".")))


def variant_applies(name, version, soc, host_os):
    """Does a guide tab apply to this iOS version, chip and host? Tab names look like
    'TrollRestore (15.8.7 to 15.8.8 / 16.7 RC (20H18) / 17.0 / A8(X) 15.7.2 to 15.8.6, macOS/Windows)'."""
    n = name or ""
    hosts_named = [h for h, rx in (("macos", r"\bmac(OS)?\b|OS X"), ("windows", r"\bWindows\b"), ("linux", r"\bLinux\b")) if re.search(rx, n, re.I)]
    if host_os and hosts_named and host_os not in hosts_named:
        return False
    if not version:
        return True
    segs = re.split(r"\s*/\s*|,\s*", re.sub(r"^[^(]*\(|\)\s*$", "", n)) if "(" in n else re.split(r"\s*/\s*", n)
    found_any = False
    for seg in segs:
        chip = re.findall(r"\bA\d+X?\b|\bM\d\b", seg)
        rng = re.search(rf"({VER})\s*(?:to|-|–)\s*({VER})", seg)
        single = re.findall(rf"(?<![\d.])({VER})(?![\d.])", seg)
        if not rng and not single:
            continue
        found_any = True
        if chip and soc:
            dn = re.match(r"A(\d+)", soc or "")
            nums = [int(re.match(r"A(\d+)", c).group(1)) for c in chip if re.match(r"A(\d+)", c)]
            if dn and nums:
                d = int(dn.group(1))
                if re.search(r"and later|\+", seg):
                    chip_ok = d >= min(nums)
                elif re.search(r"A\d+X?(?:\(X\))?\s*to\s*A\d+", seg):
                    chip_ok = min(nums) <= d <= max(nums)
                else:
                    chip_ok = d in nums
                if not chip_ok:
                    continue
        if rng and _vk(rng.group(1)) <= _vk(version) <= _vk(rng.group(2)):
            return True
        if not rng and version in single:
            return True
    return not found_any


def pick_variants(r, version=None, soc=None, host_os=None):
    vs = r.get("variants", [])
    ok = [v for v in vs if variant_applies(v["name"], version, soc, host_os)]
    return (ok, True) if ok else (vs, False)


def recipe_traits(r, variants=None):
    variants = r.get("variants", []) if variants is None else variants
    text = " ".join(s["text"] + " " + " ".join(s.get("details", [])) for v in variants for s in v["steps"])
    tool, route = r.get("tool"), r.get("route")
    itunes = sorted({x for v in variants for x in v["host_env"].get("itunes_versions", [])})
    flags = sorted({x for v in variants for x in v["host_env"].get("flags", [])})
    hosts = sorted({h for v in r.get("variants", []) for h in v.get("host_os", [])})
    return {
        "tool": tool, "route": route,
        "needs_checkm8_from_host": tool in CHECKM8_TOOLS or route in {"futurerestore", "turdus_merula_tethered", "turdus_merula_blobs"},
        "needs_pwndfu": tool in CHECKM8_TOOLS | LIMERA1N_TOOLS or route in PWNDFU_ROUTES,
        "needs_dfu": bool(re.search(r"\bDFU\b", text)) or tool in CHECKM8_TOOLS | LIMERA1N_TOOLS or route in PWNDFU_ROUTES,
        "mac_linux_only": tool in MAC_LINUX_ONLY or route in MAC_LINUX_ROUTES or (hosts and "windows" not in hosts and "device_only" not in hosts),
        "itunes_versions": itunes,
        "flags": flags,
        "host_variants": [v["name"] for v in variants],
        "sideload": "sideloader" in flags or bool(re.search(r"\.ipa\b|Sideloadly|AltStore", text)),
        "trollstore": "trollstore" in flags,
        "safari": r.get("via_safari") or "safari_on_device" in flags and not re.search(r"Sideloadly", text),
        "i386_mac": tool in {"p0sixspwn", "redsn0w"},  # p0sixspwn: binary inspected; redsn0w: The Apple Wiki
        "status": r.get("status"),
    }

# --- the resolver -------------------------------------------------------------------------------------
def item(text, source, confidence, **kw):
    return {"text": text, "source": source, "confidence": confidence, **kw}


def resolve(host, recipe, device):
    D = device or {}
    chosen, matched = pick_variants(recipe, D.get("ios_version"), D.get("soc"), host.get("host_os"))
    T = recipe_traits(recipe, chosen)
    hos = host.get("host_os")
    amd = host.get("cpu_vendor") == "amd" or "amd" in (host.get("usb_controller_vendors") or [])
    apple_si = hos == "macos" and host.get("arch") == "arm64"
    blockers, setup, ladder, device_steps = [], [], [], []

    if T["status"] in ("needs_authoring", "guide_has_no_numbered_steps"):
        blockers.append(item("No machine-readable steps for this recipe yet (no guide). Author it before the hub can run it.",
                             "recipes.json status", "documented"))

    # 1. host OS support
    if T["mac_linux_only"] and hos == "windows":
        blockers.append(item("This tool/route has no Windows version.", SRC_LIK_TS if T["route"] else SRC_CFW_CHECKM8, "documented"))
        ladder.append(item("Boot a Linux live USB on this PC (Rufus, persistent storage on). For palera1n use palen1x; for checkra1n use odysseyn1x.",
                           SRC_LIK_TS + "; " + SRC_CFW_CHECKM8, "documented", rung="host_switch"))
        ladder.append(item("Do NOT use a VM, WSL, VirtualBox or VMware for this: DFU/pwnDFU over USB passthrough fails.",
                           SRC_CFW_CHECKM8, "documented", rung="warning"))
        ladder.append(item("Or move to the Mac.", SRC_LIK_TS, "documented", rung="host_switch"))

    # 2. 32-bit macOS binaries
    if T["i386_mac"] and hos == "macos" and not host.get("can_run_i386_mac_apps"):
        blockers.append(item("The macOS build is 32-bit Intel only; this Mac can't run it (needs Intel Mac on macOS 10.14 or older; guide says 10.12 or older).",
                             "binary inspection + ios.cfw.guide", "documented"))
        ladder.append(item("Use the guide's 'macOS High Sierra and newer' variant (patched build) if the recipe has one.",
                           "ios.cfw.guide", "documented", rung="variant_switch"))
        ladder.append(item("Or run the Windows variant on a Windows PC.", "ios.cfw.guide", "documented", rung="host_switch"))
    if T["i386_mac"] and hos == "macos" and host.get("can_run_i386_mac_apps"):
        setup.append(item("This Mac can run the 32-bit build (Intel, macOS 10.14 or older). Use the guide's older-macOS variant.", OBS + " (MacBook Air 10.12.6)", "observed"))

    # 3. old iTunes on Windows
    if hos == "windows" and T["itunes_versions"]:
        need = T["itunes_versions"]
        have = host.get("itunes_exe_version")
        setup.append(item(f"Guide calls for iTunes {', '.join(need)}. Installed: {have or 'none'}"
                          + (" (Microsoft Store iTunes present: remove it, tools need the desktop installer's drivers)" if host.get("itunes_store_app") else ""),
                          "ios.cfw.guide", "documented"))
        setup.append(item("Remove every Apple Inc. component (iTunes, Apple Mobile Device Support, Apple Application Support 32/64, Bonjour, Apple Software Update), reboot, install the required iTunes from Apple's CDN link in the recipe, reboot, block iTunes updates.",
                          "ios.cfw.guide", "documented"))
        ladder.append(item("If the tool doesn't see the device after the iTunes swap: install the 32-bit iTunes build of the same version (older 32-bit tools load the 32-bit Apple Application Support DLLs). CONFIRM against the tower run.",
                           OBS + " (p0sixspwn on the tower; exact details pending)", "unverified", rung="env_fix"))
    if hos == "windows" and "compat_mode" in T["flags"]:
        setup.append(item("Run the tool's .exe in Windows XP SP3 compatibility mode + as administrator (registry: HKCU\\...\\AppCompatFlags\\Layers = '~ WINXPSP3 RUNASADMIN').",
                          "ios.cfw.guide", "documented"))
    win_ok = not (T["mac_linux_only"] and hos == "windows")
    if hos == "windows" and win_ok and T["tool"] and T["status"] != "needs_authoring" and T["tool"] not in ("Dopamine",):
        ladder.append(item("If Defender blocks the tool (file present but unreadable, or quarantined): the owner adds a Defender exclusion for the toolbox folder and restores the file from Protection history, then re-verify the SHA-256 against manifest.json.",
                           "observed on Spencer's PC 2026-12-20: Defender blocked Dopamine 3.0.13 (.ipa/.tipa), palera1n macOS, TrollInstallerX right after download", "observed", rung="env_fix"))
    if hos == "windows" and win_ok and T["needs_dfu"]:
        ladder.append(item("If the tool can't see the device in DFU/Recovery: check Device Manager. Normal/Recovery need Apple's driver (from desktop iTunes). Zadig-based tools need libusbK on the DFU/Recovery device.",
                           "ios.cfw.guide Antares/PXLInstaller guides", "documented", rung="env_fix"))

    # 3b. modern tools on old macOS: read the binary's minimum macOS instead of guessing
    if hos == "macos" and not T["i386_mac"] and T["tool"] in {"palera1n", "checkra1n", "Legacy iOS Kit"} or (hos == "macos" and T["route"]):
        try:
            mv = tuple(int(x) for x in str(host.get("os_version", "99")).split(".")[:2])
        except ValueError:
            mv = (99,)
        known_ok = any("minimum macOS 10.8" in hf.get("fact", "") for hf in recipe.get("host_facts_verified", [])) and mv >= (10, 8)
        if mv < (10, 15) and not known_ok:
            setup.append(item("Old macOS: before running, confirm this build supports it: `otool -l <binary> | grep -A3 -E 'LC_BUILD_VERSION|LC_VERSION_MIN_MACOSX'` shows the minimum macOS. If it's newer than this Mac, use an older release of the tool or another host. (Legacy iOS Kit states macOS 10.11+.)",
                              "binary metadata; Legacy iOS Kit README", "unverified"))

    # 4. Gatekeeper on macOS (only when a computer-side tool actually runs)
    if hos == "macos" and not (T["safari"] and not T["sideload"] and not T["needs_dfu"]):
        setup.append(item("Unsigned old tools: right-click > Open, or `sudo xattr -c <tool folder>/*` if macOS says the developer can't be verified.",
                          "ios.cfw.guide p0sixspwn/palera1n guides", "documented"))

    # 5. DFU / pwnDFU physics
    if T["needs_dfu"]:
        device_steps.append(item("Put the device in DFU: " + (D.get("dfu_buttons") or "per model"),
                                 "Apple DFU procedure", "documented", actor="device_user"))
        cable = D.get("connector")
        setup.append(item(f"Cable: {'MFi-certified 30-pin to USB-A' if cable == '30-pin' else 'USB-A to Lightning (not USB-C to Lightning)' if cable == 'Lightning' else 'USB-C, direct'}; plug into a USB 2.0 or 3.0 port directly on the machine, not a front-panel or unpowered hub.",
                          SRC_LIK_TS + "; ios.cfw.guide", "documented"))
        if D.get("bootrom_class") == "limera1n":
            ladder.append(item("If Windows never catches the device in DFU (our 3G attempt): do the DFU step on the Mac instead; it detected the device where Windows didn't.",
                               OBS + " (iPhone 3G, redsn0w)", "observed", rung="host_switch"))
        if D.get("bootrom_class") == "checkm8" and T["needs_pwndfu"]:
            if amd:
                blockers.append(item("This host has an AMD CPU/USB controller: checkm8 is likely to fail here.", SRC_CFW_CHECKM8 + "; " + SRC_LIK_TS, "documented"))
                ladder.append(item("Plug the device into a PCIe USB card (non-AMD controller) on this desktop.", SRC_LIK_TS, "documented", rung="hardware_fix"))
            ladder.append(item("Retry with a different port and cable; switch USB 2 <-> USB 3.", SRC_LIK_TS, "documented", rung="retry"))
            if apple_si:
                setup.append(item("Apple Silicon: use a USB dock/hub, not a dongle; unplug and replug after 'Checkmate!' appears.", SRC_LIK_TS + "; ios.cfw.guide palera1n", "documented"))
            if (D.get("soc") or "") in ("A6", "A6X", "A7") and hos == "linux":
                ladder.append(item("A6/A7 pwnDFU has a low success rate on Linux; use macOS for the pwn step.", SRC_LIK_TS, "documented", rung="host_switch"))
            ladder.append(item("Pwn from another jailbroken iOS device (iOS 9+) with iPwnder Lite (32-bit targets) or gaster (A7-A11) + camera adapter + Lightning-to-USB-A cable, then return to the computer.",
                               SRC_LIK_PWN, "documented", rung="host_switch"))
        if D.get("bootrom_class") == "checkm8_a5_hw" and T["needs_pwndfu"]:
            setup.append(item("A5(X) can't be pwned from a computer alone. Preferred: if the device is currently jailbroken, enter kDFU mode (Legacy iOS Kit 'Enter kDFU Mode', or kDFUApp on iOS 6.0-9.3.6) - no extra hardware.",
                              SRC_LIK_A5 + "; " + SRC_LIK_TS, "documented", condition="device currently jailbroken"))
            setup.append(item("Otherwise (and always for tethered boots): Raspberry Pi Pico (RP2040, micro-USB, not Pico 2) flashed with the checkm8-a5 UF2 for this chip (8940 / 8942 / 8945) + OTG Y-cable.",
                              SRC_LIK_A5, "documented", condition="device not jailbroken, or tethered boot"))
        if D.get("bootrom_class") == "usbliter8" and T["needs_pwndfu"]:
            setup.append(item("Needs a usbliter8 board (Waveshare RP2350 USB-A) to pwn.", SRC_LIK_A12, "documented"))

    # 6. sideload / TrollStore / Safari
    if T["sideload"] and not T["trollstore"]:
        setup.append(item("Install the IPA with a sideloader (Sideloadly on Windows/macOS; Legacy iOS Kit on Linux). Free Apple ID signatures expire after 7 days: re-sign or use TrollStore where supported.",
                          "ios.cfw.guide; Legacy iOS Kit wiki/Jailbreaking", "documented"))
    if T["trollstore"]:
        setup.append(item("TrollStore route available on iOS 14.0-16.6.1 / 17.0: permanent install, no 7-day re-signing. Prefer it when the device's iOS is in range.",
                          "ios.cfw.guide", "documented"))
    if T["safari"]:
        setup.append(item("Safari-based: the device must reach the exploit page. For devices kept offline, host the page on the LAN and point the device at it (unverified: some pages fetch extra payloads from the internet).",
                          "ios.cfw.guide + our offline-fleet plan", "unverified"))

    # 6b. facts verified for this specific tool
    for hf in recipe.get("host_facts_verified", []):
        setup.append(item(hf["fact"], hf["verified"], "observed" if hf["verified"].startswith("observed") else "documented"))
    if recipe.get("status") == "authored_unverified":
        setup.append(item("These steps were written without a source guide: run them attended and log the result before automating.",
                          "recipes.json status", "documented"))

    # 7. always
    setup.append(item("Keep the device on USB power the whole run; old batteries die mid-run.", OBS + " (iPod touch 4 battery)", "observed"))
    setup.append(item("Turn off passcode and Find My on the device before starting; keep it unlocked on the home screen for normal-mode tools.", "ios.cfw.guide", "documented"))
    setup.append(item("Verify every tool file against manifest.json SHA-256 before running it.", "jailbird toolbox rule", "documented"))

    # final rungs: change the plan itself
    ladder.append(item("Pick the next recipe for this device+iOS from jailbreak_matrix.json `alternatives` (same or next tier).", "jailbreak_matrix.json", "documented", rung="recipe_switch"))
    ladder.append(item("Or take a restore route from paths_by_device.json to a version with an easier recipe.", "paths_by_device.json", "documented", rung="route_switch"))

    order = {"retry": 0, "env_fix": 1, "variant_switch": 2, "hardware_fix": 3, "host_switch": 4, "warning": 4, "recipe_switch": 5, "route_switch": 6}
    ladder.sort(key=lambda x: order.get(x.get("rung"), 9))
    return {"recipe": recipe["id"], "variants_chosen": [v["name"] for v in chosen], "variant_match": matched,
            "steps": [{"variant": v["name"], "steps": v["steps"]} for v in chosen], "host": {k: host.get(k) for k in ("label", "host_os", "os_version", "arch", "cpu_vendor")},
            "device": D, "traits": T, "blockers": blockers, "setup": setup, "device_steps": device_steps, "fallback_ladder": ladder,
            "runnable_as_is": not blockers}


def to_md(p):
    L = [f"### {p['recipe']} on {p['host'].get('label') or p['host'].get('host_os')}"
         + (f" for {p['device'].get('identifier')}" if p['device'].get('identifier') else ""),
         f"Runnable as-is: **{'yes' if p['runnable_as_is'] else 'no'}**",
         "Guide variant: " + ("; ".join(p.get("variants_chosen") or []) or "n/a")
         + ("" if p.get("variant_match", True) else " (no variant matched this iOS/chip/host exactly: review)")]
    for name, key in (("Blockers", "blockers"), ("Setup (in order)", "setup"), ("At the device", "device_steps"), ("If it fails, try next", "fallback_ladder")):
        if p[key]:
            L.append(f"**{name}**")
            for i, x in enumerate(p[key], 1):
                L.append(f"{i}. {x['text']} _[{x['confidence']}; {x['source']}]_")
    return "\n".join(L) + "\n"


def load_recipe(rid):
    for r in json.load(open(RECIPES, encoding="utf-8"))["recipes"]:
        if r["id"] == rid:
            return r
    raise SystemExit(f"unknown recipe id {rid}")


def device_for(ident):
    if not ident:
        return {}
    soc = None
    for d in json.load(open(os.path.join(HERE, "..", "matrix", "recipes_by_device.json"), encoding="utf-8")):
        if d["device"] == ident:
            soc = d["soc"]
    return device_traits(ident, soc)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    host = json.load(open(args[0], encoding="utf-8"))
    plan = resolve(host, load_recipe(args[1]), device_for(args[2] if len(args) > 2 else None))
    print(to_md(plan) if "--md" in sys.argv else json.dumps(plan, indent=1))

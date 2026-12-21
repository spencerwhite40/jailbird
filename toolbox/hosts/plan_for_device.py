#!/usr/bin/env python3
"""The hub's decision path, end to end:

    device_state.json (device_probe.sh)  +  host_profile.json (host_probe.*)
        -> matrix row (identifier + build)
        -> plan: stay on this iOS or take a restore route (jailbreak_matrix.json `plan`)
        -> the exact recipe variant scoped to this device+build (recipes.json)
        -> environment plan for this computer (resolve_env.py)

Usage:
    python3 plan_for_device.py <device_state.json> <host_profile.json> [--with-requirements] [--md]

--with-requirements  also use plans that need SHSH blobs or hardware boards (default: no-requirement plan)
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import resolve_env as RE  # noqa: E402

MATRIX = os.path.join(HERE, "..", "matrix", "jailbreak_matrix.json")
RECIPES = os.path.join(HERE, "..", "recipes", "recipes.json")
PATHS = os.path.join(HERE, "..", "matrix", "paths_by_device.json")

A5_CHIP = {"0x8940": "8940 (iPhone 4S, iPad 2 except iPad2,4)", "0x8942": "8942 (iPad2,4, iPad mini 1, iPod touch 5, Apple TV 3,1)",
           "0x8945": "8945 (iPad 3)"}


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def find_row(rows, ident, build, version):
    for r in rows:
        if r["device"] == ident and (r["build"] == build or (not build and r["version"] == version)):
            return r
    return None


def pick_recipe(recipes, tool, ident, build, family=None):
    """Most specific recipe for this tool: guide scoped to this device+build, then this device family, then the tool's general one."""
    cands = [r for r in recipes if r.get("tool") == tool]
    fam = [r for r in cands if r["applies_to"].get("scope") == "family" and r["applies_to"].get("family") == family]
    if fam:
        return fam[0]
    cands = [r for r in cands if r["applies_to"].get("scope") != "family"] or cands
    scoped = [r for r in cands if r["applies_to"].get("scope") == "guide_scoped"
              and (not r["applies_to"].get("devices") or ident in r["applies_to"]["devices"])
              and (not r["applies_to"].get("firmwares") or build in r["applies_to"]["firmwares"])]
    general = [r for r in cands if r["applies_to"].get("scope") == "tool_compatibility"]
    for group in (scoped, general, cands):
        ok = [r for r in group if r["status"] == "parsed_from_guide"] or group
        if ok:
            return ok[0]
    return None


def route_recipes(recipes, route):
    return [r for r in recipes if r.get("route") == route]


def device_context(state, traits):
    """Facts from the live device that change the plan."""
    notes = []
    if state.get("bootrom_revision") in ("new", "old"):
        notes.append({"text": f"Bootrom revision: {state['bootrom_revision']}. On iPhone 3GS / iPod touch 2 this decides whether limera1n-era jailbreaks are untethered; new-bootrom units are tethered on many versions. Check the chosen tool's notes.",
                      "source": "Legacy iOS Kit restore.sh; Restore-Downgrade", "confidence": "documented"})
    elif "gray" in str(state.get("bootrom_revision")):
        notes.append({"text": "Bootrom revision can't be told from the serial. Put the device in DFU and re-probe.", "source": "Legacy iOS Kit restore.sh", "confidence": "documented"})
    cp = (state.get("chip_id") or "").lower()
    if cp in A5_CHIP:
        notes.append({"text": f"A5 chip variant {A5_CHIP[cp]}: flash the matching checkm8-a5 UF2 if a Pi Pico is needed.", "source": "Legacy iOS Kit wiki/checkm8-a5", "confidence": "documented"})
    if state.get("jailbreak_apps_found"):
        notes.append({"text": f"Device is already jailbroken ({state['jailbreak_apps_found']}). For A5 restore routes this enables kDFU without a Pi Pico. Save onboard SHSH blobs now (Legacy iOS Kit: Save Onboard Blobs).",
                      "source": "Legacy iOS Kit wiki/checkm8-a5, Saving-onboard-SHSH-blobs", "confidence": "documented"})
    try:
        b = int(state.get("battery_percent") or -1)
        if 0 <= b < 50 and state.get("battery_charging") != "true":
            notes.append({"text": f"Battery at {b}% and not charging: plug into power before any run.", "source": "Spencer's runs, Dec 2026", "confidence": "observed"})
    except ValueError:
        pass
    try:
        free = int(state.get("disk_free_bytes") or -1)
        if 0 <= free < 10 * 1024**3 and traits.get("bootrom_class") == "checkm8":
            notes.append({"text": f"Only {free/1024**3:.1f} GB free: palera1n semi-tethered (fakefs) needs 5-10 GB; prefer rootless or tethered mode.",
                          "source": "palera1n README via theiphonewiki/ios.cfw.guide", "confidence": "documented"})
    except ValueError:
        pass
    if state.get("passcode_set") == "true":
        notes.append({"text": "Passcode is set: turn it off before jailbreaking. On A10/A11 with iOS 16, palera1n can't run if a passcode was EVER set (needs a reset).",
                      "source": "ios.cfw.guide; theiphonewiki palera1n", "confidence": "documented"})
    if state.get("activation_state") and state["activation_state"] != "Activated":
        notes.append({"text": f"Activation state is {state['activation_state']}: activate the device first; jailbreaks don't bypass activation.",
                      "source": "Legacy iOS Kit (Activation)", "confidence": "documented"})
    if state.get("ecid"):
        notes.append({"text": f"ECID {state['ecid']}: use it to save SHSH blobs for currently signed versions (tsschecker -e {state['ecid']} -d {state.get('identifier')} -s) and to look up any blobs already in the vault.",
                      "source": "tsschecker usage", "confidence": "documented"})
    return notes


def plan(state, host, with_requirements=False):
    m = load(MATRIX)
    recipes = load(RECIPES)["recipes"]
    ident, build, version = state.get("identifier"), state.get("build"), state.get("ios_version")
    out = {"device": state, "host": host.get("label") or host.get("host_os"), "steps": []}
    if state.get("mode") != "Normal" and not build:
        out["note"] = ("Device is in " + str(state.get("mode")) + " mode: iOS build isn't readable here. "
                       "Boot it normally and re-probe, or pick a restore route (they don't depend on the current build).")
    row = find_row(m["rows"], ident, build, version)
    traits = RE.device_traits(ident, row["soc"] if row else None)
    traits.update({k: state[k] for k in ("bootrom_revision", "chip_id") if state.get(k)})
    traits["ios_version"] = version
    out["device_traits"] = traits
    out["device_context"] = device_context(state, traits)
    if not row:
        out["result"] = "No matrix row for this identifier+build. Re-probe in Normal mode or check the identifier."
        return out
    choice = row["plan"].get("best_with_blobs_or_hardware") if with_requirements else None
    choice = choice or row["plan"]["best_no_requirements"]
    out["matrix_row"] = {k: row.get(k) for k in ("device_name", "family", "soc", "version", "build", "recipe", "recipe_type", "recipe_type_verified", "recipe_note", "recipe_extra_step", "alternatives", "ipsw")}
    out["plan"] = choice

    if choice["action"] != "stay":
        # A5(X) restore routes need kDFU (from a jailbroken device) unless a Pi Pico is used.
        # If the device isn't jailbroken but its CURRENT iOS has a recipe, jailbreak it first.
        if traits.get("bootrom_class") == "checkm8_a5_hw" and not state.get("jailbreak_apps_found") and row.get("recipe"):
            pre = pick_recipe(recipes, row["recipe"], ident, build, row.get("family"))
            out["steps"].append({"phase": "pre-jailbreak (to reach kDFU, no Pi Pico needed)", "tool": row["recipe"],
                                 "recipe": pre["id"] if pre else None,
                                 "env": RE.resolve(host, pre, traits) if pre else None,
                                 "note": "A5 restore routes need kDFU or a Pi Pico. Jailbreaking the current iOS first unlocks kDFU (Legacy iOS Kit: Enter kDFU Mode)."})
        rr = route_recipes(recipes, choice["action"])
        out["steps"].append({"phase": "restore", "route": choice["action"], "target": choice.get("target_version"),
                             "target_ipsw": choice.get("target_ipsw"), "recipes": [r["id"] for r in rr],
                             "env": [RE.resolve(host, r, traits) for r in rr[:1]]})
        target_build = choice.get("target_build")
        traits = dict(traits, ios_version=choice.get("target_version"))
    else:
        target_build = build
    if choice.get("recipe"):
        rec = pick_recipe(recipes, choice["recipe"], ident, target_build, row.get("family"))
        if rec:
            out["steps"].append({"phase": "jailbreak", "tool": choice["recipe"], "recipe": rec["id"],
                                 "recipe_status": rec["status"], "env": RE.resolve(host, rec, traits)})
        else:
            out["steps"].append({"phase": "jailbreak", "tool": choice["recipe"], "recipe": None,
                                 "note": "Tool is in the matrix but has no recipe entry (no AppleDB guide link)."})
    else:
        out["result"] = "No public jailbreak for this device on this or any reachable version."
    out["dev_platform"] = dev_profile(row, choice)
    return out


DEVP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "devplatform", "dev_profiles.json")


def dev_profile(row, choice):
    """What anything built for this device must follow, for the iOS it will END UP on (after any restore)."""
    import re as _re
    if not os.path.exists(DEVP):
        return None
    if row.get("family") not in ("iPhone", "iPad", "iPod touch"):
        other = os.path.join(os.path.dirname(DEVP), "dev_platform_by_device_other.json")
        if not os.path.exists(other): return None
        dev = load(other).get(row.get("device"), {})
        key = next((k for v, k in dev.get("versions", {}).items() if v.startswith(row.get("version") or "~")), None)
        prof = load(os.path.join(os.path.dirname(DEVP), "dev_profiles_other_platforms.json")).get(key) if key else None
        return dict(prof, guide="toolbox/devplatform/DEV_PLATFORM.md", other_platform=True) if prof else None
    profiles = load(DEVP)
    ver = choice.get("target_version") if choice.get("action") != "stay" else row.get("version")
    arch = (row.get("arch") or "").split(".")[0].replace("armv8", "arm64")
    m = _re.match(r"[0-9.]+", ver or "")
    p = profiles.get("%s|%s" % (arch, m.group(0) if m else ""))
    return dict(p, guide="toolbox/devplatform/DEV_PLATFORM.md") if p else None


def to_md(p):
    d = p["device"]
    L = [f"# Plan for {p.get('matrix_row', {}).get('device_name', d.get('identifier'))} ({d.get('identifier')}) on iOS {d.get('ios_version')} ({d.get('build')}), host: {p['host']}", ""]
    if p.get("note"):
        L.append(f"> {p['note']}\n")
    pl = p.get("plan")
    if pl:
        if pl["action"] == "stay":
            L.append(f"**Plan:** stay on this iOS and run **{pl['recipe']}** ({pl['overall']}).")
        else:
            L.append(f"**Plan:** {pl['action']} to iOS {pl['target_version']} ({pl['target_build']}), then **{pl['recipe']}** ({pl['overall']}). Restoring wipes the device. Firmware: {pl.get('target_ipsw')}")
    if p.get("result"):
        L.append(f"**Result:** {p['result']}")
    if p.get("device_context"):
        L.append("\n**From the device:**")
        L += [f"- {n['text']} _[{n['confidence']}]_" for n in p["device_context"]]
    dp = p.get("dev_platform")
    for s in p["steps"]:
        L.append(f"\n## {s['phase'].title()}: {s.get('route') or s.get('tool')}")
        envs = s["env"] if isinstance(s.get("env"), list) else ([s["env"]] if s.get("env") else [])
        for e in envs:
            L.append(RE.to_md(e))
        if s.get("note"):
            L.append(s["note"])
    if dp and dp.get("other_platform"):
        L += ["\n## Building for this device afterwards (" + dp["family"] + ", " + dp["os"] + " " + dp["version"] + ")"]
        L += [f"- {k}: {v}" for k, v in dp["build"].items()]
        L.append(f"- Rules applied: {', '.join(dp['rules'])} — see {dp['guide']}")
    elif dp:
        b, l, t = dp["build"], dp["language"], dp["tweak"]
        L += ["\n## Building for this device afterwards (" + dp["arch"] + ", iOS " + dp["ios"] + ")",
              f"- ARCHS: `{b['ARCHS']}` · deployment target `{b['IPHONEOS_DEPLOYMENT_TARGET']}` · Theos `TARGET = {b['theos_TARGET']}`",
              f"- Xcode: {b['xcode']}" + (f" (must include {b['ARCHS_must_include']})" if b.get("ARCHS_must_include") else ""),
              f"- Swift: {l['swift']} · C++: {l['cxx_stdlib']} · Concurrency: {l['swift_concurrency']}",
              f"- UI: {dp['frameworks']['ui']}",
              "- Package scheme(s): " + "; ".join(f"{k} → `{v['deb_Architecture']}`" for k, v in t["schemes"].items()),
              "- Theme engines: " + ", ".join(dp["theming"]["engines"]),
              f"- Backend link: " + dp["network"].get("checkin_transport", "HTTPS OK (Let's Encrypt X1 trusted)"),
              f"- Porting guide: {dp['porting_guide']}" if dp.get("porting_guide") else "- Porting guide: none for this era",
              f"- Rules applied: {', '.join(dp['rules'])} — see {dp['guide']}"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    res = plan(load(args[0]), load(args[1]), "--with-requirements" in sys.argv)
    print(to_md(res) if "--md" in sys.argv else json.dumps(res, indent=1, default=str))

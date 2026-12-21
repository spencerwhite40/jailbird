"""Executable steps for the tools and restore routes that have no numbered guide anywhere.

Every recipe here is written from the tool's own documentation (its README or release notes) and The Apple Wiki,
archived under toolbox/recipes/sources/. Each recipe carries `facts`: quotes from those sources, which
build_recipes.py verifies against the archived files (the build fails if a quote stops matching).

Status values:
  authored_from_doc   - the method and specifics come from the tool's docs; steps are written to match them.
  research_only       - not a user-runnable jailbreak (exploit library, payload, developer-only build-from-source
                        flow, or a historical method); kept so the hub explains why it won't automate it.
Steps for tools with no surviving binary say so: the hub must check the vault (manifest.json) before offering them.
"""

WIKI = "toolbox/recipes/sources/theapplewiki/"
REPO = "toolbox/recipes/sources/repos/"
LIK = "toolbox/recipes/sources/likwiki/"


def S(n, text, actor, details=None):
    d = {"n": n, "text": text, "actor": actor, "links": []}
    if details:
        d["details"] = details
    return d


def F(file, quote):
    return {"file": file, "quote": quote}


# ---------------------------------------------------------------- shared step blocks
def ipa_steps(tool, button="Jailbreak", rerun=True, extra=None, original="Cydia Impactor"):
    st = [
        S(1, f"Get the {tool} IPA from the vault (manifest.json) or its archived official link, and check its SHA-256", "computer"),
        S(2, f"Sideload the IPA with Sideloadly (Windows/macOS) or AltStore, signed with an Apple ID. The tool's original instructions used {original}; any IPA installer works", "computer"),
        S(3, "On the device: Settings > General > Device Management (iOS 15+: VPN & Device Management) > trust the developer certificate", "device_user"),
        S(4, f"Open {tool} and tap '{button}'. Keep the screen on and the device on power until it resprings or reboots", "device_user"),
    ]
    n = 5
    for e in extra or []:
        st.append(S(n, e, "device_user")); n += 1
    if rerun:
        st.append(S(n, f"After every reboot, open {tool} and run it again (semi-untethered). A free Apple ID signature expires after 7 days: re-sideload before then", "device_user"))
    return st


def desktop_steps(tool, host, mode_text, click="Jailbreak", after=None, prereq=None):
    st = []
    n = 1
    for p in prereq or []:
        st.append(S(n, p, "computer")); n += 1
    st += [S(n, f"Get {tool} for {host} from the vault (manifest.json) or its archived official link, and check its hash", "computer"),
           S(n + 1, f"Close iTunes/Finder sync. Launch {tool} (Windows: Run as administrator; macOS: right-click > Open)", "computer"),
           S(n + 2, mode_text, "device_user"),
           S(n + 3, f"Click '{click}' and leave the device connected until {tool} reports it's done", "computer")]
    n += 4
    for a in after or []:
        st.append(S(n, a, "either")); n += 1
    return st


DFU_OLD = ("Put the device in DFU mode when the tool asks: device off and plugged in, hold Power 3 s, then Power+Home 10 s, "
           "release Power and keep holding Home until the tool sees DFU")
NORMAL = "Connect the device booted normally (unlocked, passcode off) with a USB-A cable"


def rec(id_, tool, jb_type, status, reason, facts, variants, requirements=None, notices=None, source=None):
    return {"id": id_, "kind": "jailbreak", "tool": tool, "jailbreak_type": jb_type, "status": status,
            "status_reason": reason, "applies_to": {"scope": "tool_compatibility"},
            "source": source or {"url": None, "origin": "authored from the tool's docs (see facts)"},
            "requirements": [{"text": r, "links": []} for r in (requirements or [])],
            "variants": variants, "notices": [{"level": "warning", "text": t} for t in (notices or [])], "facts": facts}


def V(name, host_os, steps, flags=None):
    return {"name": name, "host_os": host_os, "host_env": {"flags": flags or []}, "steps": steps}


A = "authored_from_doc"
R = "research_only"
WIN, MAC, LIN, DEV = ["windows"], ["macos"], ["linux"], ["any"]

RECIPES = [
    # ------------------------------------------------ iPhone OS 1.x era
    rec("jb-4039", "4039", "tethered", R, "SSH-only tethered jailbreak for iPhoneOS 1.1 on iPod touch; no app launching (1.1.1 SpringBoard patches don't work on 1.1). Distribution was a pastebin; no archived binary in the vault.",
        [F(WIKI + "4039.wiki", "is a tethered iPhoneOS 1.1 jailbreak for the iPod touch"),
         F(WIKI + "4039.wiki", "the only way to launch 3rd-party apps on it is via SSH")], []),
    rec("jb-apptapp-installer", "AppTapp Installer", "untethered", A,
        "iPhone OS 1.0.0-1.0.2. The tool downloads the firmware, patches the restore ramdisk and kernelcache and uploads them; steps follow that flow.",
        [F(WIKI + "AppTapp_Installer.wiki", "for iPhone OS 1.0.0-1.0.2"),
         F(WIKI + "AppTapp_Installer.wiki", "It works by downloading the firmware file for the version selected")],
        [V("Windows or Mac OS X", WIN + MAC, desktop_steps("AppTapp Installer", "Windows/Mac OS X", NORMAL + "; activated device on 1.0-1.0.2", click="Jailbreak (select the device's firmware version)",
           after=["The tool fetches the IPSW, patches the ramdisk/kernel and pushes them; wait for the device to reboot", "Confirm Installer.app on the home screen"]), ["needs_32bit_or_old_os"])],
        requirements=["iPhone (1st generation) or iPod touch on iPhone OS 1.0.0-1.0.2", "Windows XP-era or PPC/Intel Mac OS X 10.4 host"]),
    rec("jb-breezy", "Breezy", "untethered", A, "Mac counterpart to iBrickr for iPhone OS 1.0.x; needs the firmware file path for the jailbreak.",
        [F(WIKI + "Breezy.wiki", "Breezy was one of the first jailbreaks for iPhone OS 1.0.x"),
         F(WIKI + "Breezy.wiki", "Made it so that the firmware path is only required when doing a jailbreak")],
        [V("Mac OS X (PPC or Intel)", MAC, desktop_steps("Breezy 1.1.1", "Mac OS X", NORMAL, after=["Point Breezy at the matching iPhone OS 1.0.x IPSW when asked", "Wait for the restore-mode jailbreak to finish and the iPhone to reboot"]), ["needs_32bit_or_old_os"])],
        requirements=["iPhone (1st generation) on iPhone OS 1.0.x", "Mac OS X 10.4-era (Breezy 1.1+ also runs on PPC)"]),
    rec("jb-ibrickr", "iBrickr", "untethered", A, "iPhone OS 1.0.x via Restore Mode; talks AFC and prompts 'Free your iPhone' if AFC2 isn't present.",
        [F(WIKI + "IBrickr.wiki", "was a jailbreak for iPhone OS 1.0.x, which utilized Restore Mode"),
         F(WIKI + "IBrickr.wiki", "iBrickr will prompt the user to \"Free your iPhone.\"")],
        [V("Windows", WIN, desktop_steps("iBrickr", "Windows", NORMAL + " (iTunes 7.x installed for its device driver)", click="Free your iPhone",
           after=["iBrickr puts the device in Restore Mode, patches it and reboots it", "Use the Applications tab afterwards to install PXL packages"]), ["needs_32bit_or_old_os"])],
        requirements=["iPhone (1st generation) on 1.0.x (iBrickr 0.9 also guides a 1.1.1 -> 1.0.2 downgrade)"]),
    rec("jb-idemocracy", "iDemocracy", "untethered", A, "iPhone OS 1.1.1-1.1.4 Ramdisk Hack via iPHUC; installs Installer.app.",
        [F(WIKI + "IDemocracy.wiki", "is an untethered jailbreak for iPhone OS 1.1.1-1.1.4"), F(WIKI + "IDemocracy.wiki", "It installed Installer.app onto the device")],
        [V("Windows or macOS", WIN + MAC, desktop_steps("iDemocracy", "Windows/Mac OS X", NORMAL, after=["Wait for the Ramdisk Hack to run and the device to reboot", "Confirm Installer.app on the home screen"]), ["needs_32bit_or_old_os"])]),
    rec("jb-ijailbreak", "iJailbreak", "untethered", A, "Mac, iPhone/iPod touch 1st gen on 1.1.1-1.1.4; enables SSH through iPHUC.",
        [F(WIKI + "IJailbreak.wiki", "on iPhone OS 1.1.1-1.1.4"), F(WIKI + "IJailbreak.wiki", "It interfaces with iPHUC to enable SSH on the device")],
        [V("Mac OS X", MAC, desktop_steps("iJailbreak", "Mac OS X", NORMAL, after=["Wait for it to finish and reboot the device", "Connect over SSH (root / alpine on iPhone OS 1) to confirm"]), ["needs_32bit_or_old_os"])]),
    rec("jb-iliberty", "iLiberty+", "untethered", A, "Script-driven GUI for firmware 1.1.4 and earlier (iLibertyX on Mac); downloads payloads itself.",
        [F(WIKI + "ILiberty+.wiki", "is a universal GUI tool to jailbreak, activate and as unlock firmwares 1.1.4 and earlier"),
         F(WIKI + "ILiberty+.wiki", "Directly download missing payloads in GUI")],
        [V("Windows (iLiberty+) or Mac OS X (iLibertyX)", WIN + MAC, desktop_steps("iLiberty+", "Windows / Mac OS X (iLibertyX)", NORMAL, click="Jailbreak (choose Installer and/or Cydia payloads)",
           after=["Let it download any missing payloads", "Wait for the device to reboot"]), ["needs_32bit_or_old_os"])]),
    rec("jb-independence", "iNdependence", "untethered", A, "Cocoa app for iPhone OS 1.x: jailbreak, activation, SSH, ringtones/apps.",
        [F(WIKI + "INdependence.wiki", "is a Cocoa-based application for Mac OS X which provides an easy-to-use interface for jailbreaking")],
        [V("Mac OS X", MAC, desktop_steps("iNdependence", "Mac OS X", NORMAL, after=["Use the SSH tab to install SSH if you need shell access"]), ["needs_32bit_or_old_os"])]),
    rec("jb-iplus", "iPlus", "untethered", A, "Command-line jailbreak for the 8GB iPhone on 1.1.4 (later folded into iLiberty+, which is the GUI way to run it).",
        [F(WIKI + "IPlus.wiki", "command-line untethered jailbreak for the 8GB iPhone on iPhone OS 1.1.4"), F(WIKI + "IPlus.wiki", "This tool was later integrated into iLiberty+")],
        [V("Windows or Mac OS X", WIN + MAC, [S(1, "Prefer iLiberty+ (it bundles iPlus with a GUI); otherwise get the iPlus CLI from the vault", "computer"),
                                             S(2, NORMAL + " (iPhone 1st gen 8GB on 1.1.4)", "device_user"),
                                             S(3, "Run iPlus from a terminal and follow its prompts until the device reboots", "computer")], ["needs_32bit_or_old_os"])]),
    rec("jb-jailbreakme-appsnapp", "JailbreakMe AppSnapp", "untethered", A,
        "Safari jailbreak for iPhone OS 1.1.1: a libTiff TIFF exploit that also installs Installer.app and patches the hole. Needs the archived page served to the device.",
        [F(WIKI + "AppSnapp.wiki", "for iPhone OS 1.1.1"), F(WIKI + "AppSnapp.wiki", "an \"Install AppSnapp\" button appears"),
         F(WIKI + "AppSnapp.wiki", "loads a TIFF file that exploits a libTiff vulnerability")],
        [V("Safari on the device", DEV, [S(1, "Serve the archived AppSnapp page and TIFF from a computer on the same Wi-Fi over plain HTTP (iPhone OS 1 Safari can't use modern HTTPS)", "computer"),
                                          S(2, "On the device, open Safari to the hosted page and tap 'Install AppSnapp'", "device_user"),
                                          S(3, "Wait while Safari closes and the device installs Installer.app", "device_user")])],
        notices=["Page assets are not in the vault yet."]),
    rec("jb-soft-upgrade", "Soft Upgrade", "untethered", R, "A method, not a tool: replacing system files from a jailbroken older firmware to 'upgrade' while staying jailbroken (used by the first 1.1.3 jailbreak, e.g. via iBrickr). Superseded by the Ramdisk Hack.",
        [F(WIKI + "Soft_Upgrade.wiki", "It was not strictly a jailbreak or exploit per se")], []),
    rec("jb-touchfree", "touchFree", "untethered", A, "First automated iPod touch jailbreak; used together with OktoPrep for 1.1.2.",
        [F(WIKI + "TouchFree.wiki", "It is used in conjunction with OktoPrep to jailbreak iPhone OS 1.1.2")],
        [V("Windows or Mac OS X", WIN + MAC, [S(1, "On the iPod touch while still on 1.1.1: install OktoPrep (as its release notes direct), then update to 1.1.2 in iTunes", "device_user"),
                                              S(2, "Get touchFree from the vault and run it with the iPod connected", "computer"),
                                              S(3, "Wait for touchFree to finish and the iPod to reboot", "either")], ["needs_32bit_or_old_os"])]),
    rec("jb-whitera1n", "Whitera1n", "untethered", A, "CLI for iPhone OS 1 Ramdisk Hack jailbreak, downgrade and dual-boot (1.1-1.1.5 on iPhone 4/8GB, iPod touch 8/16GB).",
        [F(WIKI + "Whitera1n.wiki", "It uses the Ramdisk Hack to jailbreak iPhone OS 1 devices"),
         F(WIKI + "Whitera1n.wiki", "the user can switch between the two systems by running <code>/bin/oldos</code>")],
        [V("Windows", WIN, [S(1, "Get Whitera1n from the vault; install iTunes 7.x for the device driver", "computer"), S(2, NORMAL, "device_user"),
                            S(3, "Run whitera1n from an elevated command prompt with the jailbreak (or dual-boot) option and follow its prompts", "computer"),
                            S(4, "Dual-boot only: switch systems on the device with /bin/oldos and /bin/newos", "device_user")], ["needs_32bit_or_old_os"])]),
    rec("jb-winstaller", "wiNstaller", "untethered", A, "Windows one-click for iPhone OS 1.0.2: jailbreak/activate/install apps; needs iTunes 7.3.x or 7.4.x and .NET 2.0 (GUI).",
        [F(WIKI + "WiNstaller.wiki", "untethered jailbreak for the iPhone on iPhone OS 1.0.2"),
         F(WIKI + "WiNstaller.wiki", "iTunes 7.3.x or 7.4.x installed")],
        [V("Windows", WIN, desktop_steps("wiNstaller", "Windows", NORMAL, prereq=["Install iTunes 7.3.x or 7.4.x (wiNstaller needs its iTunesMobileDevice.dll) and .NET Framework 2.0"]), ["needs_32bit_or_old_os"])]),
    rec("jb-ziphone", "ZiPhone", "untethered", A, "Windows/Mac/Linux all-in-one for iPhone OS 1.x (jailbreak, activate, unlock).", [F(WIKI + "ZiPhone.wiki", "ZiPhone")],
        [V("Windows, Mac OS X or Linux", WIN + MAC + LIN, desktop_steps("ZiPhone", "the host", "Connect the device; ZiPhone puts it into Recovery Mode itself", click="Jailbreak (do NOT tick unlock/activate options you don't need)"), ["needs_32bit_or_old_os"])]),
    # ------------------------------------------------ iPhone OS 2.x era
    rec("jb-greengr4ss", "greengr4ss", "untethered", A, "CLI for iPod touch 2G on 2.2.1, using 24kPwn + ARM7 Go via a specific DFU image, based on redsn0w Lite.",
        [F(WIKI + "Greengr4ss.wiki", "specifically for the iPod touch (2nd generation), packaged as a command-line utility"),
         F(WIKI + "Greengr4ss.wiki", "It makes use of the 24kPwn exploit and the ARM7 Go exploit")],
        [V("Windows or Mac OS X", WIN + MAC, [S(1, "Get greengr4ss and the iPod touch 2G 2.2.1 IPSW (firmware_links.json)", "computer"), S(2, DFU_OLD, "device_user"),
                                              S(3, "Run greengr4ss from a terminal and follow its prompts; it uploads the DFU image and restores", "computer"),
                                              S(4, "Device reboots untethered (old bootrom iPod touch 2G only: 24kPwn)", "either")], ["needs_32bit_or_old_os"])],
        notices=["24kPwn only exists on old-bootrom iPod touch 2G (ModelNumber not 'MC')."]),
    rec("jb-pusher", "Pusher", "untethered", A, "RiPDev macOS jailbreak for iPhone/iPhone 3G on 2.0.2-2.2.1.",
        [F(WIKI + "Pusher.wiki", "Pusher was an iPhone OS 2.0.2-2.2.1 jailbreak for iPhone and iPhone 3G")],
        [V("Mac OS X", MAC, desktop_steps("Pusher", "Mac OS X", DFU_OLD), ["needs_32bit_or_old_os"])]),
    rec("jb-quickfreedom", "QuickFreedom", "untethered", A, "Windows (XP/Vista), iPod touch 2G on 2.2.1/3.0 via 24kpwn; 5-step process with DFU guide; installs Cydia/Icy/Installer.",
        [F(WIKI + "QuickFreedom.wiki", "the first untethered jailbreak for the iPod touch (2nd generation) on iPhone OS 2.2.1 and iPhone OS 3.0, using the 24kpwn exploit"),
         F(WIKI + "QuickFreedom.wiki", "Easy to use 5-step process")],
        [V("Windows XP/Vista", WIN, desktop_steps("QuickFreedom", "Windows", DFU_OLD + " (QuickFreedom shows full DFU instructions)", click="Start",
           after=["Choose Cydia/Icy/Installer when asked", "Wait for the custom restore and reboot"]), ["needs_32bit_or_old_os"])]),
    rec("jb-quickpwn", "QuickPwn", "untethered", A, "iPhone Dev Team tool for 2.0-2.2.1 (Windows, later Mac GUI); replaced by redsn0w.",
        [F(WIKI + "QuickPwn.wiki", "allowed people to quickly jailbreak their iPhoneOS 2.0 - 2.2.1 devices"), F(WIKI + "QuickPwn.wiki", "replaced_by            = redsn0w")],
        [V("Windows or Mac OS X", WIN + MAC, desktop_steps("QuickPwn", "the host", DFU_OLD, click="Next (select the device's IPSW when asked)"), ["needs_32bit_or_old_os"])],
        notices=["redsn0w covers the same devices/versions and is the better choice."]),
    rec("jb-redtool", "redTool", "untethered", A, "Windows C# tool, iPod touch 2G (MB) on 2.2.1, untethered.",
        [F(WIKI + "RedTool.wiki", "redTool gives users an untethered jailbreak on the iPod touch (2nd generation MB) on 2.2.1")],
        [V("Windows", WIN, desktop_steps("redTool 1.01", "Windows", DFU_OLD), ["needs_32bit_or_old_os"])]),
    rec("jb-redsn0w-lite", "redsn0w Lite", "tethered", R, "A payload, not a standalone tool: the Dev Team's ARM7 Go payload for iPod touch 2G 2.2.1, meant to be used inside a PwnageTool custom IPSW.",
        [F(WIKI + "Redsn0w_Lite.wiki", "It is meant to be used with PwnageTool to create a custom IPSW")], []),
    rec("jb-unofficialsn0w", "unofficialsn0w", "tethered", A, "Windows, iPod touch 2G 2.2.1: ARM7 Go via a patched DFU image, then restore a custom IPSW.",
        [F(WIKI + "Unofficialsn0w.wiki", "It makes use of the ARM7 Go exploit (uploaded via a patched DFU image), which then allows the user to restore the device with a custom IPSW")],
        [V("Windows", WIN, [S(1, "Get unofficialsn0w and the 2.2.1 iPod touch 2G IPSW", "computer"), S(2, DFU_OLD, "device_user"),
                            S(3, "Run unofficialsn0w: it uploads the patched DFU image and builds/restores the custom IPSW", "computer"),
                            S(4, "Tethered: boot it with a computer every time (redsn0w 'Just boot' works)", "either")], ["needs_32bit_or_old_os"])]),
    rec("jb-untetherizer", "Untetherizer", "untethered", A, "macOS counterpart to QuickFreedom for iPod touch 2G (24kpwn), based on redsn0w Lite/ARM7 Go.",
        [F(WIKI + "Untetherizer.wiki", "as a macOS counterpart to QuickFreedom")],
        [V("Mac OS X", MAC, desktop_steps("Untetherizer", "Mac OS X", DFU_OLD), ["needs_32bit_or_old_os"])]),
    rec("jb-winpwn", "WinPwn", "untethered", A, "Windows custom-IPSW builder (PwnageTool alternative) for 1.1.4 and 2.0-2.0.2; replaced by sn0wbreeze.",
        [F(WIKI + "WinPwn.wiki", "This program is a Windows alternative to PwnageTool"), F(WIKI + "WinPwn.wiki", "This program could jailbreak 1.1.4, and 2.0.0 to 2.0.2")],
        [V("Windows", WIN, [S(1, "Get WinPwn 2.0.0.4 and the target stock IPSW", "computer"), S(2, "Build a custom IPSW in WinPwn (drag the IPSW in, keep Cydia/Installer ticked)", "computer"),
                            S(3, "Put the device in DFU (WinPwn's DFU helper pwns it)", "device_user"),
                            S(4, "In iTunes 7/8, Shift+click Restore and pick the custom IPSW", "computer")], ["needs_32bit_or_old_os"])]),
    # ------------------------------------------------ iPhone OS 3.x
    rec("jb-purplera1n", "purplera1n", "tethered", A, "One-click for iPhone, 3GS, iPod touch 1/2 on iPhone OS 3.0 only (iBoot env var overflow). Tethered on 3GS.",
        [F(WIKI + "Purplera1n.wiki", "on iPhone OS 3.0 only (not 3.0.1 or later)"),
         F(WIKI + "Purplera1n.wiki", "purplera1n sends the enter recovery commands using MobileDevice Framework")],
        [V("Windows or Mac OS X", WIN + MAC, desktop_steps("purplera1n", "the host", NORMAL + "; purplera1n puts it into Recovery Mode itself", click="make it ra1n",
           after=["Tap the purplera1n icon on the device to install Cydia"]), ["needs_32bit_or_old_os"])]),
    rec("jb-blackra1n", "blackra1n", "tethered", A, "geohot one-click for all devices on 3.1-3.1.2; tethered on new-bootrom devices. Press 'make it ra1n' again if it doesn't boot.",
        [F(WIKI + "Blackra1n.wiki", "It jailbreaks all devices on 3.1, 3.1.1 and 3.1.2"),
         F(WIKI + "Blackra1n.wiki", "plug in your iDevice and press \"Make it ra1n\""),
         F(WIKI + "Blackra1n.wiki", "If is does not boot, just press \"make it ra1n\" again")],
        [V("Windows or Mac OS X", WIN + MAC, desktop_steps("blackra1n", "the host", NORMAL, click="Make it ra1n",
           after=["If the device doesn't boot, press 'make it ra1n' again (tethered units)", "Open the blackra1n app on the device and install Cydia"]), ["needs_32bit_or_old_os"])]),
    rec("jb-spirit", "Spirit", "untethered", A, "Userland jailbreak for iOS 3.1.2-3.2 (Mac/Windows/Linux); needs iTunes 9.0+ and an activated device. Windows c0000005 error: run in Windows 98 compatibility mode.",
        [F(WIKI + "Spirit.wiki", "jailbreaks all devices running iOS 3.1.2 through 3.2"), F(WIKI + "Spirit.wiki", "Spirit also requires iTunes 9.0 or greater"),
         F(WIKI + "Spirit.wiki", "Since MobileBackup requires activation to be used, Spirit requires activation"),
         F(WIKI + "Spirit.wiki", "Running Spirit in Compatibility Mode as Windows 98 will get around this")],
        [V("Windows, Mac OS X or Linux", WIN + MAC + LIN, desktop_steps("Spirit", "the host", NORMAL + "; device must be activated", prereq=["Install iTunes 9.0 or newer (Windows/Mac)"],
           after=["Windows error c0000005: set spirit.exe to Windows 98 compatibility mode and retry"]), ["needs_32bit_or_old_os"])]),
    rec("jb-spiritnet", "SpiritNET", "untethered", A, "Spirit derivative that runs on modern Windows; same device/version scope as Spirit (3.1.2-3.2).",
        [F(WIKI + "SpiritNET.wiki", "SpiritNET is a derivative of the Spirit jailbreak designed to run on modern Windows versions")],
        [V("Windows 10/11", WIN, desktop_steps("SpiritNET", "Windows", NORMAL + "; device must be activated"))]),
    # ------------------------------------------------ iOS 4-5
    rec("jb-unthredera1n", "unthredera1n", "untethered", A, "Untethered for iPod touch 3, iPhone 3GS and A4 (not Apple TV 2) on 4.3.4-4.3.5 and 5.0-5.1.1; Linux x86_64 and macOS. unthredeh4il extends it (incl. Apple TV 2).",
        [F(WIKI + "Unthredera1n.wiki", "running iOS 4.3.4 - 4.3.5 and 5.0 - 5.1.1"), F(WIKI + "Unthredera1n.wiki", "It is currently available for Linux (x86_64) and macOS")],
        [V("Linux x86_64 or macOS", MAC + LIN, desktop_steps("unthredera1n", "Linux x86_64 / macOS", DFU_OLD, click="the jailbreak command (run from a terminal; sudo on Linux)"))]),
    rec("jb-cinject", "cinject", "untethered", A, "iPhone Dev Team CLI that installs the Rocky Racoon untether on iOS 5.1.1 (for Windows users, since Absinthe was macOS-only at the time).",
        [F(WIKI + "Cinject.wiki", "used to install the Rocky Racoon untethered jailbreak on iOS 5.1.1"), F(WIKI + "Cinject.wiki", "It is made available for macOS and Windows")],
        [V("Windows or Mac OS X", WIN + MAC, [S(1, "Device on iOS 5.1.1 already jailbroken (tethered/Absinthe) or follow cinject's README for a clean install", "device_user"),
                                              S(2, "Get cinject 0.5.4 and its README from the vault; run it from a terminal as the README shows", "computer"),
                                              S(3, "Reboot: the Rocky Racoon untether should boot jailbroken", "either")], ["needs_32bit_or_old_os"])],
        notices=["Absinthe 2.0.4 (greenpois0n) does the same job with a GUI on Windows/Mac/Linux."]),
    rec("jb-sn0wbreeze", "sn0wbreeze", "untethered", A, "Windows custom-IPSW builder (XPwn GUI). Restoring custom firmware needs iTunes BEFORE 11.1 (11.1+ rehashes the firmware).",
        [F(WIKI + "Sn0wbreeze.wiki", "is a tool used to create custom IPSWs to restore, similar to PwnageTool"),
         F(WIKI + "Sn0wbreeze.wiki", "you will need a version of iTunes BEFORE 11.1")],
        [V("Windows", WIN, [S(1, "Install an iTunes older than 11.1 (custom IPSW restores fail on 11.1+)", "computer"),
                            S(2, "Get sn0wbreeze and the device's stock IPSW; build a custom IPSW (Simple or Expert mode)", "computer"),
                            S(3, "Put the device in pwned DFU with sn0wbreeze's iREB/DFU helper", "device_user"),
                            S(4, "In iTunes, Shift+click Restore and pick the custom IPSW", "computer"),
                            S(5, "Tethered builds only: boot with sn0wbreeze's tethered boot each time", "either")], ["needs_32bit_or_old_os"])],
        notices=["Legacy iOS Kit's custom IPSW route replaces this on current hosts."]),
    rec("jb-ac1dsn0w", "Ac1dSn0w", "tethered", A, "Pwn Dev Team macOS tool, tethered iOS 5.0/5.0.1 on iPad, iPhone 3GS, iPhone 4, iPod touch 4. Boots without an IPSW because it embeds Apple code, which led to DMCA pulls: no archived binary in the vault.",
        [F(WIKI + "Ac1dSn0w.wiki", "from the Pwn Dev Team for iOS 5.0 and 5.0.1 on the iPad, iPhone 3GS, iPhone 4 and iPod touch (4th generation)"),
         F(WIKI + "Ac1dSn0w.wiki", "operating system       = macOS"), F(WIKI + "Ac1dSn0w.wiki", "directly embedding Apple code in their program")],
        [V("Mac OS X", MAC, desktop_steps("Ac1dSn0w Beta 2", "Mac OS X", DFU_OLD, after=["Tethered: run Ac1dSn0w's boot option with the device in DFU after every reboot"]), ["needs_32bit_or_old_os"])],
        notices=["No vault copy (pulled over embedded Apple code). redsn0w 0.9.15b3 covers the same devices and versions."]),
    # ------------------------------------------------ iOS 7
    rec("jb-geeksn0w", "Geeksn0w", "semi-tethered", A, "iPhone 4 only on iOS 7.1.x (limera1n, A4). Windows only; needs 32-bit Java (JDK) and .NET; does NOT need iTunes.",
        [F(WIKI + "Geeksn0w.wiki", "Geeksn0w is a semi-tethered jailbreak for the iPhone 4 on iOS 7.1.x"),
         F(WIKI + "Geeksn0w.wiki", "Geeksn0w requires Java Development Kit for 32-bit PCs and .NET Framework"),
         F(WIKI + "Geeksn0w.wiki", "Geeksn0w does not need iTunes to be installed")],
        [V("Windows", WIN, desktop_steps("Geeksn0w", "Windows", DFU_OLD, prereq=["Install 32-bit JDK and .NET Framework"],
           after=["Semi-tethered: after a reboot, run Geeksn0w's boot option again to boot jailbroken"]))]),
    rec("jb-ragebreak", "RageBreak", "tethered", A, "iPhone 4 on iOS 7.0-7.0.5, Windows; deprecated by its author in favor of geeksn0w.",
        [F(WIKI + "RageBreak.wiki", "for the iPhone 4 on iOS 7.0-7.0.5")],
        [V("Windows", WIN, desktop_steps("RageBreak", "Windows", DFU_OLD, after=["Tethered: boot it with the computer after every reboot"]))]),
    rec("jb-orangesn0w", "orangesn0w", "tethered", A, "iPhone 4 on iOS 7.1 beta 1 only.", [F(WIKI + "Orangesn0w.wiki", "is a tethered jailbreak for iOS 7.1 beta 1 on the iPhone 4")],
        [V("Windows", WIN, desktop_steps("orangesn0w", "Windows", DFU_OLD))]),
    # ------------------------------------------------ iOS 8
    rec("jb-pangu8", "Pangu8", "untethered", A, "All devices on iOS 8.0-8.1 except Apple TV; 1.1.0+ installs Cydia by default.",
        [F(WIKI + "Pangu8.wiki", "is an untethered jailbreak for all devices on iOS 8.0 through 8.1, except the Apple TV"),
         F(WIKI + "Pangu8.wiki", "version 1.1.0 was released to fix the remaining bugs and include Cydia by default")],
        [V("Windows or macOS", WIN + MAC, desktop_steps("Pangu8 (latest 1.2.x)", "Windows/macOS", NORMAL + "; turn off Find My iPhone and set Airplane Mode", click="Start Jailbreak"))]),
    rec("jb-taig", "TaiG", "untethered", A, "All devices on iOS 8.0-8.4 (no Apple TV/Watch). Its downloads are dead and the app contacts TaiG's servers, which are gone: likely unrunnable.",
        [F(WIKI + "TaiG.wiki", "is an untethered jailbreak for all devices on iOS 8.0-8.4"),
         F(WIKI + "TaiG.wiki", "the application will still try to access TaiG server which is no longer running")],
        [V("Windows or macOS", WIN + MAC, desktop_steps("TaiG", "Windows/macOS", NORMAL + "; Find My iPhone off, passcode off", click="Start"))],
        notices=["Expected to fail: TaiG phones home to servers that no longer exist. Prefer PPJailbreak 2.0 or EverPwnage/Home Depot depending on device."]),
    rec("jb-ppjailbreak", "PPJailbreak", "untethered", A, "iOS 8.0-8.4 all devices (not Apple TV/Watch); a later release repackages yalu for 10.0.1-10.2 (64-bit except iPhone 7).",
        [F(WIKI + "PPJailbreak.wiki", "is an untethered jailbreak for all devices on iOS 8.0-8.4"),
         F(WIKI + "PPJailbreak.wiki", "For iOS 10.0.1-10.2, all 64-bit devices are supported except iPhone 7")],
        [V("Windows or macOS", WIN + MAC, desktop_steps("PPJailbreak", "Windows/macOS", NORMAL + "; Find My iPhone off, passcode off", click="Start"))]),
    # ------------------------------------------------ iOS 10
    rec("jb-yalu", "Yalu", "semi-untethered", A, "yalu102: 64-bit (not iPhone 7) iOS 10.0-10.2 IPA; mach_portal/extra_recipe variants for 10.1-10.1.1 and iPhone 7.",
        [F(WIKI + "Yalu.wiki", "Later, another version was released supporting iOS 10.0-10.2"),
         F(REPO + "kpwn_yalu102/README.md", "Run the project")],
        [V("IPA sideload", DEV, ipa_steps("yalu102", button="go"))]),
    rec("jb-mach-portal", "mach_portal", "semi-untethered", A, "Ian Beer's mach_portal + yalu for iOS 10.1-10.1.1 (yalu beta IPA).",
        [F(WIKI + "Yalu.wiki", "supporting some devices running iOS 10.1-10.1.1")], [V("IPA sideload", DEV, ipa_steps("mach_portal+yalu", button="go"))]),
    rec("jb-extra-recipe", "extra_recipe", "semi-untethered", A, "extra_recipe+yaluX for iPhone 7/7 Plus on iOS 10.0-10.1.1 (IPA from qwertyoruiop's site).",
        [F(WIKI + "Yalu.wiki", "extra_recipe (10.0-10.1.1 for iPhone 7)")], [V("IPA sideload", DEV, ipa_steps("extra_recipe", button="go"))]),
    rec("jb-jbme", "JBMe", "semi-untethered", R, "qwertyoruiop's jbme.qwertyoruiop.com web front for yalu-era jailbreaks; no archived page or binary documented. Use yalu102/Meridian/h3lix for the same versions.",
        [], []),
    rec("jb-g0blin", "g0blin", "semi-untethered", A, "64-bit A7-A9 on iOS 10.3.x; sideloaded IPA; superseded by doubleH3lix.",
        [F(WIKI + "G0blin.wiki", "semi-untethered jailbreak for 64-bit A7-A9 devices running iOS 10.3.x"),
         F(WIKI + "G0blin.wiki", "g0blin works by sideloading an IPA using tools like Cydia Impactor")],
        [V("IPA sideload", DEV, ipa_steps("g0blin RC2", button="go"))], notices=["doubleH3lix is the more stable choice for the same devices."]),
    rec("jb-greeng0blin", "greeng0blin", "semi-untethered", A, "tvOS 10.2.2 (Apple TV 4/HD).", [F(WIKI + "Greeng0blin.wiki", "supporting tvOS 10.2.2")],
        [V("IPA sideload (tvOS)", DEV, [S(1, "Get the greeng0blin IPA", "computer"), S(2, "Sideload to the Apple TV with Xcode (wireless pairing) or Sideloadly with a developer account", "computer"),
                                        S(3, "Open greeng0blin on the Apple TV and run it; re-run after reboots", "device_user")])]),
    rec("jb-doubleh3lix-using-doubleh3lix-ipa", "doubleh3lix", "semi-untethered", A, "64-bit iOS 10.x (h3lix family by tihmstar); sideloaded IPA.",
        [F(WIKI + "G0blin.wiki", "due to the release of the more stable doubleH3lix")], [V("IPA sideload", DEV, ipa_steps("doubleH3lix"))]),
    rec("jb-meridian-using-meridian-ipa", "Meridian", "semi-untethered", A, "All 64-bit iOS 10.0-10.3.3; IPA sideload or TotallyNotSpyware in Safari. If Cydia/bootstrap breaks, use LukeZGD's MeridianFix.",
        [F(WIKI + "Meridian.wiki", "semi-untethered jailbreak for all 64-bit devices running iOS 10.0-10.3.3"),
         F(WIKI + "Meridian.wiki", "Meridian works by sideloading an IPA using Cydia Impactor or using TotallyNotSpyware through Safari"),
         F(WIKI + "Meridian.wiki", "LukeZGD created the MeridianFix fork")],
        [V("IPA sideload", DEV, ipa_steps("Meridian", button="go")),
         V("Safari (TotallyNotSpyware)", DEV, [S(1, "Serve the archived TotallyNotSpyware site (toolbox/web-jailbreaks) on the LAN over HTTP, or open the live site if it still works", "computer"),
                                               S(2, "On the device open it in Safari, choose Meridian, and follow the prompts", "device_user")])]),
    rec("jb-mineekjb", "mineekJB", "semi-untethered", A, "iPad mini 2, iPad Air or iPhone 5s on iOS 10.3.3.", [F(WIKI + "MineekJB.wiki", "[[iPhone 5s]] running iOS 10.3.3")],
        [V("IPA sideload", DEV, ipa_steps("mineekJB"))]),
    rec("jb-p0insettia", "p0insettia", "semi-tethered", A, "iPhone 5 on iOS 10.3.4 via checkm8 (macOS 10.13+ Intel); semi-untethered reloader IPA after a first semi-tethered jailbreak. Package from https://dora2ios.github.io/repo.",
        [F(REPO + "dora2-iOS_p0insettia/README.md", "iPhone 5 (N41/N42) - iOS 10.3.4"), F(REPO + "dora2-iOS_p0insettia/README.md", "macOS 10.13 (or later?) (intel/x86_64)"),
         F(REPO + "dora2-iOS_p0insettia/README.md", "you need to jailbreak your device with \"semi-tethered jailbreak\" first")],
        [V("macOS (Intel, 10.13+)", MAC, [S(1, "Build or get p0insettia (git clone --recursive, ./build.sh all) on an Intel Mac", "computer"),
                                          S(2, "Put the iPhone 5 in DFU and run the semi-tethered boot from build/", "either"),
                                          S(3, "Optional semi-untethered: sideload the p0insettia reloader IPA and run it after reboots", "device_user"),
                                          S(4, "Add https://dora2ios.github.io/repo in Cydia for the jailbreak package", "device_user")])],
        notices=["For an untethered iOS 10 on iPhone 5 with iOS 7.1.x blobs, Legacy iOS Kit points to p0insettia plus."]),
    rec("jb-tetherbootx32", "tetherbootX32", "tethered", R, "dora2ios tethered-boot tool for 32-bit devices; no archived README or binary in this archive.", [], []),
    # ------------------------------------------------ iOS 11-12
    rec("jb-liberios", "LiberiOS", "semi-untethered", A, "iOS 11.0-11.1.2, QiLin; 'dev' jailbreak: no Cydia, Levin's binaries in /jb; use /jb/makeMeAtHome.sh to set paths.",
        [F(WIKI + "LiberiOS.wiki", "for devices running iOS 11.0 - 11.1.2"),
         F(WIKI + "LiberiOS.wiki", "use <code>/jb/makeMeAtHome.sh</code>")],
        [V("IPA sideload", DEV, ipa_steps("LiberiOS", button="Jailbreak", extra=["Connect over SSH and run /jb/makeMeAtHome.sh to put the /jb tools on your PATH"]))]),
    rec("jb-coalfire", "Coalfire", "semi-untethered", A, "iOS 11.1.2 (15B202) EXACTLY; sideload and leave the app running.",
        [F(REPO + "Coalfire-Research_iOS-11.1.2-15B202-Jailbreak/README.md", "If you don't have this *exact* version it won't work for you"),
         F(REPO + "Coalfire-Research_iOS-11.1.2-15B202-Jailbreak/README.md", "It is recommended to sideload the app, and leave it running")],
        [V("IPA sideload", DEV, ipa_steps("Coalfire", extra=["Leave the app running afterwards (closing it causes code-signing problems)"]))]),
    rec("jb-to-panga", "to.panga", "semi-untethered", R, "Developer jailbreak for iOS 11; no user build or docs archived.", [F(WIKI + "To.panga.wiki", "to.panga was a developer jailbreak for iOS 11")], []),
    rec("jb-sa-gon", "Saïgon", "semi-untethered", A, "Select 64-bit devices on iOS 10.2.1; sideloaded IPA (v0rtex since beta 3). Hold 'jailbreak' then tap again to reinstall Cydia.",
        [F(WIKI + "Sa_gon.wiki", "developed by cheesecakeufo"), F(WIKI + "Sa_gon.wiki", "Saïgon works by sideloading an IPA using [[Cydia Impactor]]"),
         F(WIKI + "Sa_gon.wiki", "Option to reinstall [[Cydia]] by holding 'jailbreak' button then tapping it again")],
        [V("IPA sideload", DEV, ipa_steps("Saïgon", button="jailbreak"))]),
    rec("jb-rootlessjb4", "rootlessJB4", "semi-untethered", A, "A7-A11 on iOS 12.0-12.4.8; rootless (no system-partition writes); pairs with the SailySandBoxed package manager IPA; binaries in /var/containers/Bundle/iosbinpack64.",
        [F(REPO + "BrandonPlank_rootlessJB4/README.md", "All A7-A11 devices"), F(REPO + "BrandonPlank_rootlessJB4/README.md", "iOS 12.0 - 12.4.8"),
         F(REPO + "BrandonPlank_rootlessJB4/README.md", "The SailySandBoxed.ipa should be installed as well as rootlessJB4.ipa")],
        [V("IPA sideload", DEV, ipa_steps("rootlessJB4", extra=["Also sideload SailySandBoxed.ipa (its package manager)"]))]),
    rec("jb-unc0ver-dark", "unc0ver dark", "semi-untethered", R, "Third-party reskin at dark.diatr.us; not an official unc0ver build. Use official unc0ver (archived 8.0.2).", [], []),
    # ------------------------------------------------ checkm8 / modern dev
    rec("jb-fugu", "Fugu", "semi-tethered", A, "Linus Henze's open-source checkm8 tool: A10/A10X on iOS 13.0-13.5.1, macOS. Run `Fugu iStrap` in DFU; may need several tries (re-enter DFU after 4 failures). Developer-oriented.",
        [F(REPO + "LinusHenze_Fugu/README.md", "Currently, the iPad Pro (2017, every size) and iPhone 7 are the only officially supported devices (on iOS 13 - 13.5.1)"),
         F(REPO + "LinusHenze_Fugu/README.md", "Fugu iStrap"), F(REPO + "LinusHenze_Fugu/README.md", "If it won't work after the 4th try, enter DFU mode again")],
        [V("macOS", MAC, [S(1, "Get Fugu ONLY from github.com/LinusHenze/Fugu (prebuilt release or build with Xcode + brew llvm binutils)", "computer"),
                          S(2, "Put the device in DFU mode", "device_user"),
                          S(3, "Run `Fugu iStrap` in Terminal; repeat if needed, re-entering DFU after the 4th failure", "computer"),
                          S(4, "Sileo, SSH and Substitute install automatically. Semi-tethered: repeat from step 2 after every reboot", "either")])]),
    rec("jb-fugu15", "Fugu15", "semi-untethered", R, "Developer jailbreak for arm64e iOS 15-15.4.1: requires Xcode 14.1, a DRM'd App Store IPA and a self-hosted HTTPS server, and has no tweak injection. Dopamine (its successor) is the user route.",
        [F(REPO + "pinauten_Fugu15/README.md", "Make sure you have Xcode ~~13/14~~ 14.1 installed"),
         F(WIKI + "Fugu15.wiki", "It does not support tweak injection")], []),
    rec("jb-kfund", "kfund", "semi-untethered", R, "Post-exploitation toolkit on kfd (iOS/iPadOS 16.0-16.6.1): resolution/supervise tweaks, not a jailbreak with a bootstrap.",
        [F(REPO + "wh1te4ever_kfund/README.md", "kfund (Post-Exploitation)"), F(REPO + "wh1te4ever_kfund/README.md", "iOS/iPadOS 16.0-16.6.1")], []),
    rec("jb-ayakurume", "ayakurume", "semi-tethered", R, "WIP developer-only iOS 15 checkm8 jailbreak; tested only on iPhone 6s 15.7.1 and driven by SSHRD_Script + manual bootstrap.",
        [F(REPO + "dora2-iOS_ayakurume/README.md", "WIP developer only iOS 15 jailbreak for checkm8 devices"),
         F(REPO + "dora2-iOS_ayakurume/README.md", "iPhone 6s (iPhone8,1/N71AP) 15.7.1")], []),
    rec("jb-bakera1n", "bakera1n", "semi-tethered", R, "Developer-only checkm8 jailbreak (iOS 15.0-17.2) built on checkra1n 0.1337.x; newer versions rootless-only. palera1n is the user-facing equivalent.",
        [F(WIKI + "Bakera1n.wiki", "This tool is only intended for use by developers"),
         F(WIKI + "Bakera1n.wiki", "the passcode must be disabled while in a jailbroken state")], []),
]

# ------------------------------------------------ restore routes (Legacy iOS Kit wiki usage pages)
LIK_ROUTE_STEPS = {
    "route-ota-downgrade-ota-downgrade": ("OTA Downgrade", [
        F(LIK + "OTA-Downgrade.md", "The three versions that are \"OTA signed\" are iOS 6.1.3, 8.4.1, and 10.3.3"),
        F(LIK + "Restore-A7-Device-to-iOS-10.3.3.md", "select Restore/Downgrade -> iOS 10.3.3")],
        [V("A7 to iOS 10.3.3", ["windows", "macos", "linux"], [S(1, "Connect the device to the PC/Mac", "device_user"), S(2, "Start Legacy iOS Kit: run restore.sh", "computer"),
                                                                 S(3, "Main menu: Restore/Downgrade -> iOS 10.3.3", "computer"),
                                                                 S(4, "Select your options when prompted and follow the instructions to put the device in pwnDFU", "device_user"),
                                                                 S(5, "Wait for the restore to finish; the device boots iOS 10.3.3", "either")]),
         V("32-bit to iOS 8.4.1 / 6.1.3", ["windows", "macos", "linux"], [S(1, "Plug in the device and put it in DFU mode (or kDFU from a jailbroken device, see the 32-bit restore route)", "device_user"),
                                                                           S(2, "Run restore.sh; Main menu: Restore/Downgrade -> iOS 8.4.1 or 6.1.3", "computer"),
                                                                           S(3, "Select options when prompted; follow the instructions to reach pwnDFU", "device_user"),
                                                                           S(4, "Wait for the restore to finish", "either")])]),
    "route-powdersn0w-powdersn0w": ("powdersn0w", [
        F(LIK + "powdersn0w.md", "To use the powdersn0w feature, iOS 7 SHSH blobs are generally required"),
        F(LIK + "powdersn0w.md", "Restoring back to iOS 5.1.1, 7.1.2, or any below iOS 9 requires performing the Clear NVRAM procedure"),
        F(LIK + "Restore-iPhone-4-and-older.md", "select Restore/Downgrade -> powdersn0w")],
        [V("Legacy iOS Kit", ["windows", "macos", "linux"], [S(1, "Have iOS 7 SHSH blobs for the device (not needed for iPad 1, iPod touch 3, iPhone 4)", "computer"),
                                                              S(2, "Connect the device; run restore.sh", "computer"),
                                                              S(3, "Main menu: Restore/Downgrade -> powdersn0w", "computer"),
                                                              S(4, "Select the Base IPSW, then the Target IPSW (the version you want)", "computer"),
                                                              S(5, "Select options when prompted and follow the instructions to reach kDFU/pwnDFU", "device_user"),
                                                              S(6, "After the restore: if the target is below iOS 9, run Useful Utilities -> Clear NVRAM so it boots", "computer")])]),
    "route-dra-v6-dra-v6": ("DRA v6", [
        F(LIK + "DRA-v6.md", "since iOS 6 is signed for the supported devices, no existing blobs are required"),
        F(LIK + "DRA-v6.md", "Restoring back to iOS 6.1.6 or any iOS below iOS 9 requires performing the Clear NVRAM procedure"),
        F(LIK + "DRA-v6.md", "If the restore hangs at `Waiting for NAND`, your device is not compatible")],
        [V("Legacy iOS Kit", ["windows", "macos", "linux"], [S(1, "Connect the device (iPad 2 except iPad2,4, iPhone 4S, iPod touch 4); run restore.sh", "computer"),
                                                              S(2, "Main menu: Restore/Downgrade -> pick the DRA v6 target version (the script saves the iOS 6 blobs itself)", "computer"),
                                                              S(3, "Select options when prompted and follow the instructions to reach kDFU/pwnDFU", "device_user"),
                                                              S(4, "iPhone 4S: if the restore hangs at 'Waiting for NAND', this unit can't use DRA v6", "either"),
                                                              S(5, "After the restore: below iOS 9, run Useful Utilities -> Clear NVRAM so it boots", "computer")])]),
    "route-tethered-32bit-restore-downgrade": ("Restore/Downgrade (32-bit, incl. Other (Tethered))", [
        F(LIK + "Restore-Downgrade.md", "This option is for tethered downgrades, meaning the device requires a computer in order to boot"),
        F(LIK + "Restore-Downgrade.md", "To boot up a tethered downgrade, go to: Main Menu -> Just Boot"),
        F(LIK + "Restore-32-bit-Device.md", "Search for \"OpenSSH\" and install it.")],
        [V("kDFU from a jailbroken device (iOS 9 and below)", ["windows", "macos", "linux"], [
            S(1, "On the device: open Cydia, let sources refresh, install OpenSSH", "device_user"), S(2, "Plug in and run restore.sh", "computer"),
            S(3, "Main menu: Restore/Downgrade -> your option/iOS version; download/select the IPSW(s)", "computer"),
            S(4, "Select Start Restore; choose options and follow the on-screen kDFU/pwnDFU instructions", "either"), S(5, "Wait for the restore to finish", "either")]),
         V("kDFU from a jailbroken device (iOS 10)", ["windows", "macos", "linux"], [
            S(1, "On the device: open Zebra, add https://lukezgd.github.io/repo/, install Dropbear", "device_user"), S(2, "Plug in and run restore.sh", "computer"),
            S(3, "Main menu: Restore/Downgrade -> your option/iOS version; download/select the IPSW(s); Start Restore", "computer"),
            S(4, "Follow the kDFU/pwnDFU instructions; wait for the restore", "either")]),
         V("DFU (not jailbroken)", ["windows", "macos", "linux"], [
            S(1, "Plug in the device and put it in DFU mode", "device_user"), S(2, "Run restore.sh; Main menu: Restore/Downgrade", "computer"),
            S(3, "Select options and follow the instructions to reach pwnDFU (A5 devices need kDFU or a checkm8-a5 Pi Pico)", "either"),
            S(4, "Tethered targets only: boot with Main Menu -> Just Boot every time", "either")])]),
    "route-blobs-32bit-saving-shsh-blobs": ("Saving SHSH blobs", [
        F(LIK + "Saving-onboard-SHSH-blobs-of-current-iOS-version.md", "Start the script and select Save SHSH Blobs -> Onboard Blobs"),
        F(LIK + "Saving-SHSH-blobs.md", "For 32-bit devices that have been jailbroken before, there may be saved SHSH blobs in Cydia servers")],
        [V("Onboard blobs of the current iOS", ["windows", "macos", "linux"], [
            S(1, "Run restore.sh; select Save SHSH Blobs -> Onboard Blobs", "computer"),
            S(2, "32-bit only: enter the build ID of the current iOS (e.g. 8.4.1 = 12H321)", "computer"),
            S(3, "Follow the instructions; store the saved .shsh in the hub's blob store keyed by ECID", "either")]),
         V("Blobs from Cydia's servers (32-bit, jailbroken before)", ["windows", "macos", "linux"], [
            S(1, "Run restore.sh; select Save SHSH Blobs -> Cydia Blobs", "computer"), S(2, "Store whatever it finds, keyed by ECID", "computer")])]),
    "route-a12a13-tethered-a12-a13-tethered": ("A12/A13 tethered", [
        F(LIK + "A12-A13-Tethered.md", "## Tethered Restore/Downgrade")],
        [V("Legacy iOS Kit + usbliter8 hardware", ["macos", "linux"], [
            S(1, "Read toolbox/recipes (route a12a13_tethered) and Legacy iOS Kit's A12-A13-Tethered wiki page for the supported devices/versions and the RP2350 board", "computer"),
            S(2, "Run restore.sh and pick the tethered A12/A13 restore; follow its board/DFU instructions", "either"),
            S(3, "After restore, boot with Legacy iOS Kit every time (tethered), then jailbreak per the matrix pick (Dopamine pwnerblu fork / Taurine 1.1.3 / Amethyst)", "either")])]),
}

ROUTE_RECIPES = []
for rid_, (name, facts, variants) in LIK_ROUTE_STEPS.items():
    ROUTE_RECIPES.append({"id": rid_, "kind": "restore", "route": name, "status": A,
                          "status_reason": "Steps from Legacy iOS Kit's own usage pages (the route page itself has no numbered list)",
                          "applies_to": {"scope": "route"}, "source": {"url": "https://github.com/LukeZGD/Legacy-iOS-Kit/wiki", "origin": "Legacy iOS Kit wiki"},
                          "requirements": [], "variants": variants, "notices": [], "facts": facts})

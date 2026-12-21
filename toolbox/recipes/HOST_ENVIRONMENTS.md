# Host environments per recipe

What the *computer* side needs for each recipe: OS and versions, iTunes version, runtimes, 32-bit/compat-mode quirks.
Extracted from the guide text (heuristic). `Verified` lines were checked by hand.
Sources: ios.cfw.guide @ b04b6ef7861b69994e4c356443bfd09cb9293e41 2026-12-20, Legacy iOS Kit wiki @ bc6f6cca78a6d0dda6b256135197d84cd54d519e 2026-12-14.

## 4039  `jb-4039`
- Status: research_only (SSH-only tethered jailbreak for iPhoneOS 1.1 on iPod touch; no app launching (1.1.1 SpringBoard patches don't work on 1.1). Distribution was a pastebin; no archived binary in the vault.)
- Source: None

## Absinthe  `jb-absinthe-installing-absinthe`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-absinthe
- Variant **default**: macos names: Catalina; macos versions: 10.12; windows versions: 8.1, XP; flags: needs_32bit_or_old_os, wine_unsupported, safari_on_device; steps: 2 computer / 3 at device / 3 either

## Ac1dSn0w  `jb-ac1dsn0w`
- Status: authored_from_doc (Pwn Dev Team macOS tool, tethered iOS 5.0/5.0.1 on iPad, iPhone 3GS, iPhone 4, iPod touch 4. Boots without an IPSW because it embeds Apple code, which led to DMCA pulls: no archived binary in the vault.)
- Source: None
- Variant **Mac OS X**: host: macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 1 either

## Amethyst  `jb-amethyst-installing-amethyst`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-amethyst
- Variant **default**: flags: sideloader, safari_on_device; steps: 1 computer / 11 at device / 6 either

## Antares  `jb-antares-installing-antares`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-antares
- Variant **macOS**: host: macos; steps: 0 computer / 0 at device / 3 either
- Variant **Linux**: host: linux; steps: 3 computer / 0 at device / 2 either
- Variant **Windows**: host: windows; steps: 2 computer / 1 at device / 8 either

## AppTapp Installer  `jb-apptapp-installer`
- Status: authored_from_doc (iPhone OS 1.0.0-1.0.2. The tool downloads the firmware, patches the restore ramdisk and kernelcache and uploads them; steps follow that flow.)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either
  - Requirement: iPhone (1st generation) or iPod touch on iPhone OS 1.0.0-1.0.2
  - Requirement: Windows XP-era or PPC/Intel Mac OS X 10.4 host

## Aquila  `jb-aquila-installing-aquila`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-aquila
- Variant **default**: host: macos/windows; flags: needs_32bit_or_old_os; steps: 0 computer / 0 at device / 2 either

## ayakurume  `jb-ayakurume`
- Status: research_only (WIP developer-only iOS 15 checkm8 jailbreak; tested only on iPhone 6s 15.7.1 and driven by SSHRD_Script + manual bootstrap.)
- Source: None

## backr00m  `jb-backr00m-installing-backr00m`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-backr00m
- Variant **default**: flags: sideloader; steps: 2 computer / 1 at device / 5 either

## bakera1n  `jb-bakera1n`
- Status: research_only (Developer-only checkm8 jailbreak (iOS 15.0-17.2) built on checkra1n 0.1337.x; newer versions rootless-only. palera1n is the user-facing equivalent.)
- Source: None

## Blackb0x  `jb-blackb0x-installing-blackb0x`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-blackb0x
- Variant **A1378, A1469**: macos names: Catalina; macos versions: 10.11; steps: 1 computer / 1 at device / 4 either
- Variant **A1427**: macos names: Catalina; macos versions: 10.11; steps: 1 computer / 2 at device / 5 either
  - Requirement: Intel-based Mac running macOS 10.11 or later.
  - Requirement: The latest version of [Blackb0x](https://github.com/NSSpiral/Blackb0x/releases/tag/0.6.2)
  - Requirement: A non-Siri enabled Apple TV aluminum remote:

## blackra1n  `jb-blackra1n`
- Status: authored_from_doc (geohot one-click for all devices on 3.1-3.1.2; tethered on new-bootrom devices. Press 'make it ra1n' again if it doesn't boot.)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either

## Breezy  `jb-breezy`
- Status: authored_from_doc (Mac counterpart to iBrickr for iPhone OS 1.0.x; needs the firmware file path for the jailbreak.)
- Source: None
- Variant **Mac OS X (PPC or Intel)**: host: macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either
  - Requirement: iPhone (1st generation) on iPhone OS 1.0.x
  - Requirement: Mac OS X 10.4-era (Breezy 1.1+ also runs on PPC)

## Carbon  `jb-carbon-using-carbon`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-carbon
- Variant **default**: flags: needs_32bit_or_old_os, safari_on_device; steps: 0 computer / 3 at device / 4 either

## checkra1n  `jb-checkra1n-odysseyra1n-linux`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-odysseyra1n/linux
- Variant **Linux**: host: linux; flags: needs_32bit_or_old_os, virtual_machine, linux_live_usb; steps: 3 computer / 6 at device / 8 either

## checkra1n  `jb-checkra1n-odysseyra1n-macos`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-odysseyra1n/macos
- Variant **macOS**: host: macos; steps: 3 computer / 6 at device / 10 either

## checkra1n  `jb-checkra1n-tv-linux`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-checkra1n-tv/linux
- Variant **Apple TV HD**: host: windows/linux; flags: virtual_machine, linux_live_usb; steps: 1 computer / 1 at device / 3 either
- Variant **Apple TV 4K (1st generation)**: host: windows/linux; flags: virtual_machine, linux_live_usb; steps: 1 computer / 1 at device / 4 either

## checkra1n  `jb-checkra1n-tv-macos`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-checkra1n-tv/macos
- Variant **Apple TV HD**: steps: 0 computer / 1 at device / 4 either
- Variant **Apple TV 4K (1st generation)**: steps: 1 computer / 1 at device / 5 either
  - Requirement: The latest release of [checkra1n](https://checkra.in)
  - Requirement: An Apple TV Siri remote (any generation)
  - Requirement: If you have an Apple TV 4K, you will also need two cables:
  - Requirement: A GoldenEye or Foxlink X892 cable
  - Requirement: An Alex DCSD cable
  - Requirement: It is recommended to purchase these from AliExpress for the best prices. Note that they typically take about a month to arrive.

## Chimera  `jb-chimera-installing-chimera`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-chimera
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, safari_on_device; steps: 1 computer / 20 at device / 9 either

## ChimeraTV  `jb-chimeratv-installing-chimeratv`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-chimeratv
- Variant **default**: flags: sideloader; steps: 2 computer / 2 at device / 6 either

## cinject  `jb-cinject`
- Status: authored_from_doc (iPhone Dev Team CLI that installs the Rocky Racoon untether on iOS 5.1.1 (for Windows users, since Absinthe was macOS-only at the time).)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 1 computer / 1 at device / 1 either

## Coalfire  `jb-coalfire`
- Status: authored_from_doc (iOS 11.1.2 (15B202) EXACTLY; sideload and leave the app running.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 4 at device / 0 either

## daibutsu  `jb-daibutsu-installing-daibutsu`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-daibutsu
- Variant **default**: flags: sideloader, safari_on_device; steps: 2 computer / 7 at device / 4 either

## Def1nit3lyN0tAJa1lbr3akTool  `jb-def1nit3lyn0taja1lbr3aktool-installing-notajb`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-notajb
- Variant **default**: flags: sideloader, trollstore; steps: 1 computer / 10 at device / 9 either
  - Requirement: The latest version of [PlumeImpactor](https://github.com/khcrysalis/PlumeImpactor/releases/latest)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win64) if on Windows.
  - Requirement: The latest version of [TrollInstallerX](https://github.com/alfiecg24/TrollInstallerX/releases/latest/download/TrollInstallerX.ipa)

## Dopamine  `jb-dopamine-installing-dopamine`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-dopamine
- Variant **iOS/iPadOS 16.7 to 16.7.16 / 17.0.1 to 18.7.1 / 26.0 to 26.0.1**: flags: sideloader, trollstore; steps: 1 computer / 16 at device / 7 either
- Variant **iOS/iPadOS 15.0 to 16.6.1 / 16.7 RC (20H18) / 17.0**: flags: sideloader, trollstore; steps: 1 computer / 30 at device / 13 either

## Dopamine  `jb-dopamine-installing-dopamine-trollstore`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-dopamine-trollstore
- Variant **TrollRestore (15.8.7 to 15.8.8 / 16.7 RC (20H18) / 17.0 / A8(X) 15.7.2 to 15.8.6, macOS/Windows)**: host: macos/windows; macos names: Sonoma; flags: needs_32bit_or_old_os, python3, trollstore; steps: 0 computer / 4 at device / 7 either
- Variant **TrollRestore (15.8.7 to 15.8.8 / 16.7 RC (20H18) / 17.0 / A8(X) 15.7.2 to 15.8.6, Linux)**: host: linux; flags: python3, trollstore; steps: 4 computer / 4 at device / 4 either
- Variant **TrollInstallerX (16.0 to 16.6.1 / A9(X) and later 15.7 to 15.8.6 / A9(X) to A11 15.5 to 15.6.1)**: flags: sideloader, trollstore; steps: 1 computer / 7 at device / 6 either
- Variant **TrollHelperOTA (15.0 to 15.4.1 / A12 and later 15.5 to 15.6.1)**: flags: trollstore, safari_on_device; steps: 0 computer / 6 at device / 1 either
- Variant **TrollInstallerMDC (A8(X) 15.5 to 15.7.1)**: flags: sideloader, trollstore; steps: 1 computer / 8 at device / 7 either
  - Requirement: The latest version of [python3](https://www.python.org/downloads)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win64) if on Windows.
  - Requirement: The latest version of [TrollRestore](https://github.com/JJTech0130/TrollRestore/releases) for your platform.
  - Requirement: For Windows, this will be `TrollRestore.exe`
  - Requirement: For Apple Silicon Macs, this will be `TrollRestore_macOS_arm64.zip`
  - Requirement: For Intel-based Macs, this will be `TrollRestore_macOS_amd64.zip`

## Dopamine (pwnerblu fork)  `jb-dopamine-pwnerblu-fork-a12-a13-tethered`
- Status: authored_from_doc
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/A12-A13-Tethered
- Variant **macOS/Linux (Legacy iOS Kit)**: host: macos/linux; flags: trollstore; steps: 3 computer / 2 at device / 1 either
  - Requirement: Device restored with Legacy iOS Kit's A12/A13 tethered restore; usbliter8 board; macOS or Linux

## doubleh3lix  `jb-doubleh3lix-using-doubleh3lix-ipa`
- Status: authored_from_doc (64-bit iOS 10.x (h3lix family by tihmstar); sideloaded IPA.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either

## doubleh3lix  `jb-doubleh3lix-using-tns`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-tns
- Variant **default**: flags: safari_on_device; steps: 0 computer / 5 at device / 3 either
  - Requirement: Note that the TotallyNotSpyware jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## Electra  `jb-electra-installing-electra`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-electra
- Variant **default**: flags: sideloader; steps: 1 computer / 16 at device / 4 either

## ElectraTV  `jb-electratv-installing-electratv`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-electratv
- Variant **default**: flags: sideloader; steps: 2 computer / 1 at device / 5 either

## EtasonATV  `jb-etasonatv-apple-tv-2-and-3`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Apple-TV-2-and-3
- Variant **default**: steps: 1 computer / 8 at device / 31 either

## etasonJB  `jb-etasonjb-installing-etasonjb`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-etasonjb
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, safari_on_device; steps: 2 computer / 7 at device / 4 either

## evasi0n  `jb-evasi0n-installing-evasi0n6`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-evasi0n6
- Variant **default**: host: macos/windows/linux; macos versions: 10.5; windows versions: XP; flags: needs_32bit_or_old_os, safari_on_device; steps: 1 computer / 4 at device / 5 either

## evasi0n7  `jb-evasi0n7-installing-evasi0n7`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-evasi0n7
- Variant **default**: host: windows; windows versions: 7; flags: needs_32bit_or_old_os, safari_on_device; steps: 2 computer / 4 at device / 3 either

## EverPwnage  `jb-everpwnage-installing-everpwnage`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-everpwnage
- Variant **default**: flags: needs_32bit_or_old_os, sideloader; steps: 2 computer / 4 at device / 3 either

## extra_recipe  `jb-extra-recipe`
- Status: authored_from_doc (extra_recipe+yaluX for iPhone 7/7 Plus on iOS 10.0-10.1.1 (IPA from qwertyoruiop's site).)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either

## Fugu  `jb-fugu`
- Status: authored_from_doc (Linus Henze's open-source checkm8 tool: A10/A10X on iOS 13.0-13.5.1, macOS. Run `Fugu iStrap` in DFU; may need several tries (re-enter DFU after 4 failures). Developer-oriented.)
- Source: None
- Variant **macOS**: host: macos; steps: 2 computer / 1 at device / 1 either

## Fugu14  `jb-fugu14-installing-unc0ver-fugu14`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-unc0ver-fugu14
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, trollstore; steps: 5 computer / 11 at device / 7 either

## Fugu15  `jb-fugu15`
- Status: research_only (Developer jailbreak for arm64e iOS 15-15.4.1: requires Xcode 14.1, a DRM'd App Store IPA and a self-hosted HTTPS server, and has no tweak injection. Dopamine (its successor) is the user route.)
- Source: None

## g0blin  `jb-g0blin`
- Status: authored_from_doc (64-bit A7-A9 on iOS 10.3.x; sideloaded IPA; superseded by doubleH3lix.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either

## g1lbertJB  `jb-g1lbertjb-installing-g1lbertjb`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-g1lbertJB
- Variant **default**: host: macos/windows; macos versions: 10.11; windows versions: 10; flags: needs_32bit_or_old_os, safari_on_device; steps: 1 computer / 4 at device / 3 either

## Geeksn0w  `jb-geeksn0w`
- Status: authored_from_doc (iPhone 4 only on iOS 7.1.x (limera1n, A4). Windows only; needs 32-bit Java (JDK) and .NET; does NOT need iTunes.)
- Source: None
- Variant **Windows**: host: windows; steps: 4 computer / 1 at device / 1 either

## greeng0blin  `jb-greeng0blin`
- Status: authored_from_doc (tvOS 10.2.2 (Apple TV 4/HD).)
- Source: None
- Variant **IPA sideload (tvOS)**: host: any; steps: 2 computer / 1 at device / 0 either

## greengr4ss  `jb-greengr4ss`
- Status: authored_from_doc (CLI for iPod touch 2G on 2.2.1, using 24kPwn + ARM7 Go via a specific DFU image, based on redsn0w Lite.)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 2 computer / 1 at device / 1 either

## greenpois0n  `jb-greenpois0n-installing-greenpois0n`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-greenpois0n
- Variant **macOS**: host: macos; macos names: Catalina; macos versions: 10.11; windows versions: XP; flags: needs_32bit_or_old_os, wine_unsupported; steps: 2 computer / 3 at device / 3 either
- Variant **Windows**: host: windows; macos names: Catalina; macos versions: 10.11; windows versions: 7, 8, Vista, XP; itunes versions: 10.7; flags: needs_32bit_or_old_os, wine_unsupported, itunes_uninstall_reinstall; steps: 4 computer / 4 at device / 6 either
  - Requirement: You will need a computer running macOS 10.11 or older or Windows XP - 8.1. Wine will not work.

## h3lix  `jb-h3lix-installing-h3lix`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-h3lix
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, safari_on_device; steps: 5 computer / 10 at device / 7 either
  - Requirement: Note that the h3lix jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## Home Depot  `jb-home-depot-installing-homedepot`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-homedepot
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, safari_on_device; steps: 6 computer / 10 at device / 8 either
  - Requirement: Note that the HomeDepot jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## iBrickr  `jb-ibrickr`
- Status: authored_from_doc (iPhone OS 1.0.x via Restore Mode; talks AFC and prompts 'Free your iPhone' if AFC2 isn't present.)
- Source: None
- Variant **Windows**: host: windows; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either
  - Requirement: iPhone (1st generation) on 1.0.x (iBrickr 0.9 also guides a 1.1.1 -> 1.0.2 downgrade)

## iDemocracy  `jb-idemocracy`
- Status: authored_from_doc (iPhone OS 1.1.1-1.1.4 Ramdisk Hack via iPHUC; installs Installer.app.)
- Source: None
- Variant **Windows or macOS**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either

## iJailbreak  `jb-ijailbreak`
- Status: authored_from_doc (Mac, iPhone/iPod touch 1st gen on 1.1.1-1.1.4; enables SSH through iPHUC.)
- Source: None
- Variant **Mac OS X**: host: macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either

## iLiberty+  `jb-iliberty`
- Status: authored_from_doc (Script-driven GUI for firmware 1.1.4 and earlier (iLibertyX on Mac); downloads payloads itself.)
- Source: None
- Variant **Windows (iLiberty+) or Mac OS X (iLibertyX)**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either

## iNdependence  `jb-independence`
- Status: authored_from_doc (Cocoa app for iPhone OS 1.x: jailbreak, activation, SSH, ringtones/apps.)
- Source: None
- Variant **Mac OS X**: host: macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 1 either

## iPlus  `jb-iplus`
- Status: authored_from_doc (Command-line jailbreak for the 8GB iPhone on 1.1.4 (later folded into iLiberty+, which is the GUI way to run it).)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 2 computer / 1 at device / 0 either

## JailbreakMe 2.0  `jb-jailbreakme-2-0-using-jailbreakme-star`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-jailbreakme-star
- Variant **default**: host: macos; macos names: Catalina; flags: safari_on_device; steps: 0 computer / 8 at device / 9 either

## JailbreakMe 3.0  `jb-jailbreakme-3-0-using-jailbreakme-saffron`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-jailbreakme-saffron
- Variant **default**: macos names: Catalina; flags: safari_on_device; steps: 0 computer / 5 at device / 2 either

## JailbreakMe 4.0  `jb-jailbreakme-4-0-using-jailbreakme-4-0`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-jailbreakme-4-0
- Variant **default**: host: device_only; flags: needs_32bit_or_old_os, safari_on_device; steps: 0 computer / 5 at device / 2 either

## JailbreakMe AppSnapp  `jb-jailbreakme-appsnapp`
- Status: authored_from_doc (Safari jailbreak for iPhone OS 1.1.1: a libTiff TIFF exploit that also installs Installer.app and patches the hole. Needs the archived page served to the device.)
- Source: None
- Variant **Safari on the device**: host: any; steps: 1 computer / 2 at device / 0 either

## JBMe  `jb-jbme`
- Status: research_only (qwertyoruiop's jbme.qwertyoruiop.com web front for yalu-era jailbreaks; no archived page or binary documented. Use yalu102/Meridian/h3lix for the same versions.)
- Source: None

## jelbrekTime  `jb-jelbrektime`
- Status: research_only (Proof-of-concept for early watchOS; no usable public jailbreak. Catalogued for completeness; the hub must not attempt it.)

## kfund  `jb-kfund`
- Status: research_only (Post-exploitation toolkit on kfd (iOS/iPadOS 16.0-16.6.1): resolution/supervise tweaks, not a jailbreak with a bootstrap.)
- Source: None

## kok3shi9  `jb-kok3shi9-installing-kok3shi9`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-kok3shi9
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, safari_on_device; steps: 1 computer / 11 at device / 9 either

## kok3shiX  `jb-kok3shix-installing-kok3shix`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-kok3shiX
- Variant **default**: flags: needs_32bit_or_old_os, sideloader; steps: 2 computer / 4 at device / 3 either
  - Requirement: Note that the kok3shiX jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## Legacy iOS Kit  `jb-legacy-ios-kit-jailbreaking-with-legacy-ios-kit`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Jailbreaking-with-Legacy-iOS-Kit
- Variant **default**: flags: needs_32bit_or_old_os; steps: 0 computer / 0 at device / 5 either

## Legacy iOS Kit (custom IPSW jailbreak)  `jb-legacy-ios-kit-custom-ipsw-jailbreak-touch4-ios7`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/touch4-ios7
- Variant **default**: steps: 2 computer / 2 at device / 9 either

## LiberiOS  `jb-liberios`
- Status: authored_from_doc (iOS 11.0-11.1.2, QiLin; 'dev' jailbreak: no Cydia, Levin's binaries in /jb; use /jb/makeMeAtHome.sh to set paths.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 4 at device / 0 either

## LiberTV  `jb-libertv-installing-libertv`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-libertv
- Variant **default**: flags: sideloader; steps: 2 computer / 1 at device / 5 either

## limera1n  `jb-limera1n-installing-limera1n`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-limera1n
- Variant **default**: macos names: Mojave; windows versions: 8; flags: needs_32bit_or_old_os, safari_on_device; steps: 1 computer / 4 at device / 7 either

## Lyncis  `jb-lyncis-using-lyncis`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-lyncis
- Variant **default**: flags: needs_32bit_or_old_os, safari_on_device; steps: 0 computer / 2 at device / 1 either

## mach_portal  `jb-mach-portal`
- Status: authored_from_doc (Ian Beer's mach_portal + yalu for iOS 10.1-10.1.1 (yalu beta IPA).)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either

## meowbrek2  `jb-meowbrek2-installing-meowbrek2`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-meowbrek2
- Variant **TrollHelperOTA (15.0 to 15.4.1)**: flags: trollstore, safari_on_device; steps: 0 computer / 5 at device / 1 either
- Variant **TrollInstallerMDC (15.5 to 15.7.1)**: flags: sideloader, trollstore; steps: 3 computer / 6 at device / 5 either
- Variant **TrollMisaka (15.7.2 to 15.8.3)**: flags: sideloader, trollstore, safari_on_device; steps: 2 computer / 12 at device / 9 either
  - Requirement: The Tips app installed to your device
  - Requirement: The latest version of [Sideloadly](https://sideloadly.io/)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win32) if on Windows
  - Requirement: The latest version of [TrollInstallerMDC](https://dhinakg.github.io/apps.html)
  - Requirement: The Tips app installed to your device
  - Requirement: The latest version of [AltServer](http://altstore.io/)

## Meridian  `jb-meridian-using-meridian-ipa`
- Status: authored_from_doc (All 64-bit iOS 10.0-10.3.3; IPA sideload or TotallyNotSpyware in Safari. If Cydia/bootstrap breaks, use LukeZGD's MeridianFix.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either
- Variant **Safari (TotallyNotSpyware)**: host: any; steps: 1 computer / 1 at device / 0 either

## Meridian  `jb-meridian-using-tns`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-tns
- Variant **default**: flags: safari_on_device; steps: 0 computer / 5 at device / 3 either
  - Requirement: Note that the TotallyNotSpyware jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## mineekJB  `jb-mineekjb`
- Status: authored_from_doc (iPad mini 2, iPad Air or iPhone 5s on iOS 10.3.3.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either

## nathanlr  `jb-nathanlr-installing-nathanlr`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-nathanlr
- Variant **TrollInstallerX (16.5.1 to 16.6.1)**: flags: sideloader, trollstore; steps: 1 computer / 7 at device / 6 either
- Variant **TrollRestore (16.7 RC (20H18)/17.0, macOS/Windows)**: host: macos/windows; macos names: Sonoma; flags: needs_32bit_or_old_os, python3, trollstore; steps: 0 computer / 4 at device / 7 either
- Variant **TrollRestore (16.7 RC (20H18)/17.0, Linux)**: host: linux; flags: python3, trollstore; steps: 4 computer / 4 at device / 4 either
  - Requirement: The latest version of [PlumeImpactor](https://github.com/khcrysalis/PlumeImpactor/releases/latest)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win64) if on Windows.
  - Requirement: The latest version of [TrollInstallerX](https://github.com/alfiecg24/TrollInstallerX/releases/latest/download/TrollInstallerX.ipa)
  - Requirement: The latest version of [python3](https://www.python.org/downloads)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win64) if on Windows.
  - Requirement: The latest version of [TrollRestore](https://github.com/JJTech0130/TrollRestore/releases) for your platform.

## Odyssey  `jb-odyssey-installing-odyssey`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-odyssey
- Variant **default**: flags: sideloader; steps: 1 computer / 14 at device / 8 either

## openpwnage  `jb-openpwnage-installing-openpwnage`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-openpwnage
- Variant **default**: flags: sideloader, safari_on_device; steps: 2 computer / 7 at device / 4 either
  - Requirement: Note that the openpwnage jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## opensn0w  `jb-opensn0w-apple-tv-2-and-3`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Apple-TV-2-and-3
- Variant **default**: steps: 1 computer / 8 at device / 31 either

## orangesn0w  `jb-orangesn0w`
- Status: authored_from_doc (iPhone 4 on iOS 7.1 beta 1 only.)
- Source: None
- Variant **Windows**: host: windows; steps: 3 computer / 1 at device / 0 either

## OverCl0ck  `jb-overcl0ck`
- Status: research_only (Proof-of-concept for early watchOS; no usable public jailbreak. Catalogued for completeness; the hub must not attempt it.)

## p0insettia  `jb-p0insettia`
- Status: authored_from_doc (iPhone 5 on iOS 10.3.4 via checkm8 (macOS 10.13+ Intel); semi-untethered reloader IPA after a first semi-tethered jailbreak. Package from https://dora2ios.github.io/repo.)
- Source: None
- Variant **macOS (Intel, 10.13+)**: host: macos; steps: 1 computer / 2 at device / 1 either

## p0laris  `jb-p0laris-installing-p0laris`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-p0laris
- Variant **default**: flags: sideloader, safari_on_device; steps: 1 computer / 9 at device / 5 either
  - Requirement: Note that the p0laris jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## p0sixspwn  `jb-p0sixspwn-installing-p0sixspwn`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-p0sixspwn
- Variant **macOS Sierra or older**: host: macos; macos names: Catalina, Sierra; macos versions: 10.12; windows versions: XP; flags: needs_32bit_or_old_os, wine_unsupported; steps: 2 computer / 0 at device / 3 either
- Variant **macOS High Sierra and newer**: host: macos; macos names: Catalina, High Sierra; macos versions: 10.12; windows versions: XP; flags: needs_32bit_or_old_os, wine_unsupported; steps: 4 computer / 0 at device / 3 either
- Variant **Windows**: host: macos/windows; macos names: Catalina; macos versions: 10.12; windows versions: 10, 7, 8, Vista, XP; itunes versions: 11.1.5; flags: needs_32bit_or_old_os, compat_mode, wine_unsupported, itunes_uninstall_reinstall; steps: 5 computer / 1 at device / 11 either
  - Requirement: You will need a computer running macOS 10.12 Sierra or older or Windows XP or newer. Wine will not work.
- Verified: The macOS app (p0sixspwn-v1.0.8-mac.zip) is a 32-bit Intel (Mach-O i386) binary only. It cannot run on macOS 10.15 Catalina or later, or on any Apple Silicon Mac. (binary inspected with `file` (toolbox/ipod-touch-4-ios6/p0sixspwn-v1.0.8-mac.zip))

## palera1n  `jb-palera1n-installing-palera1n`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-palera1n
- Variant **macOS**: host: macos; flags: linux_live_usb; steps: 3 computer / 2 at device / 1 either
- Variant **Linux**: host: linux; flags: virtual_machine, linux_live_usb; steps: 6 computer / 2 at device / 1 either
- Verified: macOS build (palera1n-macos-x86_64 v2.4) declares minimum macOS 10.8 (LC_VERSION_MIN_MACOSX): runs on Intel Macs from 10.8, including 10.12.6. (binary inspection of toolbox/releases/palera1n/palera1n-macos-x86_64)

## palera1n  `jb-palera1n-installing-palera1n-atv`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-palera1n-atv
- Variant **macOS**: host: macos; steps: 4 computer / 5 at device / 4 either
- Variant **Linux**: host: linux; flags: virtual_machine; steps: 7 computer / 5 at device / 4 either
- Variant **palen1x (Windows)**: host: windows; flags: virtual_machine, linux_live_usb; steps: 5 computer / 6 at device / 9 either
  - Requirement: An Apple TV Siri remote (any generation)
  - Requirement: If you have an Apple TV HD, you will need only a USB-C cable.
  - Requirement: If you have an Apple TV 4K, you will need these three cables:
  - Requirement: A GoldenEye or Foxlink X892 cable
  - Requirement: An Alex DCSD cable (needed to enter DFU mode; using a Lightning cable with the GoldenEye cable on its own won't work)
  - Requirement: A standard Lightning cable
- Verified: macOS build (palera1n-macos-x86_64 v2.4) declares minimum macOS 10.8 (LC_VERSION_MIN_MACOSX): runs on Intel Macs from 10.8, including 10.12.6. (binary inspection of toolbox/releases/palera1n/palera1n-macos-x86_64)

## Pangu  `jb-pangu-installing-pangu7`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-pangu7
- Variant **macOS**: host: macos/windows; macos versions: 10.14, 10.9; windows versions: XP; flags: needs_32bit_or_old_os, safari_on_device; steps: 1 computer / 6 at device / 6 either
- Variant **Windows**: host: macos/windows; macos versions: 10.14, 10.9; windows versions: XP; flags: needs_32bit_or_old_os, safari_on_device; steps: 0 computer / 12 at device / 10 either
  - Requirement: You will need a computer running Windows XP and newer or a Mac running Mac OS X 10.9 Mavericks to macOS 10.14 Mojave and the appropriate Pangu.

## Pangu8  `jb-pangu8`
- Status: authored_from_doc (All devices on iOS 8.0-8.1 except Apple TV; 1.1.0+ installs Cydia by default.)
- Source: None
- Variant **Windows or macOS**: host: windows/macos; steps: 3 computer / 1 at device / 0 either

## Pangu9  `jb-pangu9-installing-pangu9`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-pangu9
- Variant **default**: host: macos; macos versions: 10.14; flags: needs_32bit_or_old_os, safari_on_device; steps: 1 computer / 7 at device / 8 either
  - Requirement: You will need a Mac running macOS 10.14 Mojave or earlier in order to use pangu9.

## Pangu933  `jb-pangu933-installing-pangu933`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-pangu933
- Variant **default**: flags: sideloader, safari_on_device; steps: 1 computer / 11 at device / 8 either
  - Requirement: Note that the Pangu933 jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot, which luckily does not require the application to be installed. You will be instructed on how to do this.

## Patchstick  `jb-patchstick-installing-patchstick`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-patchstick
- Variant **default**: host: macos; macos names: Catalina; macos versions: 10.8; flags: needs_32bit_or_old_os; steps: 4 computer / 1 at device / 8 either
  - Requirement: A computer with at least one free USB-A port
  - Requirement: A USB-A flash drive with a capacity between 1GB and 64GB
  - Requirement: macOS 10.8 to 10.13

## Phœnix  `jb-ph-nix-installing-phoenix`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-phoenix
- Variant **default**: flags: sideloader, safari_on_device; steps: 1 computer / 9 at device / 5 either
  - Requirement: Note that the Phœnix jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## PPJailbreak  `jb-ppjailbreak`
- Status: authored_from_doc (iOS 8.0-8.4 all devices (not Apple TV/Watch); a later release repackages yalu for 10.0.1-10.2 (64-bit except iPhone 7).)
- Source: None
- Variant **Windows or macOS**: host: windows/macos; steps: 3 computer / 1 at device / 0 either

## purplera1n  `jb-purplera1n`
- Status: authored_from_doc (One-click for iPhone, 3GS, iPod touch 1/2 on iPhone OS 3.0 only (iBoot env var overflow). Tethered on 3GS.)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 1 either

## Pusher  `jb-pusher`
- Status: authored_from_doc (RiPDev macOS jailbreak for iPhone/iPhone 3G on 2.0.2-2.2.1.)
- Source: None
- Variant **Mac OS X**: host: macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 0 either

## PwnageTool  `jb-pwnagetool-installing-pwnagetool`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-pwnagetool
- Variant **default**: host: macos; macos names: Mavericks; flags: needs_32bit_or_old_os; steps: 2 computer / 2 at device / 14 either

## QuickFreedom  `jb-quickfreedom`
- Status: authored_from_doc (Windows (XP/Vista), iPod touch 2G on 2.2.1/3.0 via 24kpwn; 5-step process with DFU guide; installs Cydia/Icy/Installer.)
- Source: None
- Variant **Windows XP/Vista**: host: windows; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 2 either

## QuickPwn  `jb-quickpwn`
- Status: authored_from_doc (iPhone Dev Team tool for 2.0-2.2.1 (Windows, later Mac GUI); replaced by redsn0w.)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 0 either

## RageBreak  `jb-ragebreak`
- Status: authored_from_doc (iPhone 4 on iOS 7.0-7.0.5, Windows; deprecated by its author in favor of geeksn0w.)
- Source: None
- Variant **Windows**: host: windows; steps: 3 computer / 1 at device / 1 either

## redsn0w  `jb-redsn0w`
- Status: authored_unverified (No step-by-step guide exists anymore. Steps written from the tool's own flow; confirm on the first real run before the hub automates it.)
- Source: https://theapplewiki.com/wiki/Redsn0w
- Variant **macOS (Intel, 10.4.4 to 10.14)**: host: macos; macos versions: 10.4.4, 10.14; flags: needs_32bit_or_old_os; steps: 5 computer / 2 at device / 1 either
- Variant **Windows (XP or later)**: host: windows; windows versions: XP, 7, 10; steps: 5 computer / 2 at device / 1 either
  - Requirement: redsn0w 0.9.15b3; Windows XP or later, or Mac OS X 10.4.4+ on an Intel Mac below 10.15
- Verified: 32-bit Intel binary: will not run on macOS 10.15 Catalina or later. USB issues may occur on macOS 10.11+ and Windows 10+. (The Apple Wiki, Redsn0w page)
- Verified: On this project's hardware, Windows failed to catch an iPhone 3G in DFU where the MacBook Air (10.12.6) did. (observed, Dec 17-18 2026)

## redsn0w Lite  `jb-redsn0w-lite`
- Status: research_only (A payload, not a standalone tool: the Dev Team's ARM7 Go payload for iPod touch 2G 2.2.1, meant to be used inside a PwnageTool custom IPSW.)
- Source: None

## redTool  `jb-redtool`
- Status: authored_from_doc (Windows C# tool, iPod touch 2G (MB) on 2.2.1, untethered.)
- Source: None
- Variant **Windows**: host: windows; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 0 either

## rootlessJB4  `jb-rootlessjb4`
- Status: authored_from_doc (A7-A11 on iOS 12.0-12.4.8; rootless (no system-partition writes); pairs with the SailySandBoxed package manager IPA; binaries in /var/containers/Bundle/iosbinpack64.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 4 at device / 0 either

## Saïgon  `jb-sa-gon`
- Status: authored_from_doc (Select 64-bit devices on iOS 10.2.1; sideloaded IPA (v0rtex since beta 3). Hold 'jailbreak' then tap again to reinstall Cydia.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either

## Seas0nPass  `jb-seas0npass-apple-tv-2-and-3`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Apple-TV-2-and-3
- Variant **default**: steps: 1 computer / 8 at device / 31 either

## sn0wbreeze  `jb-sn0wbreeze`
- Status: authored_from_doc (Windows custom-IPSW builder (XPwn GUI). Restoring custom firmware needs iTunes BEFORE 11.1 (11.1+ rehashes the firmware).)
- Source: None
- Variant **Windows**: host: windows; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 1 either

## Socket  `jb-socket-installing-socket`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-socket
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, safari_on_device; steps: 1 computer / 9 at device / 5 either

## sockH3lix  `jb-sockh3lix-installing-sockh3lix`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-sockh3lix
- Variant **default**: flags: sideloader, safari_on_device; steps: 1 computer / 9 at device / 5 either
  - Requirement: Note that the sockH3lix jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## Soft Upgrade  `jb-soft-upgrade`
- Status: research_only (A method, not a tool: replacing system files from a jailbroken older firmware to 'upgrade' while staying jailbroken (used by the first 1.1.3 jailbreak, e.g. via iBrickr). Superseded by the Ramdisk Hack.)
- Source: None

## Spirit  `jb-spirit`
- Status: authored_from_doc (Userland jailbreak for iOS 3.1.2-3.2 (Mac/Windows/Linux); needs iTunes 9.0+ and an activated device. Windows c0000005 error: run in Windows 98 compatibility mode.)
- Source: None
- Variant **Windows, Mac OS X or Linux**: host: windows/macos/linux; flags: needs_32bit_or_old_os; steps: 4 computer / 1 at device / 1 either

## SpiritNET  `jb-spiritnet`
- Status: authored_from_doc (Spirit derivative that runs on modern Windows; same device/version scope as Spirit (3.1.2-3.2).)
- Source: None
- Variant **Windows 10/11**: host: windows; steps: 3 computer / 1 at device / 0 either

## TaiG  `jb-taig`
- Status: authored_from_doc (All devices on iOS 8.0-8.4 (no Apple TV/Watch). Its downloads are dead and the app contacts TaiG's servers, which are gone: likely unrunnable.)
- Source: None
- Variant **Windows or macOS**: host: windows/macos; steps: 3 computer / 1 at device / 0 either

## Taurine  `jb-taurine-installing-taurine`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-taurine
- Variant **TrollHelperOTA (A12 and later)**: flags: trollstore, safari_on_device; steps: 0 computer / 6 at device / 1 either
- Variant **TrollInstallerX (A11 and earlier)**: flags: sideloader, trollstore; steps: 1 computer / 5 at device / 6 either
  - Requirement: The latest version of [PlumeImpactor](https://github.com/khcrysalis/PlumeImpactor/releases/latest)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win64) if on Windows.
  - Requirement: The latest version of [TrollInstallerX](https://github.com/alfiecg24/TrollInstallerX/releases/latest/download/TrollInstallerX.ipa)

## Taurine 1.1.3  `jb-taurine-1-1-3-a12-a13-tethered`
- Status: authored_from_doc
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/A12-A13-Tethered
- Variant **macOS/Linux (Legacy iOS Kit)**: host: macos/linux; flags: trollstore; steps: 3 computer / 2 at device / 1 either
  - Requirement: Device restored with Legacy iOS Kit's A12/A13 tethered restore; usbliter8 board; macOS or Linux

## tetherbootX32  `jb-tetherbootx32`
- Status: research_only (dora2ios tethered-boot tool for 32-bit devices; no archived README or binary in this archive.)
- Source: None

## to.panga  `jb-to-panga`
- Status: research_only (Developer jailbreak for iOS 11; no user build or docs archived.)
- Source: None

## TotallyNotSpyware  `jb-totallynotspyware-using-tns`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/using-tns
- Variant **default**: flags: safari_on_device; steps: 0 computer / 5 at device / 3 either
  - Requirement: Note that the TotallyNotSpyware jailbreak is not “persistent” (meaning it does not remain installed after a reboot). You will need to re-run the exploit after every reboot. You will be instructed on how to do this.

## touchFree  `jb-touchfree`
- Status: authored_from_doc (First automated iPod touch jailbreak; used together with OktoPrep for 1.1.2.)
- Source: None
- Variant **Windows or Mac OS X**: host: windows/macos; flags: needs_32bit_or_old_os; steps: 1 computer / 1 at device / 1 either

## unc0ver  `jb-unc0ver-installing-unc0ver`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-unc0ver
- Variant **default**: flags: sideloader, trollstore; steps: 2 computer / 7 at device / 6 either

## unc0ver  `jb-unc0ver-installing-unc0ver-fugu14`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-unc0ver-fugu14
- Variant **default**: flags: needs_32bit_or_old_os, sideloader, trollstore; steps: 5 computer / 11 at device / 7 either

## unc0ver  `jb-unc0ver-installing-unc0ver-trollstore`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-unc0ver-trollstore
- Variant **TrollHelperOTA (A12 and later)**: flags: needs_32bit_or_old_os, trollstore, safari_on_device; steps: 0 computer / 6 at device / 1 either
- Variant **TrollInstallerX (A11 and earlier)**: flags: needs_32bit_or_old_os, sideloader, trollstore; steps: 1 computer / 5 at device / 6 either
  - Requirement: The latest version of [PlumeImpactor](https://github.com/khcrysalis/PlumeImpactor/releases/latest)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win64) if on Windows.
  - Requirement: The latest version of [TrollInstallerX](https://github.com/alfiecg24/TrollInstallerX/releases/latest/download/TrollInstallerX.ipa)

## unc0ver  `jb-unc0ver-installing-unc0ver-trollstore`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-unc0ver-trollstore
- Variant **TrollHelperOTA (A12 and later)**: flags: needs_32bit_or_old_os, trollstore, safari_on_device; steps: 0 computer / 6 at device / 1 either
- Variant **TrollInstallerX (A11 and earlier)**: flags: needs_32bit_or_old_os, sideloader, trollstore; steps: 1 computer / 5 at device / 6 either
  - Requirement: The latest version of [PlumeImpactor](https://github.com/khcrysalis/PlumeImpactor/releases/latest)
  - Requirement: The latest version of [iTunes](https://www.apple.com/itunes/download/win64) if on Windows.
  - Requirement: The latest version of [TrollInstallerX](https://github.com/alfiecg24/TrollInstallerX/releases/latest/download/TrollInstallerX.ipa)

## unc0ver dark  `jb-unc0ver-dark`
- Status: research_only (Third-party reskin at dark.diatr.us; not an official unc0ver build. Use official unc0ver (archived 8.0.2).)
- Source: None

## unc0verTV  `jb-unc0vertv-installing-unc0vertv`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-unc0vertv
- Variant **default**: flags: sideloader; steps: 2 computer / 2 at device / 6 either

## unofficialsn0w  `jb-unofficialsn0w`
- Status: authored_from_doc (Windows, iPod touch 2G 2.2.1: ARM7 Go via a patched DFU image, then restore a custom IPSW.)
- Source: None
- Variant **Windows**: host: windows; flags: needs_32bit_or_old_os; steps: 2 computer / 1 at device / 1 either

## Untetherizer  `jb-untetherizer`
- Status: authored_from_doc (macOS counterpart to QuickFreedom for iPod touch 2G (24kpwn), based on redsn0w Lite/ARM7 Go.)
- Source: None
- Variant **Mac OS X**: host: macos; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 0 either

## unthredeh4il  `jb-unthredeh4il-apple-tv-2-and-3`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Apple-TV-2-and-3
- Variant **default**: steps: 1 computer / 8 at device / 31 either

## unthredera1n  `jb-unthredera1n`
- Status: authored_from_doc (Untethered for iPod touch 3, iPhone 3GS and A4 (not Apple TV 2) on 4.3.4-4.3.5 and 5.0-5.1.1; Linux x86_64 and macOS. unthredeh4il extends it (incl. Apple TV 2).)
- Source: None
- Variant **Linux x86_64 or macOS**: host: macos/linux; steps: 3 computer / 1 at device / 0 either

## Whitera1n  `jb-whitera1n`
- Status: authored_from_doc (CLI for iPhone OS 1 Ramdisk Hack jailbreak, downgrade and dual-boot (1.1-1.1.5 on iPhone 4/8GB, iPod touch 8/16GB).)
- Source: None
- Variant **Windows**: host: windows; flags: needs_32bit_or_old_os; steps: 2 computer / 2 at device / 0 either

## WinPwn  `jb-winpwn`
- Status: authored_from_doc (Windows custom-IPSW builder (PwnageTool alternative) for 1.1.4 and 2.0-2.0.2; replaced by sn0wbreeze.)
- Source: None
- Variant **Windows**: host: windows; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 0 either

## wiNstaller  `jb-winstaller`
- Status: authored_from_doc (Windows one-click for iPhone OS 1.0.2: jailbreak/activate/install apps; needs iTunes 7.3.x or 7.4.x and .NET 2.0 (GUI).)
- Source: None
- Variant **Windows**: host: windows; flags: needs_32bit_or_old_os; steps: 4 computer / 1 at device / 0 either

## wtfis  `jb-wtfis-installing-wtfis`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-wtfis
- Variant **default**: flags: sideloader, safari_on_device; steps: 2 computer / 7 at device / 4 either

## XinaA15  `jb-xinaa15-installing-xinaa15`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/installing-xinaa15
- Variant **default**: flags: trollstore, safari_on_device; steps: 0 computer / 13 at device / 6 either

## Yalu  `jb-yalu`
- Status: authored_from_doc (yalu102: 64-bit (not iPhone 7) iOS 10.0-10.2 IPA; mach_portal/extra_recipe variants for 10.1-10.1.1 and iPhone 7.)
- Source: None
- Variant **IPA sideload**: host: any; steps: 2 computer / 3 at device / 0 either

## ZiPhone  `jb-ziphone`
- Status: authored_from_doc (Windows/Mac/Linux all-in-one for iPhone OS 1.x (jailbreak, activate, unlock).)
- Source: None
- Variant **Windows, Mac OS X or Linux**: host: windows/macos/linux; flags: needs_32bit_or_old_os; steps: 3 computer / 1 at device / 0 either

## a12a13_tethered  `route-a12a13-tethered-a12-a13-tethered`
- Status: authored_from_doc (Steps from Legacy iOS Kit's own usage pages (the route page itself has no numbered list))
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki
- Variant **Legacy iOS Kit + usbliter8 hardware**: host: macos/linux; steps: 1 computer / 0 at device / 2 either

## a12a13_tethered  `route-a12a13-tethered-usbliter8`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/usbliter8
- Variant **default**: steps: 1 computer / 4 at device / 5 either

## blobless_legacy  `route-blobless-legacy-restore-iphone-4-and-older`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-iPhone-4-and-older
- Variant **default**: flags: needs_32bit_or_old_os; steps: 1 computer / 3 at device / 8 either

## blobs_32bit  `route-blobs-32bit-restore-32-bit-device`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-32-bit-Device
- Variant **default**: host: macos; flags: needs_32bit_or_old_os; steps: 2 computer / 7 at device / 16 either

## blobs_32bit  `route-blobs-32bit-saving-shsh-blobs`
- Status: authored_from_doc (Steps from Legacy iOS Kit's own usage pages (the route page itself has no numbered list))
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki
- Variant **Onboard blobs of the current iOS**: host: windows/macos/linux; steps: 2 computer / 0 at device / 1 either
- Variant **Blobs from Cydia's servers (32-bit, jailbroken before)**: host: windows/macos/linux; steps: 2 computer / 0 at device / 0 either

## dra_v6  `route-dra-v6-dra-v6`
- Status: authored_from_doc (Steps from Legacy iOS Kit's own usage pages (the route page itself has no numbered list))
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki
- Variant **Legacy iOS Kit**: host: windows/macos/linux; steps: 3 computer / 1 at device / 1 either

## dra_v6  `route-dra-v6-restore-32-bit-device`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-32-bit-Device
- Variant **default**: host: macos; flags: needs_32bit_or_old_os; steps: 2 computer / 7 at device / 16 either

## futurerestore  `route-futurerestore-futurerestore`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/futurerestore
- Variant **default**: flags: trollstore; steps: 4 computer / 4 at device / 21 either
  - Requirement: Blobs saved for the version you want to restore to
  - Requirement: These blobs must be for **your** device only; you cannot use other people's blobs
  - Requirement: A jailbroken device **or** an A10-A11 device on 15.0-15.1.1

## futurerestore  `route-futurerestore-futurerestore`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/futurerestore
- Variant **default**: flags: needs_32bit_or_old_os; steps: 7 computer / 1 at device / 13 either
  - Requirement: A7/A8/A9/A10/A11 device (checkm8 arm64 devices)
  - Requirement: SHSH blobs for target iOS version
  - Requirement: IPSW file for target iOS version
  - Requirement: - There is also the option to set the nonce generator of your device manually. You will need to do this if you want to restore with the "Pwned Restore Option" disabled.

## ota_downgrade  `route-ota-downgrade-ota-downgrade`
- Status: authored_from_doc (Steps from Legacy iOS Kit's own usage pages (the route page itself has no numbered list))
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki
- Variant **A7 to iOS 10.3.3**: host: windows/macos/linux; steps: 2 computer / 2 at device / 1 either
- Variant **32-bit to iOS 8.4.1 / 6.1.3**: host: windows/macos/linux; steps: 1 computer / 2 at device / 1 either

## ota_downgrade  `route-ota-downgrade-restore-32-bit-device`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-32-bit-Device
- Variant **default**: host: macos; flags: needs_32bit_or_old_os; steps: 2 computer / 7 at device / 16 either

## ota_downgrade  `route-ota-downgrade-restore-a7-device-to-ios-10-3-3`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-A7-Device-to-iOS-10.3.3
- Variant **default**: host: macos; steps: 0 computer / 1 at device / 4 either

## powdersn0w  `route-powdersn0w-powdersn0w`
- Status: authored_from_doc (Steps from Legacy iOS Kit's own usage pages (the route page itself has no numbered list))
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki
- Variant **Legacy iOS Kit**: host: windows/macos/linux; steps: 5 computer / 1 at device / 0 either

## powdersn0w  `route-powdersn0w-restore-32-bit-device`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-32-bit-Device
- Variant **default**: host: macos; flags: needs_32bit_or_old_os; steps: 2 computer / 7 at device / 16 either

## powdersn0w  `route-powdersn0w-restore-iphone-4-and-older`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-iPhone-4-and-older
- Variant **default**: flags: needs_32bit_or_old_os; steps: 1 computer / 3 at device / 8 either

## signed_restore  `route-signed-restore-updating-blobless`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/updating-blobless
- Variant **default**: flags: needs_32bit_or_old_os; steps: 1 computer / 18 at device / 17 either
  - Requirement: A device you are able to jailbreak and install packages to
  - Requirement: Check Get Started if you are unsure
  - Requirement: A backup of your device through iCloud

## tethered_32bit  `route-tethered-32bit-checkm8-a5`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/checkm8-a5
- Variant **default**: steps: 1 computer / 4 at device / 4 either
  - Requirement: 1. You will need a "Micro USB 2 in 1 OTG Y cable", one that has the following ports:

## tethered_32bit  `route-tethered-32bit-restore-downgrade`
- Status: authored_from_doc (Steps from Legacy iOS Kit's own usage pages (the route page itself has no numbered list))
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki
- Variant **kDFU from a jailbroken device (iOS 9 and below)**: host: windows/macos/linux; steps: 2 computer / 1 at device / 2 either
- Variant **kDFU from a jailbroken device (iOS 10)**: host: windows/macos/linux; steps: 2 computer / 1 at device / 1 either
- Variant **DFU (not jailbroken)**: host: windows/macos/linux; steps: 1 computer / 1 at device / 2 either

## touch3_ipad1_ios6_7  `route-touch3-ipad1-ios6-7-touch3-ios6`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/touch3-ios6
- Variant **default**: steps: 2 computer / 1 at device / 5 either

## touch4_ios7  `route-touch4-ios7-touch4-ios7`
- Status: parsed_from_guide
- Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/touch4-ios7
- Variant **default**: steps: 2 computer / 2 at device / 9 either

## turdus_merula_blobs  `route-turdus-merula-blobs-turdusmerula-linux`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/turdusmerula-linux
- Variant **A9(X) devices**: flags: needs_32bit_or_old_os, virtual_machine; steps: 10 computer / 4 at device / 2 either
- Variant **A10(X) devices**: flags: needs_32bit_or_old_os, virtual_machine; steps: 9 computer / 2 at device / 2 either
  - Requirement: shsh2 blobs saved for the version you want to restore to
  - Requirement: These blobs must be for **your** device only; you cannot use other people's blobs
  - Requirement: If you are trying to restore to iPadOS 16.0 or later, you also need to have saved cryptex1 information for the version you want to restore to within your shsh2 blobs
  - Requirement: An A9(X) or A10(X) device

## turdus_merula_blobs  `route-turdus-merula-blobs-turdusmerula-macos`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/turdusmerula-macos
- Variant **A9(X) devices**: macos versions: 10.12; flags: needs_32bit_or_old_os; steps: 6 computer / 4 at device / 4 either
- Variant **A10(X) devices**: macos versions: 10.12; flags: needs_32bit_or_old_os; steps: 6 computer / 2 at device / 3 either
  - Requirement: shsh2 blobs saved for the version you want to restore to
  - Requirement: These blobs must be for **your** device only; you cannot use other people's blobs
  - Requirement: If you are trying to restore to iPadOS 16.0 or later, you also need to have saved cryptex1 information for the version you want to restore to within your shsh2 blobs
  - Requirement: An A9(X) or A10(X) device
  - Requirement: macOS 10.12 or later

## turdus_merula_tethered  `route-turdus-merula-tethered-turdusmerula-tethered-linux`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/turdusmerula-tethered-linux
- Variant **A9(X) devices**: host: windows/linux; macos versions: 10.12; flags: needs_32bit_or_old_os, virtual_machine; steps: 8 computer / 7 at device / 2 either
- Variant **A10(X) devices**: host: windows/linux; macos versions: 10.12; flags: needs_32bit_or_old_os, virtual_machine; steps: 7 computer / 3 at device / 2 either
  - Requirement: An A9(X) or A10(X) device
  - Requirement: macOS 10.12 or later

## turdus_merula_tethered  `route-turdus-merula-tethered-turdusmerula-tethered-macos`
- Status: parsed_from_guide
- Source: https://ios.cfw.guide/turdusmerula-tethered-macos
- Variant **A9(X) devices**: macos versions: 10.12; flags: needs_32bit_or_old_os; steps: 4 computer / 7 at device / 4 either
- Variant **A10(X) devices**: macos versions: 10.12; flags: needs_32bit_or_old_os; steps: 4 computer / 3 at device / 3 either
  - Requirement: An A9(X) or A10(X) device
  - Requirement: macOS 10.12 or later


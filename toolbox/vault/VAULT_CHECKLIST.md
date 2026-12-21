# Vault checklist

Every file the picked recipes need, for the hosts in use (Windows x64, Intel Mac on 10.12.6, x86_64 Linux live USB). IPSWs are not here: their Apple links are in `matrix/firmware_links.json`.

## Status after the 2026-12-20 vault run

- **In the repo (28 files, ~517 MB, SHA-256 verified end to end):** pwnerblu Dopamine, Aquila, Antares (Win/macOS/Linux), EverPwnage, wtfis, Taurine 1.1.7-3, unc0ver 5.2.0, palera1n Linux, palen1x ISO, Blackb0x, Legacy iOS Kit, TrollStore (all 4), TrollRestore (Win/macOS/Linux), futurerestore (Win/macOS).
- **Unblocked and in the repo (Defender folder exclusion added by Spencer, re-downloaded):** Dopamine 3.0.13 .ipa + .tipa (identical bytes), palera1n macOS x86_64 (min macOS 10.8), TrollInstallerX (both).
- **On the PC only:** Amethyst.ipa (116 MB, over GitHub's 100 MB limit): needs blob storage or Git LFS.

## Group 1: GitHub releases (17 tools, 714 MB) - downloadable from Spencer's PC now

| Tool | Release | Files | Size | Needed for |
|---|---|---|---|---|
| Dopamine 3.0.13 | opa334/Dopamine 3.0.13 | Dopamine.ipa, Dopamine.tipa | 110.8 MB | iPhone/iPad A8-A13+ iOS 15-18.7.1 / 26.0.1 |
| Dopamine pwnerblu fork | pwnerblu/Dopamine 3.0.12-fix | Dopamine.tipa | 55.4 MB | A12/A13 tethered restores iOS 15-16 |
| Amethyst | staturnzz/amethyst v1.1 | Amethyst.ipa | 115.9 MB | A7-A13 iOS 12-13 (1,776 picks) |
| Aquila | staturnzz/aquila 2.1.1 | aquila.exe, aquila_macos.zip | 40.0 MB | 32-bit iOS 4.3-7.0.6 |
| Antares | theiphoneos1project/Antares 1.0.0 | Antares_Windows_x64.zip, Antares_macOS_x64.zip, Antares_Linux_x64.zip | 85.0 MB | iPhone OS 1.x |
| EverPwnage | LukeZGD/EverPwnage v2.0.3 | EverPwnage-v2.0.3.ipa | 16.9 MB | 32-bit iOS 7.0-9.3.6 |
| wtfis | TheRealClarity/wtfis 1.0-b2 | wtfis-1.0-b2.ipa | 10.4 MB | 64-bit iOS 8.0-8.4.1 |
| Taurine | Odyssey-Team/Taurine 1.1.7-3 | Taurine.1.1.7-3.ipa | 32.2 MB | A9-A14 iOS 14 (Taurine 1.1.3 needed separately for A12/A13 tethered) |
| unc0ver (GitHub latest is old) | pwn20wndstuff/Undecimus v5.2.0 | unc0ver_5.2.0.ipa | 43.2 MB | iOS 11-13.5; newer unc0ver (Fugu14 route) is on unc0ver.dev |
| palera1n | palera1n/palera1n v2.4 | palera1n-macos-x86_64, palera1n-linux-x86_64 | 9.9 MB | A8-A11 + T2/Apple TV/HomePod checkm8 |
| palen1x live ISO | palera1n/palen1x v2.4 | palen1x-v2.4-x86_64.iso | 32.6 MB | Run palera1n from a Windows PC via live USB |
| Blackb0x | NSSpiral/Blackb0x 0.6.2 | Blackb0x.app.zip | 27.7 MB | Apple TV 2/3 |
| Legacy iOS Kit | LukeZGD/Legacy-iOS-Kit latest | Legacy-iOS-Kit_v26.12.32.zip | 14.9 MB | All 32-bit restores/jailbreaks; A12/A13 tethered |
| TrollStore | opa334/TrollStore 2.1.1 | TrollStore.tar, com.opa334.trollstorehelper_2.1.1_iphoneos-arm64.deb, com.opa334.trollstorehelper_2.1.1_iphoneos-arm.deb, PersistenceHelper_Embedded | 6.5 MB | Permanent installs iOS 14-16.6.1/17.0 |
| TrollInstallerX | alfiecg24/TrollInstallerX 1.0.3 | TrollInstallerX.ipa, TrollInstallerX-20D50.ipa | 34.0 MB | TrollStore install, iOS 15.5-16.6.1 |
| TrollRestore | JJTech0130/TrollRestore 1.0 | TrollRestore.exe, TrollRestore_macOS_amd64.zip, TrollRestore_Linux.zip | 71.9 MB | TrollStore install, 15.8.7-15.8.8 / 16.7 RC / 17.0 |
| futurerestore (standalone) | futurerestore/futurerestore 194 | futurerestore-v194-windows.zip, futurerestore-v194-macOS.tar.xz | 6.5 MB | Blob restores (Legacy iOS Kit ships its own newer fork) |

Over the ~60 MB toolbox guideline: Amethyst.ipa (116 MB). **Amethyst.ipa (116 MB) exceeds GitHub's 100 MB hard limit**: store it in blob storage (or Git LFS) and keep its SHA-256 in manifest.json.

## Group 2: web-hosted, IPA sites, or dead official sites - need the browser / archive mirrors

| Tool | Where | Kind | Note |
|---|---|---|---|
| Carbon | carbon.sep.lol | web page | Save the site for LAN hosting over HTTP (old Safari can't do modern HTTPS) |
| JailbreakMe 4.0 + EverUntether | lukezgd.github.io/jbme4/untethered.html | web page | Same: archive the page for LAN hosting |
| JailbreakMe 3.0 (Saffron) / 2.0 (Star) | jailbreakme.com (archive mirrors) | web page | 2.0 is broken on iOS 4 TLS from the public site |
| TotallyNotSpyware | totally-not.spyware.lol | web page | Archive for LAN hosting |
| Lyncis | staturnzz (web-based, 7.1.x) | web page | Find the current hosting; archive it |
| Socket | socket-jb.app | IPA | Sideloaded |
| kok3shi9 + untether package | kok3shidoll.web.app / kok3shidoll.github.io/kokeshi9 | IPA + Cydia repo |  |
| Electra / ElectraTV | coolstar.org/electra | IPA |  |
| unc0ver 8.x + Fugu14 / unc0verTV | unc0ver.dev | IPA | GitHub release is outdated (5.2.0) |
| Taurine 1.1.3 | github.com/Odyssey-Team/Taurine/releases/download/1.1.3/Taurine-1.1.3.ipa | IPA | A12/A13 tethered restores only |
| LiberTV | newosxbook.com/libertv | IPA | Apple TV |
| backr00m | nito.tv/downloads | IPA | Apple TV |
| checkra1n 0.12.4 | checkra.in | binary (macOS/Linux) | Mac/Linux only |
| odysseyn1x ISO | github.com/raspberryenvoie/odysseyn1x (moved) | live ISO | checkra1n from a Windows PC |
| p0sixspwn 1.0.8 Windows | ih8sn0w.com/p0sixspwn.html | exe | Mac build already archived; Windows build missing |
| Seas0nPass 0.9.8 | firecore.com | app | Apple TV 2 (Legacy iOS Kit can replace it) |
| EtasonATV | etasonatv.tihmstar.net | app | Apple TV (Legacy iOS Kit can replace it) |
| redsn0w 0.9.15b3 | iclarified / archive mirrors | app + exe | Official site gone |
| evasi0n 1.5.3 / evasi0n7 1.0.8 | archive mirrors (theapplewiki links) | app + exe | Official site gone |
| greenpois0n RC6, limera1n RC1b | web.archive.org / limera1n.com | app + exe | Official sites gone |
| Pangu 1.2.x (7.1) / Pangu9 1.3.2 | web.archive.org (en.9.pangu.io) | app + exe | Official site gone |
| PwnageTool 5.1.1 | archive mirrors | app | Mac only |
| Fugu14 | github.com/LinusHenze/Fugu14 (source; no release) | source | Practical route: unc0ver + Fugu14 guide (AltStore) |
| iTunes 11.1.5 (32 + 64-bit) | secure-appldnld.apple.com (links in recipes) | exe | p0sixspwn Windows route |
| Sideloadly | sideloadly.io | installer | IPA sideloading on Windows/macOS |
| Zadig | zadig.akeo.ie | exe | libusbK driver for Windows DFU tools |
| Rufus | rufus.ie | exe | Make Linux live USBs on Windows |

## Already archived in the toolbox

p0sixspwn 1.0.8 (macOS), p0sixspwn source, palera1n v2.4 source, pongoOS 2.6.3 source, ipwnder_lite source, libirecovery 1.4.0, ElleKit 1.1.3 source.

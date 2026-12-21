Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-iPhone-4-and-older
Commit: bc6f6cca78a6d0dda6b256135197d84cd54d519e

- The procedure will be depending on your usage, operating system, and iOS device. Make sure that your setup is supported by the script. See the README for details.
- **You do NOT need existing blobs to use this**.
- This page for the restoring (and jailbreaking) the following devices **without existing blobs**:
    - iPhone 3G/3GS/4/4S, iPad 1, iPod touch 2/3/4 - latest/lower iOS versions
    - iPhone 2G, iPod touch 1st gen - iOS 3.1.3
    - For restoring **with SHSH blobs**, go to: [Restore-32-bit-Device](Restore-32-bit-Device)
- iPhone 2G, 3G, and 3GS also have the option to [hacktivate](Hacktivation) for the custom IPSW
- The restore will ERASE ALL DATA on your iOS device. Backup your data before proceeding.
- Make sure to have at least 10 GB of free space on your PC/Mac.
- Do not rename the IPSW firmwares from their default names.
- If you are on an iOS version that is not the latest, I recommend [saving onboard blobs first](Saving-onboard-SHSH-blobs-of-current-iOS-version) before continuing.
- You NEED a working Home and Top/Power button to enter DFU mode when needed.
    - If your button/s are broken, you can use a DFU IPSW to force the device to DFU mode. This will also clear all device data, so backup data and SHSH blobs before proceeding.
    - To proceed using a DFU IPSW, run the script and go to: Restore/Downgrade -> DFU IPSW

---

Please select your operating system and iOS device.

<details>
<summary>iPhone 4 GSM and CDMA, iPad 1, iPod touch 3 - restore (and jailbreak) with powdersn0w</summary>

- For iPhone 4, it must be a GSM or CDMA model (iPhone3,1 or 3,3) to use powdersn0w on Legacy iOS Kit. iPhone3,2 is not supported.
1. Connect your iOS device to your PC/Mac.
1. Start the script by running `restore.sh`
1. When the main menu shows up, select Restore/Downgrade -> powdersn0w.
1. Select Base IPSW.
    - For the iPhone 4, download and select iOS 7.1.2 IPSW.
    - For the iPad 1 and touch 3, download and select iOS 5.1.1 IPSW.
1. Select Target IPSW. This will be the IPSW for the iOS version that you want to restore/downgrade to.
1. When prompted, [select your options](Restore-Downgrade) and follow the given instructions to put the device to kDFU/pwnDFU mode.
1. After the restore process, your device will be successfully downgraded/restored to your selected target version.
- If you are stuck at the boot logo after downgrading, see the "Clearing NVRAM" section of the ["Troubleshooting" wiki page](https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Troubleshooting#clearing-nvram) for more details.

</details>

<details>
<summary>All other devices - restore (and jailbreak) to latest/lower iOS version</summary>

- Note: The iOS versions you can restore to are limited depending on your device.
1. Plug in your device and place your device in DFU mode.
1. Start the script by running `restore.sh`
1. When the main menu shows up, select Restore/Downgrade -> Your preferred iOS version.
1. When prompted, [select your options](Restore-Downgrade) and follow the given instructions to put the device to pwnDFU mode.
1. After the restore process, your device will be successfully restored to your target iOS version.

</details>

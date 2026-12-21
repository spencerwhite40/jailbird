Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-32-bit-Device
Commit: bc6f6cca78a6d0dda6b256135197d84cd54d519e

- The procedure will be depending on your usage, operating system, and iOS device. Make sure that your setup is supported by the script. See the README for details.
- **You do NOT need blobs for iOS 8.4.1/6.1.3**, the script will get them for you.
- The restore will ERASE ALL DATA on your iOS device. Backup your data before proceeding.
- Make sure to have free space on your PC/Mac for the IPSW files.
- Do not rename the IPSW firmwares from their default names.
- If your device is not on the latest iOS version, I recommend [saving onboard blobs first](Saving-onboard-SHSH-blobs-of-current-iOS-version) before continuing.
- "A6(X)" refers to iPhone 5 and iPad 4.
- "A5(X)" refers to iPhone 4S, iPad 2, iPad 3, iPad mini 1, and iPod touch 5th gen.
- If the option has "jailbroken", [jailbreak your device first](Jailbreaking). If not, jailbreaking is not required.
- If the script always fails to detect your device, try rebooting your PC/Mac.

<details>
<summary>For devices jailbroken with Pangu</summary>

- For devices using Pangu and jailbroken method, you need to install the [latest untether](https://github.com/LukeZGD/Legacy-iOS-Kit-Keys/releases/tag/untether) for your iOS version first before continuing.

</details>

---

Please select your iOS device.

<details>
<summary>All devices, jailbroken on iOS 9 or lower</summary>

- Note: If you used EverPwnage to jailbreak, you may start from the 4th step since OpenSSH is pre-installed (unless you disabled it)

1. Open Cydia on your device, and wait for sources to refresh.
    - If refreshing takes too long, remove the ultrasn0w and ZodTTD repos, force close Cydia, then open Cydia again.
1. When it asks to upgrade, you can choose to not upgrade anything (Ignore), it is optional.
1. Search for "OpenSSH" and install it.
1. Plug in your device and start the script by running `restore.sh`
1. When the main menu shows up, select Restore/Downgrade.
1. Select your preferred option/iOS version.
1. Download/select the IPSW(s) needed to continue.
1. Select Start Restore.
1. When prompted, [select your options](Restore-Downgrade) and follow on-screen instructions to put the device to kDFU/pwnDFU mode.
1. After the restore process, your device should be successfully downgraded/restored to your selected target version.

</details>

<details>
<summary>A6(X) devices, jailbroken on iOS 10</summary>

- You need to jailbreak with [socket](https://github.com/staturnzz/socket) to follow these steps.
1. Open Zebra on your device, and wait for sources to refresh.
1. Add my repository: https://lukezgd.github.io/repo/
    - Go to Sources, then tap '+' at the top left.
1. Search and install "Dropbear" from my repo.
1. Plug in your device and start the script by running `restore.sh`
1. When the main menu shows up, select Restore/Downgrade.
1. Select your preferred option/iOS version.
1. Download/select the IPSW(s) needed to continue.
1. Select Start Restore.
1. When prompted, [select your options](Restore-Downgrade) and follow on-screen instructions to put the device to kDFU/pwnDFU mode.
1. After the restore process, your device should be successfully downgraded/restored to your selected target version.

</details>

<details>
<summary>A5(X) devices, not jailbroken</summary>

- It is highly recommended to [jailbreak your device](Jailbreaking) and follow the "jailbroken" steps instead of doing this. Only use this if you are unable to jailbreak at all for some reason.
- You need to have an Arduino and USB Host Shield or a Raspberry Pi Pico in order to use checkm8-a5. [Go to the "checkm8-a5" page for more details.](checkm8-a5)

</details>

<details>
<summary>Older devices and A6(X) devices, not jailbroken</summary>

- A6(X) devices: It is highly recommended to [jailbreak your device](Jailbreaking) and follow the "jailbroken" steps instead of doing this. Only use this if you are unable to jailbreak at all for some reason.
- You NEED a working Home and Top/Power button to enter DFU mode to follow this.
- If your button/s are broken and you are unable to jailbreak nor enter DFU mode, [see here](Restore-Downgrade) for details about "DFU IPSW"

1. Plug in your device and place your device in DFU mode.
1. Start the script by running `restore.sh`
1. When the main menu shows up, select Restore/Downgrade.
1. When prompted, [select your options](Restore-Downgrade) and follow the given instructions to put the device to pwnDFU mode.
    - If you are using Linux, it will likely fail a lot here for A6(X) devices. It is recommended to follow the jailbroken steps instead.
    - If you have a spare iOS device that is jailbroken, you can [use iPwnder Lite for iOS](Pwning-Using-Another-iOS-Device)
1. After the restore process, your device will be successfully downgraded/restored to your selected target version.
- If you are having trouble placing the device in pwnDFU mode, [proceed here for alternatives](Troubleshooting#dfu-advanced-menu-for-32-bit-devices).

</details>

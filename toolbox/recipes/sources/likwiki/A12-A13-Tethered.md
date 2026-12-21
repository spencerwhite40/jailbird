Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/A12-A13-Tethered
Commit: bc6f6cca78a6d0dda6b256135197d84cd54d519e

Legacy iOS Kit supports tethered downgrades and restores on A12/A13 devices compatible with [usbliter8](usbliter8). The `a12a13` module is heavily based on [surrealra1n](https://github.com/pwnerblu/surrealra1n). Credits to pwnerblu and all surrealra1n contributors for their work.

## Supported Devices

- iPhone XS, XR, 11, and SE 2020, including Pro and Max variants
- iPad mini 5
- iPad Air 3

## Supported Versions

- **A12:** iOS 14.0 beta 4 through iOS 16.6.1
- **A13:** iOS 13.4 through iOS 16.6.1

**Note:** Support for iOS 16.1 and newer has been added thanks to [libdmg-apfs](https://github.com/LukeZGD/libdmg-apfs) by [NSSpiral](https://github.com/NSSpiral/libdmg-apfs) (LukeZGD fork for fixes and build)

## Tethered Restore/Downgrade

This is a tethered restore/downgrade. You will need a PC/Mac and a usbliter8-compatible board to pwn the device and boot iOS after every reboot or power-off.

To boot the device, select **Just Boot** from the main menu, or run the following command, replacing `<ios build id>` with the target iOS build ID:

```
./restore.sh --just-boot --build-id=<ios build id>
```

For example, to boot iOS 16.0.3 (build `20A392`):

```
./restore.sh --just-boot --build-id=20A392
```

## TrollStore

TrollStore is the recommended way to install the jailbreak apps on iOS 14-16. The installation method depends on the target iOS version:

- **iOS 14 and 15:** Install TrollStore using the [TrollHelperOTA method](https://ios.cfw.guide/installing-trollstore-trollhelperota/).
- **iOS 16:** Use the **Install TrollStore** option in the Legacy iOS Kit main menu, which uses the TrollRestore method.

**iOS 13 does not support TrollStore.** Instead, sideload the jailbreak app. See the Sideload Method in the [Jailbreaking](Jailbreaking) wiki page.

## Jailbreaking

Use the following tools to jailbreak your device, depending on the iOS version:

- **iOS 15 and 16:** [pwnerblu's Dopamine fork](https://github.com/pwnerblu/Dopamine/releases/). Regular Dopamine builds are known to crash on these tethered restores, so use this fork instead.
- **iOS 14:** [Taurine](https://taurine.app/)
  - **Use [version 1.1.3](https://github.com/Odyssey-Team/Taurine/releases/download/1.1.3/Taurine-1.1.3.ipa) only.** It is the latest version known to work reliably with these tethered restores but only supports iOS 14.0-14.3.
  - If you encounter an `ERR_JAILBREAK` error, force-close Taurine and try jailbreaking again.
  - Do not use newer Taurine versions. Attempting to jailbreak again after an `ERR_JAILBREAK` error with a newer version can cause the process to hang at `waiting for amfidebilitate...`, leaving the jailbreak unusable.
- **iOS 13:** [Amethyst](https://github.com/staturnzz/Amethyst)

## Broken Device Features and Info

The following limitations are based on information from surrealra1n and may vary depending on the iOS version and device.

### iOS 13

- **SEP:** Partially incompatible.
- **Passcode and Touch/Face ID:** Cannot be configured because of BPR enforcement.
- **Home button:** The Haptic Home button will not work, and the AssistiveTouch Home button option will not appear.
- **iPhone 11 models:** Should be largely functional, with the exceptions of Ultra Wideband (UWB), Face ID, and passcode functionality.

### iOS 14 and 15

- **Passcode and Touch/Face ID:** Cannot be configured because of BPR enforcement.
- **Sideloading:** Installing apps outside of TrollStore may not work.
- **Other issues:** Additional features may be broken due to SEP incompatibility.

### iOS 16

- **Passcode and Touch/Face ID:** Cannot be configured because of BPR enforcement.
- **Haptic Home button:** Will not work.
- **Activation:** The device should activate normally. Restoring to iOS 13.x or iOS 14 beta 4 is not necessary.
- **Developer Mode:** Enabled automatically during the restore; manual activation is not required.

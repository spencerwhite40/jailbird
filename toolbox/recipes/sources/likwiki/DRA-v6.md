Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/DRA-v6
Commit: bc6f6cca78a6d0dda6b256135197d84cd54d519e

Similar to [powdersn0w](powdersn0w), DRA v6 refers to an exploit for iOS 6 allowing supported devices to restore and boot unsigned target iOS versions untethered. This is possible thanks to the work of [synackuk](https://github.com/synackuk) and [Pingzi610](https://github.com/Pingzi610/De-Rebus-Antiquis-v6) on [De-Rebus-Antiquis-v6](https://github.com/synackuk/De-Rebus-Antiquis-v6). iPad 2 cellular ramdisk is from [tuanemss](https://github.com/tuanemss/De-Rebus-Antiquis-v666/tree/main/payloadGenerator/targets/iPad2%2C2/10B329).

In Legacy iOS Kit, DRA v6 is utilized with automatic creation of the custom firmware with easy setup and usage.

To use the DRA v6 feature, iOS 6 SHSH blobs are required, but since iOS 6 is signed for the supported devices, no existing blobs are required and the script will automatically save them for you.

Restoring back to iOS 6.1.6 or any iOS below iOS 9 requires performing the Clear NVRAM procedure in order for the device to boot. This can be done through: **Useful Utilities -> Clear NVRAM**

While it is theoretically possible to use DRA v6 on all compatible devices, exploit ramdisks have not yet been implemented for all model and version combinations. See the support for the devices listed below.

## Requirements

- iPad 2 (all models except iPad2,4)
    - iPad 2 cellular support is experimental and may have very low success rates booting
- iPhone 4S
- iPod touch 4

Supported target versions range from the earliest iOS version supported by the device up to:

- iOS 6.1.5 for iPod touch 4
- iOS 9.3.5 for iPad 2 and iPhone 4S

## Note
- Like powdersn0w, iOS 4 on iPod touch 4 may not work on later-manufactured devices.
- iPhone 4S devices that are not compatible with iOS 6 cannot use DRA v6.
    - Attempting to do so will result in the device getting stuck in DFU mode. See [issue #1122](https://github.com/LukeZGD/Legacy-iOS-Kit/issues/1122) for reference.
    - You can check whether your device is affected by attempting to restore to iOS 6.1.3. If the restore hangs at `Waiting for NAND`, your device is not compatible.
- The issues above are caused by hardware revisions and cannot be fixed.
- There is an issue on some iPod touch 4 devices where the device does not boot after the restore. Not sure on what the cause or the fix is. [discussion #1109](https://github.com/LukeZGD/Legacy-iOS-Kit/discussions/1109)
- When restoring to some versions with DRA v6, there may be an issue with the low battery/battery charging images not showing up (black screen). [issue #1135](https://github.com/LukeZGD/Legacy-iOS-Kit/issues/1135) as of later updates this has been resolved
- See more related notes in the powdersn0w wiki page.

### Previous Issues Now Fixed
- iPhone 4S baseband issue: Restoring to iOS 5 could result in a broken baseband. This has now been fixed and no longer requires the `--disable-bbupdate` workaround.
- iPhone 4S boot issue: Some iPhone 4S models are compatible with iOS 6 but not iOS 5, resulting in a white screen during boot. New patchers have been added and are automatically applied to resolve this issue.

## Usage

For usage, go to [Restore-iPhone-4-and-older](Restore-iPhone-4-and-older) or [Restore 32-bit device](Restore-32-bit-device)

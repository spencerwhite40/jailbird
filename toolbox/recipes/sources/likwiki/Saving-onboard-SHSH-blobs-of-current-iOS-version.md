Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Saving-onboard-SHSH-blobs-of-current-iOS-version
Commit: bc6f6cca78a6d0dda6b256135197d84cd54d519e

Legacy iOS Kit can also be used to save onboard SHSH blobs of 32-bit and 64-bit iOS devices.

## Notes

- Supported iOS devices: All 32-bit devices, all checkm8 devices (A7/A8/A9/A10/A11), all jailbroken 64-bit devices
- Dumping blobs is supported for all iOS versions 3.0 and newer.
- For 64-bit devices that support it, better go to [SSH Ramdisk](SSH-Ramdisk) instead.
- The steps below might require the device to be in Normal mode, jailbroken, and with OpenSSH installed.
    - For iOS 16+ devices, you will also need the following for Cryptex: `libkrw0` 1.1.2, `libkrw0-tfp0` 1.1.2, `libx8a4-1`, `x8A4`
    - You may install these from my repo: https://lukezgd.github.io/x8a4
    - You may also install debs from here: https://github.com/Cryptiiiic/x8A4/releases

## Usage

1. Start the script and select Save SHSH Blobs -> Onboard Blobs
1. (32-bit devices only) Enter the build ID of your current iOS version (for example, 8.4.1 is `12H321`)
1. Follow the given instructions. If the process is successful, valid SHSH blobs of your current iOS version will be saved.

- If blob dumping fails for some reason, try using another USB port/cable/hub.

Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Saving-SHSH-blobs
Commit: bc6f6cca78a6d0dda6b256135197d84cd54d519e

Legacy iOS Kit can **save SHSH blobs** for all supported 32-bit and 64-bit iOS devices.

In iOS devices, Apple has control of what iOS versions are allowed to be restored to the devices. This is called **signing**, and this is what prevents devices from installing iOS devices lower than the latest version.

**SHSH blobs** are saved digital signatures that are used to restore iOS firmware to the devices even when Apple has stopped signing them.

There are two ways of saving SHSH blobs. The first one is to generate the blobs by replaying Apple's signature when the firmware was still signed. This can generally be done using sites/tools like [TSS Saver](https://tsssaver.1conan.com/) or [blobsaver](https://github.com/airsquared/blobsaver). However, for pretty much all iOS devices, only their latest versions are signed.

For 32-bit devices that have been jailbroken before, there may be saved SHSH blobs in Cydia servers. Back in the day, Cydia used to save SHSH blobs for jailbroken devices automatically. Legacy iOS Kit can check and save these SHSH blobs that may have been saved in the servers, allowing downgrades to lower iOS versions.

The second one is to save them locally from the device. The device must already have the iOS version that you want to save SHSH blobs for.

## Selection

- [Save SHSH blobs from Cydia servers](Save-SHSH-blobs-from-Cydia-servers)
- [Saving onboard SHSH blobs of current iOS version](Saving-onboard-SHSH-blobs-of-current-iOS-version)

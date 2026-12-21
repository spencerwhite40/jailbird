Source: https://github.com/LukeZGD/Legacy-iOS-Kit/wiki/Restore-A7-Device-to-iOS-10.3.3
Commit: bc6f6cca78a6d0dda6b256135197d84cd54d519e

- The procedure will be depending on your usage, operating system, and iOS device. Make sure that your setup is supported by the script. See the README for details.
- **You do NOT need blobs to use this**, the script will get them for you.
- The restore will ERASE ALL DATA on your iOS device. Backup your data before proceeding.
- Make sure to have at least 10 GB of free space on your PC/Mac.
- Do not rename the IPSW firmwares from their default names.

---

1. Connect your iOS device to your PC/Mac.
1. Start the script by running `restore.sh`
1. When the main menu shows up, select Restore/Downgrade -> iOS 10.3.3.
1. When prompted, [select your options](Restore-Downgrade) and follow the given instructions to put the device to pwnDFU mode.
    - If you are using Linux, it will likely fail a lot here.
    - If you have a spare iOS device that is jailbroken, you can [use iPwnder Lite for iOS](Pwning-Using-Another-iOS-Device)
1. After the restore process, your device will be successfully downgraded/restored to iOS 10.3.3.

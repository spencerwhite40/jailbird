# palera1n v2.0+ botches rootful fakefs reboot

Source: https://github.com/palera1n/palera1n/issues/462
State: closed · opened 2024-08-14T15:35:42Z by jim16127
Relevant rules: TWEAK-SCHEMES-IOS15

## Issue (jim16127)

iPhone 7 Plus
iOS 15.8.3
Passcode is Disabled
 I am very familiar with palera1n, the command-line, and how to use them!

In a nutshell certain tweaks that worked before now cause issues with the new "boot logic"
Specifically BioProtect mixed with the 'non-beta' palera1n releases prevents rebooting the fakefs. This error occurs...
com.apple.xpc.launchd[2024-08-13 22:19:58.192668 (system/com.apple.factory.NFQRCoded [741) <Error>: Missing executable detected. Job: 'com.apple.factory.NFQRCoded' Executable: '/Developer/usr/local/libexec/NFQRCoded'

Here is the reddit post i created going into greater detail.

https://www.reddit.com/r/jailbreak/comments/1es4ofb/palera1n_v20_nonbetas_botches_fakefs_rootful/

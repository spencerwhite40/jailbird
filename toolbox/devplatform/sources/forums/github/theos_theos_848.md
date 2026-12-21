# [Bug]: "ROOTLESS" target unsupported on "iphone"; "linux"; "macos" platforms when trying to build a .deb tweak.

Source: https://github.com/theos/theos/issues/848
State: closed · opened 2025-08-24T05:30:35Z by DavidTheDev556
Relevant rules: TWEAK-ROOTLESS

## Issue (DavidTheDev556)

### What are the steps to reproduce this issue?

1. cd into a project dir
2. Run "make"

### What happens?

Error pops up on all platforms saying "unsupported platform. Stop."

### What were you expecting to happen?

The tweak should have started to compile

### Paste any relevant logs, error output, etc.

```shell

```

### Additional context

I was trying to compile a tweak on GitHub from krevyn1x's CheckLC/CheckL0ck repo, a rootless checkl0ck clone. When trying to run make on iPhone and Linux, then macOS on a friend's computer, the same error pops up.

### What OS are you seeing the problem on?

iOS

### What OS version does it have installed?

iOS 16.7.11

### What toolchain and version are you using?

downloaded from the Big boss repository and installed using the command in the install guide

### Which SDK version are you using?

iOS 16.5 (prepackaged with Theo's)

### What OS is your client device running?

iOS

### What OS version does it have installed?

iOS 16.7.11

### Which device model is it?

iPhone X

### Which jailbreak is it using (if relevant)?

palera1n

## Pe13 (NONE) — 2025-08-24T12:57:27Z

That looks more like an error in the repo code than a theos bug. Try to replace the line in the Makefile `TARGET = rootless` with `TARGET := iphone:clang:latest:15.0`  

## DavidTheDev556 (NONE) — 2025-08-24T16:51:35Z

> That looks more like an error in the repo code than a theos bug. Try to replace the line in the Makefile `TARGET = rootless` with `TARGET := iphone:clang:latest:15.0`

Will try, thank you.

## DavidTheDev556 (NONE) — 2025-08-24T17:10:33Z

I have figured out compilation, but the tweak asks for SDK 14 when I have sdk 16.5. How do I build using the newer SDK?

## Pe13 (NONE) — 2025-08-24T22:04:06Z

From [theos reference](https://theos.dev/docs/variables):
>TARGET (str)
>- Required build configuration items
>- Format platform:compiler:sdk_version:deployment_version
>    - `clang` is the only supported compiler for Darwin targets

~So, if you have [iPhoneOS14.5.sdk](https://github.com/theos/sdks/tree/master/iPhoneOS14.5.sdk) in `$THEOS/sdks`, `TARGET := iphone:clang:14.5:15.0` should fix the problem.~

Looking at the repo and trying to guess what you did (please share more details about what you did next times, it'll be is easier to help you), I think that you can just change [this line](https://github.com/krevyn1x/CheckL0ck/blob/6613b43b353c4e7ba60dcf0bacf679210f7f511a/Checkl0ck/Makefile#L2) to `TARGET = iphone:clang:latest:16.0`

## DavidTheDev556 (NONE) — 2025-08-25T05:17:05Z

I have changed the TARGET to iphone:clang:16.5:15.0 and the compilations starts, but it aborts due to too many errors because of bad code. I have emailed the developer and opened an issue in the repo, but I have not gotten and don't expect to get a response anytime soon. It seems I may have to find another tweak for FaceID on A12 devices that is rootless.

# Support on-device clang, and restructure Darwin-arm target to allow multiple sdks and automatically pick the latest one if not directed to

Source: https://github.com/theos/theos/issues/67
State: closed · opened 2013-09-02T06:48:38Z by coolstar
Relevant rules: ARCH-ARMV6

## Issue (coolstar)

Wow that was a long title, anyways just replace makefiles/targets/Darwin-arm/native.mk with this: https://ghostbin.com/paste/5xzyo

Make sure you have my "iOS Toolchain" package from BigBoss, and with this it should work perfectly with the iOS 6.1 SDK (with the exception of ldid --- I'm looking at you, saurik). Feel free to make any modifications if necessary. 

P.S. I don't see a need to support both gcc and clang, as noone has been able to port llvm-gcc over /yet/. I myself get linker errors when porting it.


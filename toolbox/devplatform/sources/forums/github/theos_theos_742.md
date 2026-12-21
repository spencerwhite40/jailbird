# [Bug]: Can't compile tweaks after updating to macOS Sonoma + Xcode 15

Source: https://github.com/theos/theos/issues/742
State: closed · opened 2023-06-07T00:00:22Z by ItzNebbs
Relevant rules: TWEAK-ROOTLESS

## Issue (ItzNebbs)

### What are the steps to reproduce this issue?

1. Update to macOS Sonoma and/or Xcode 15
2. Run "make clean do" and error occurs when linking

### What happens?

(Note: I have just made different shell files for compiling for rootless/rootful, but the command run is "make clean do")



### What were you expecting to happen?

Compile as normal

### Paste any relevant logs, error output, etc.

```shell
nebbs@Nebbs-MacBook-Air Twister % ./rootful_install.sh
==> Cleaning…
> Making clean in preferences…
==> Cleaning…
==> Notice: Build may be slow as Theos isn’t using all available CPU cores on this computer. Consider upgrading GNU Make: https://theos.dev/docs/parallel-building
==> Warning: Building for iOS 9.0, but the current toolchain can’t produce arm64e binaries for iOS earlier than 14.0. More information: https://theos.dev/docs/arm64e-deployment
> Making all for tweak Twister…
==> Compiling helpers/TwisterAnimator.swift (arm64)…
<unknown>:0: remark: unable to perform implicit import of "_StringProcessing" module: no such module found
==> Generating Twister-Swift.h (arm64)…
<unknown>:0: remark: unable to perform implicit import of "_StringProcessing" module: no such module found
==> Preprocessing Tweak.xm…
==> Compiling Tweak.xm (arm64)…
==> Compiling helpers/CALayer+Twister.m (arm64)…
==> Compiling helpers/TWSLua.m (arm64)…
==> Linking tweak Twister (arm64)…
ld: warning: -multiply_defined is obsolete
ld: warning: ignoring duplicate library '-lc++'
ld: warning: search path '/Users/nebbs/theos/vendor/lib/iphone/rootful' not found
ld: error parsing '/Users/nebbs/theos/sdks/iPhoneOS15.0.sdk/System/Library/Frameworks/UIKit.framework/UIKit.tbd': tapi error: malformed file
/Users/nebbs/theos/sdks/iPhoneOS15.0.sdk/System/Library/Frameworks/UIKit.framework/UIKit.tbd:3:24: error: unknown platform
platform:              (null)
                       ^~~~~~

ld: error parsing '/Users/nebbs/theos/vendor/lib/CydiaSubstrate.framework/CydiaSubstrate.tbd': tapi error: malformed file
/Users/nebbs/theos/vendor/lib/CydiaSubstrate.framework/CydiaSubstrate.tbd:3:18: error: unknown platform
platform:        iphoneos
                 ^~~~~~~~

ld: error parsing '/Users/nebbs/theos/sdks/iPhoneOS15.0.sdk/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation.tbd': tapi error: malformed file
/Users/nebbs/theos/sdks/iPhoneOS15.0.sdk/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation.tbd:3:24: error: unknown platform
platform:              (null)
                       ^~~~~~

ld: error parsing '/Users/nebbs/theos/sdks/iPhoneOS15.0.sdk/System/Library/Frameworks/Foundation.framework/Foundation.tbd': tapi error: malformed file
/Users/nebbs/theos/sdks/iPhoneOS15.0.sdk/System/Library/Frameworks/Foundation.framework/Foundation.tbd:3:24: error: unknown platform
platform:              (null)
                       ^~~~~~

ld: parsing files failed
clang: error: linker command failed with exit code 1 (use -v to see invocation)
make[3]: *** [/Users/nebbs/Desktop/Jailbreaking/Tweaks/Twister/.theos/obj/arm64/Twister.dylib] Error 1
make[2]: *** [/Users/nebbs/Desktop/Jailbreaking/Tweaks/Twister/.theos/obj/arm64/Twister.dylib] Error 2
make[1]: *** [internal-library-all_] Error 2
make: *** [Twister.all.tweak.variables] Error 2
nebbs@Nebbs-MacBook-Air Twister %
```


### Additional context

_No response_

### What OS are you seeing the problem on?

macOS

### What OS version does it have installed?

14.0 Beta 1

### What toolchain and version are you using?

Xcode 15 Beta 1

### Which SDK version are you using?

15.0

### What OS is your client device running?

iOS

### What OS version does it have installed?

15.7.6

### Which device model is it?

iPhone 7 Plus

### Which jailbreak is it using (if relevant)?

palera1n rootful

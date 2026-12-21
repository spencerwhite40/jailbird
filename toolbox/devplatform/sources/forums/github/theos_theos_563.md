# Xcode 12 toolchain generated binary for arm64e is not compatible lower than iOS 14.

Source: https://github.com/theos/theos/issues/563
State: open · opened 2020-12-30T06:40:17Z by r-plus
Relevant rules: ARCH-32BIT-END, ARCH-ARM64E-ABI-SPLIT, ARCH-ARMV6, LANG-SWIFT-FLOOR, TOOL-HOST-MACOS, TWEAK-ROOTLESS

## Issue (r-plus)

What are the steps to reproduce this issue?
-------------------------------------------
1. build any binary (dylib, bundle etc) for arm64e by Xcode 12 with minimum deployment version lower than 14.0
2. check Mach-O header, segment and sections of generated binary by `otool -l`
3. This is summary of my tweak.

```
.theos/obj/debug/Sleipnizer.dylib (architecture arm64e):
Mach header
      magic cputype cpusubtype  caps    filetype ncmds sizeofcmds      flags
 0xfeedfacf 16777228          2  0x80           6    28       3896 0x00118085

...

Load command 10
       cmd LC_BUILD_VERSION
   cmdsize 32
  platform 2
       sdk n/a
     minos 14.0
    ntools 1
      tool 3
   version 609.0
```

In this result, caps means ABI version 0x80 (128) and `LC_BUILD_VERSION` cmd with `minos 14.0` is appear instead of `LC_VERSION_MIN_IPHONEOS`.

Below is result build by Xcode 11.7

```
.theos/obj/debug/Sleipnizer.dylib (architecture arm64e):
Mach header
      magic cputype cpusubtype  caps    filetype ncmds sizeofcmds      flags
 0xfeedfacf 16777228          2  0x00           6    26       3744 0x00118085

...

Load command 8
      cmd LC_VERSION_MIN_IPHONEOS
  cmdsize 16
  version 9.0
      sdk n/a
```

Additionally this is error log in linker phase when I build by Xcode 11 with static library built by Xcode 12.

```
ld: object file MRProgress/build/Release-iphoneos/libMRProgress.a(MRMessageInterceptor.o) was built with invalid arm64e ABI (128) file 'MRProgress/build/Release-iphoneos/libMRProgress.a'
```

What happens?
-------------
Could not load binary built by Xcode 12 in A12 and A13 devices.

I tested in
- A12 + iOS 12.0.1 (Chimera)
- A13 + iOS 13.5 (unc0ver)

I'm not sure about ABI version 0x00 binary (built by Xcode 11) will be executable in A12-13(also A14+) + iOS 14 environment (not yet jailbreakable).
If not executable, maybe we should separate package for iOS 14+ and lower than iOS 14 ...? (yes, this is not theos issue)

What were you expecting to happen?
----------------------------------
~We should make configurable option for build ABI version 0x00 binary or 0x80 binary with Xcode 12.~

- Support multiple toolchain for compile specified architecture.
- Automate creating same architecture combine able fat binary by patched `lipo`. (e.g. armv7/arm64/arm64e (0x00)/arm64e (0x80))
- [Maybe] Create same architecture combine able tool instead of patched `lipo` as theos project like `dm.pl` ... or hosting/maintaining patched version of `lipo` as theos project. This tool must support x86_64 and arm64 or written by on the fly scripting language like perl. Either way, theos should be configurable for using lipo tool (e.g. `_THEOS_TARGET_LIPO`)

Any logs, error output, etc?
----------------------------
nothing error when build.

Any other comments?
-------------------
nothing.

What versions of software are you using?
----------------------------------------
**Operating System:** …
macOS 10.15.4

**Toolchain Version:** …

Xcode 12.1 and 11.7

**SDK Version:** …

9.2 copied from Xcode 7.2

# Rootless (iphoneos-arm64) is not available

Source: https://github.com/theos/theos/issues/685
State: closed · opened 2023-01-02T04:17:56Z by tealbathingsuit
Relevant rules: TWEAK-ROOTLESS

## Issue (tealbathingsuit)

### What problem are you trying to solve?

As there is now a tweak injection platform for rootless jailbreaks, there is a lack of packages that officially support it (as far as I know, zero tweaks are currently hosted on a repo and packaged for rootless). This issue is mostly due to the lack of support in Theos, which is used by most tweak developers.

This will most likely be required for future jailbreaks.

### Describe the solution you’d like

Package tweaks for both `iphoneos-arm` and `iphoneos-arm64`, using the /var/jb prefix for installation. Also, the CydiaSubstrate framework linking should be prefixed. 

### Describe any alternatives you’ve considered

There is the Xina alternative, that many people know about. However, this is unstable and poorly hacked together. There doesn’t seem to be a way to do this cleanly without migrating to a new arch. 

### Documentation, Adoption, Migration Strategy

Ideally, this wouldn’t require much effort from developers, so adoption can be easy. 

## elihwyma (CONTRIBUTOR) — 2023-01-08T00:21:45Z

Resolved in https://github.com/theos/theos/pull/687

## kirb (MEMBER) — 2023-03-30T01:20:18Z

Implemented with #687 merge in 87dca79

## chloekorzh (NONE) — 2023-03-30T17:08:34Z

When will we be able compile a rootless package for a theos/orion tweak? as when I use "make clean package FINALPACKAGE=1 THEOS_PACKAGE_SCHEME=rootless" it doesn't create an iphoneos-arm64 deb?

## elihwyma (CONTRIBUTOR) — 2023-03-30T17:09:28Z

Just compile with ROOTLESS=1

## chloekorzh (NONE) — 2023-03-30T17:12:30Z

> Just compile with ROOTLESS=1

I just did that but the layout inside the deb is the same as normal?

## absidue (NONE) — 2023-03-30T17:20:18Z

@chloekorzh make sure you are using a very recent theos commit. Also the orion branch isn't updated yet.

## chloekorzh (NONE) — 2023-03-30T17:23:32Z

@absidue 

I am using the very recent theos commit, but my tweak is done with orion branch, so I'm guessing that's why it isn't working yet as you've said it hasn't been updated yet. So thank you for letting me know, I will have to wait until it's updated :)

## elihwyma (CONTRIBUTOR) — 2023-03-30T18:01:19Z

Paging @kabiroberai for this

## chloekorzh (NONE) — 2023-04-01T09:57:49Z

Any luck?

## ghost (NONE) — 2023-04-01T12:34:46Z

You could try using this for now: https://github.com/L1ghtmann/theos/tree/orion

(Make sure the vendor/lib and vendor/orion submodules are updated to use his forks as well.)

## chloekorzh (NONE) — 2023-04-10T12:46:47Z

well i found out we also need orion runtime updated for rootless too :(



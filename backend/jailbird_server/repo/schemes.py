"""Package schemes, from toolbox/devplatform (rules TWEAK-ROOTLESS, TWEAK-ROOTHIDE, TWEAK-SCHEMES-IOS15)
and The Apple Wiki's Rootless page (sources archived in toolbox/devplatform/sources):

  rootful  - Debian arch iphoneos-arm,   files at real paths (/Library/...). Every pre-iOS-15 jailbreak,
             plus palera1n fakefs-rootful on A8-A11 iOS 15+.
  rootless - Debian arch iphoneos-arm64, everything under /var/jb. iOS 15+ (Dopamine, palera1n default).
  roothide - Debian arch iphoneos-arm64e, jbroot-relative paths (written like rootful paths; dpkg on
             roothide resolves them under the randomized jbroot). Dopamine-roothide.

The arch names describe the filesystem scheme, not the CPU ("iphoneos-arm64e has nothing to do with
the arm64e CPU"). One repo carries all three; APT installs the one matching the device.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scheme:
    name: str
    arch: str
    prefix: str

    def path(self, p: str) -> str:
        p = "/" + p.lstrip("/")
        return (self.prefix + p) if self.prefix else p


ROOTFUL = Scheme("rootful", "iphoneos-arm", "")
ROOTLESS = Scheme("rootless", "iphoneos-arm64", "/var/jb")
ROOTHIDE = Scheme("roothide", "iphoneos-arm64e", "")
SCHEMES = {s.name: s for s in (ROOTFUL, ROOTLESS, ROOTHIDE)}
BY_ARCH = {s.arch: s for s in SCHEMES.values()}
ALL_ARCHS = [s.arch for s in SCHEMES.values()]

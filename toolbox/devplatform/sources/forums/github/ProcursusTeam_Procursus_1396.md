# libpython3.9.dylib uses _mkfifoat (Symbol not found)

Source: https://github.com/ProcursusTeam/Procursus/issues/1396
State: closed · opened 2023-05-03T09:36:52Z by anoane
Relevant rules: TWEAK-ROOTLESS

## Issue (anoane)

Installed:

libpython3.9_3.9.9-1_iphoneos-arm64.deb
python3.9_3.9.9-1_iphoneos-arm64.deb
python3_3.9.9-1_iphoneos-arm64.deb
python3-wcwidth_0.2.5_iphoneos-arm64.deb
python3-binwalk_2.3.3_all.deb
python3-pygments_2.11.2_all.deb
python3-unicorn_2.0.1.post1_iphoneos-arm64.deb
python3-libxml2_2.9.12_iphoneos-arm64.deb
python3-prompt-toolkit_3.0.25-1_all.deb
python3-pyaes_1.6.1_all.deb

From:

https://apt.procurs.us/pool/main/iphoneos-arm64-rootless/1900/python3/

Trying:

root# python -m ensurepip

dyld[8395]: Symbol not found: _mkfifoat
  Referenced from: /private/preboot/jb/usr/lib/libpython3.9.dylib
  Expected in: /usr/lib/libSystem.B.dylib
zsh: abort      python -m ensurepip

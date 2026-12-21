# [Bug]: Swift - error: unable to load standard library for target

Source: https://github.com/theos/theos/issues/778
State: open · opened 2023-11-08T20:20:48Z by Green-pep
Relevant rules: ARCH-ARM64E-ABI-SPLIT, LANG-SWIFT-FLOOR

## Issue (Green-pep)

### What are the steps to reproduce this issue?

Guys I have problem with make package I create swift project but when I try to compile it's giving me error Makefile:13

I think i am not installed an SDK for IOS or Mac I just follow the installation guide from the offical page.

### What happens?

Makefile:13 /aggregate.mk: No such file or directory make: *** No rule to make target '/aggregate.mk'.  Stop.
export THEOS=~/theos
export THEOS_MAKE_PATH=$THEOS/makefiles
this is add for ver in bashrc file. Can some one help please

### What were you expecting to happen?

I expected to make package to make .deb file for installing to iphone

### Paste any relevant logs, error output, etc.

_No response_

### Additional context

_No response_

### What OS are you seeing the problem on?

Linux/WSL

### What OS version does it have installed?

Ubuntu

### What toolchain and version are you using?

Ubuntu

### Which SDK version are you using?

I think i am not installed an SDK for IOS or Mac I just follow the installation guide from the offical page.

### What OS is your client device running?

iOS

### What OS version does it have installed?

15.7

### Which device model is it?

Iphone SE 2016 

### Which jailbreak is it using (if relevant)?

checkra1n

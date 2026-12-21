# [Bug]: Having trouble hooking up with iPhone SE2 CHIP A13 Bionic

Source: https://github.com/theos/theos/issues/854
State: closed · opened 2025-11-15T17:22:18Z by builuc1998
Relevant rules: ARCH-ARM64E-ABI-SPLIT

## Issue (builuc1998)

### What are the steps to reproduce this issue?

THEOS_DEVICE_IP = 192.168.110.27
THEOS_DEVICE_PORT = 22
THEOS_DEVICE_PASSWORD = alpine

TARGET := iphone:clang:latest:16.5
INSTALL_TARGET_PROCESSES = SpringBoard


include $(THEOS)/makefiles/common.mk

TWEAK_NAME = A12

A12_FILES = Tweak.xm
A12_CFLAGS = -fobjc-arc

include $(THEOS_MAKE_PATH)/tweak.mk



Package: com.yourcompany.a12
Name: A12
Version: 0.0.1
Architecture: iphoneos-arm64
Description: An awesome MobileSubstrate tweak!
Maintainer: tiz
Author: tiz
Section: Tweaks
Depends: mobilesubstrate (>= 0.9.5000)



#import <UIKit/UIKit.h>

%hook SBApplication

-(id)displayName {
    
    return @"Application";
    
}


%end


### What happens?

I tried it on iPhone 6s and it hooked normally, but the same code running on SE3 iOS 15.5 didn't work. On A13 chip, it didn't work, but on other chips, it still worked normally. I use Dopamin Rootless

### What were you expecting to happen?

Hook is not working. The names of the apps at home do not change. On the name of a device iphone 6s ios 15.5 it works but on se2 ios 15 it does not work

### Paste any relevant logs, error output, etc.

```shell

```

### Additional context

_No response_

### What OS are you seeing the problem on?

Linux/WSL

### What OS version does it have installed?

Ubuntu WSL Window 11 

### What toolchain and version are you using?

clang

### Which SDK version are you using?

iOS 14.5

### What OS is your client device running?

iOS

### What OS version does it have installed?

IOS 15.5

### Which device model is it?

IPhone SE 2

### Which jailbreak is it using (if relevant)?

dopamine rootless

## L1ghtmann (MEMBER) — 2025-12-02T05:53:17Z

Hi, unfortunately, compiling for newer chips (A12+) is currently limited to Darwin platforms. Please see [here](https://theos.dev/docs/arm64e-deployment) for more information. One solution, though non-ideal, is to install the `oldabi` package available in your jailbreak's package manager.

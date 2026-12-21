# [Bug]: Non-Apple clang doesn't have proper Module support and should be disabled

Source: https://github.com/theos/theos/issues/745
State: closed · opened 2023-07-04T02:53:27Z by Naville
Relevant rules: ARCH-ARM64E-ABI-SPLIT, TOOL-HOST-MACOS

## Issue (Naville)

### What are the steps to reproduce this issue?

1. Make a new project
2. Include UIKit header
3. Set the compiler to any non-apple one, like Swift 5.8.1 OSS Toolchain
4. make

### What happens?

```
make
==> Notice: Build may be slow as Theos isn’t using all available CPU cores on this computer. Consider upgrading GNU Make: https://theos.dev/docs/parallel-building
==> Warning: Building for iOS 13.0, but the current toolchain can’t produce arm64e binaries for iOS earlier than 14.0. More information: https://theos.dev/docs/arm64e-deployment
> Making all for tweak HikariTest…
==> Preprocessing Tweak.xm…
==> Compiling Tweak.xm (arm64)…
While building module 'UIKit' imported from Tweak.xm:1:
In file included from <module-includes>:2:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIKit.h:9:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIKitCore.h:33:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIAccessibility.h:15:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIAccessibilityAdditions.h:11:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIPickerView.h:11:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIView.h:17:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UITraitCollection.h:12:
/Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIDevice.h:100:39: error: no visible @interface for 'UIDevice' declares the selector 'respondsToSelector:'
    return ([[UIDevice currentDevice] respondsToSelector:@selector(userInterfaceIdiom)] ?
             ~~~~~~~~~~~~~~~~~~~~~~~~ ^~~~~~~~~~~~~~~~~~
While building module 'UIKit' imported from Tweak.xm:1:
In file included from <module-includes>:2:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIKit.h:9:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIKitCore.h:50:
/Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UICollectionViewController.h:19:59: error: declaration of 'UICollectionViewDelegate' must be imported from module 'UIKit.UICollectionView' before it is required
@interface UICollectionViewController : UIViewController <UICollectionViewDelegate, UICollectionViewDataSource>
                                                          ^
/Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UICollectionView.h:114:11: note: declaration here is not visible
@protocol UICollectionViewDelegate <UIScrollViewDelegate>
          ^
While building module 'UIKit' imported from Tweak.xm:1:
In file included from <module-includes>:2:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIKit.h:9:
In file included from /Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UIKitCore.h:50:
/Applications/Xcode.app/Contents/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS16.4.sdk/System/Library/Frameworks/UIKit.framework/Headers/UICollectionViewController.h:19:85: error: cannot find protocol declaration for 'UICollectionViewDataSource'; did you mean 'UICollectionViewDataSource'?
```

### What were you expecting to happen?

It compiles?

### Paste any relevant logs, error output, etc.

```shell
Makefile:

TOOLCHAIN_PATH = /Library/Developer/Toolchains/swift-5.8.1-RELEASE.xctoolchain/usr/bin
export TARGET_CC=$(TOOLCHAIN_PATH)/clang
export TARGET_CXX=$(TOOLCHAIN_PATH)/clang++
```


### Additional context

Apparently removing the entire module-enabling line in [here](https://github.com/theos/theos/blob/e045ac7959267f28bb15ec709a0d21cd504256e0/makefiles/targets/_common/darwin_tail.mk#L21) makes the compilation work again.

I'm using Xcode 14.3.1, which provides Swift 5.8.1, which in turn is the exact version of the OSS Swift Toolchain I was using

### What OS are you seeing the problem on?

macOS

### What OS version does it have installed?

macOS 13.4.1

### What toolchain and version are you using?

14.3.1

### Which SDK version are you using?

16.4?

### What OS is your client device running?

iOS

### What OS version does it have installed?

N/A

### Which device model is it?

N/A

### Which jailbreak is it using (if relevant)?

N/A

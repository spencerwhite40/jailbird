# [Bug]: Stage contains empty directories when building for rootless

Source: https://github.com/theos/theos/issues/774
State: closed · opened 2023-10-06T04:53:49Z by xybp888
Relevant rules: LANG-SWIFT-FLOOR, TWEAK-ROOTLESS

## Issue (xybp888)

### What are the steps to reproduce this issue?

`deb.mk`

### What happens?

```make
ifeq ($(THEOS_PACKAGE_SCHEME),rootless)
 	$(ECHO_NOTHING)mkdir -p "$(THEOS_STAGING_DIR)$(THEOS_PACKAGE_INSTALL_PREFIX)"$(ECHO_END)
 	$(ECHO_NOTHING)rsync -a "$(THEOS_STAGING_DIR)/" "$(THEOS_STAGING_DIR)$(THEOS_PACKAGE_INSTALL_PREFIX)" --exclude "DEBIAN" --exclude "$(THEOS_PACKAGE_INSTALL_PREFIX)" $(_THEOS_RSYNC_EXCLUDE_COMMANDLINE) --remove-source-files$(ECHO_END)
 # Delete everything except DEBIAN/ and THEOS_PACKAGE_INSTALL_PREFIX
 	$(ECHO_NOTHING)find "$(THEOS_STAGING_DIR)" -mindepth 1 ! -path "*/DEBIAN*" ! -path "*$(THEOS_PACKAGE_INSTALL_PREFIX)*" \( -type d -empty -o -type f \) -delete$(ECHO_END)
 endif
```

### What were you expecting to happen?

In rootless mode, this part will cause additional var empty directories to appear in the generated package. The path is: `/var/jb/var`

### Paste any relevant logs, error output, etc.

_No response_

### Additional context

_No response_

### What OS are you seeing the problem on?

macOS

### What OS version does it have installed?

macOS 14

### What toolchain and version are you using?

Xcode 15.0

### Which SDK version are you using?

iOS 15.0

### What OS is your client device running?

iOS

### What OS version does it have installed?

iOS 15.1.1

### Which device model is it?

iPhone13 Pro Max

### Which jailbreak is it using (if relevant)?

Dopamine

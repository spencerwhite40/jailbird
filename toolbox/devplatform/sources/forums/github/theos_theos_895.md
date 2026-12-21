# [Bug]:installation on rootless ios

Source: https://github.com/theos/theos/issues/895
State: open · opened 2026-12-05T13:08:03Z by trebrick
Relevant rules: TWEAK-ROOTLESS

## Issue (trebrick)

### What are the steps to reproduce this issue?

Run the update or install command on ios rootless. 
Then run make and it fails with bin/sh no such file error


### What happens?

Seems to be an issue with the rootless paths? Reverted to an older commit and it started working again. Google saying its the shell path? 
Sorry, new to all this 

### What were you expecting to happen?

Make package runs without error

### Paste any relevant logs, error output, etc.

```shell

```

### Additional context

_No response_

### What OS are you seeing the problem on?

iOS

### What OS version does it have installed?

iOS 16.5

### What toolchain and version are you using?

installer

### Which SDK version are you using?

iOS 16.5

### What OS is your client device running?

iOS

### What OS version does it have installed?

iOS 16.5

### Which device model is it?

IPhoneX

### Which jailbreak is it using (if relevant)?

Dopamine

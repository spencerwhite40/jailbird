# Use of undeclared identifier 'HBLogError' when trying to build using Xcode

Source: https://github.com/theos/theos/issues/141
State: closed · opened 2016-03-16T10:15:24Z by ilendemli
Relevant rules: TOOL-HOST-MACOS

## Issue (ilendemli)

## What are the steps to reproduce this issue?
1. Create a project using Xcode and iOSOpenDev
2. Write a small tweak
3. Try to build it for profiling
## What happens?

Can't compile because HBLogError can't be found
## What were you expecting to happen?

Well, the tweak to get compiled
## Any logs, error output, etc?

Use of undeclared identifier 'HBLogError'
## Any other comments?

nope
## What versions of software are you using?

OS X 10.11.3

The latest theos version (just downloaded it)

iOS 7.0 SDK


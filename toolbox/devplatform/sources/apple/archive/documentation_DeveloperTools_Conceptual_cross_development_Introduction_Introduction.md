Source: https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/cross_development/Introduction/Introduction.html

[Next](../Overview/overview.html)

[](../index.html)

# Introduction

**Important:** This document is no longer being updated. For the latest information about Apple SDKs, visit the [documentation website](https://developer.apple.com/documentation).

Xcode includes software development kits (SDKs) that enable you to create applications that run on specific versions of iOS or OS X—including versions different from the one you are developing on. This technology lets you build a single binary that takes advantage of new features when running on a system that supports them, and gracefully degrades when running on an older system. Some Apple frameworks automatically modify their behavior based on the SDK an application is built against for improved compatibility.

**Note:** This document does not explain how to develop code that runs on both iOS and OS X. Although Xcode enables you to switch platforms by simply choosing a different SDK, there are fundamental design differences between iOS and Mac apps. See Migrating from Cocoa for more information.

Read this document if you want your application to target a specific version or multiple versions of iOS or OS X.

## Organization of This Document

This document contains the following chapters:

  * [Overview of SDK-Based Development](../Overview/overview.html#//apple_ref/doc/uid/20002001-BABEBGCF) describes how SDK-based development works.

  * [Configuring a Project for SDK-Based Development](../Configuring/configuring.html#//apple_ref/doc/uid/10000163i-CH1-SW2) describes how to set up your project to use an SDK.

  * [Using SDK-Based Development](../Using/using.html#//apple_ref/doc/uid/20002000-SW6) explains how to use weakly linked classes, methods, and functions, how to weakly link an entire framework, how to compile conditionally for different SDKs, and how to find uses of deprecated APIs in your code.




[Next](../Overview/overview.html)

  


  


* * *

Copyright © 2010 Apple Inc. All Rights Reserved. [Terms of Use](http://www.apple.com/legal/internet-services/terms/site.html) | [Privacy Policy](http://www.apple.com/privacy/) | Updated: 2010-11-15

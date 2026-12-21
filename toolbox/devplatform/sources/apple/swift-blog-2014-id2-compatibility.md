Snapshot: https://web.archive.org/web/20140723043900/https://developer.apple.com/swift/blog/?id=2
Source: https://developer.apple.com/swift/blog/?id=2

# [Apple Developer](/)

  * [Technologies](/technologies/)
  * [Resources](/resources/)
  * [Programs](/programs/)
  * [Support](/support/)
  * [Member Center](/membercenter/)



Swift: A new programming language for iOS and OS X.

[Overview](/swift/)

[Blog](/swift/blog/)

[Resources](/swift/resources/)

  * Jul 11, 2014

## Compatibility

One of the most common questions we heard at WWDC was, “What is the compatibility story for Swift?”. This seems like a great first topic.

### App Compatibility

Simply put, if you write a Swift app today and submit it to the App Store this Fall when iOS 8 and OS X Yosemite are released, you can trust that your app will work well into the future. In fact, you can target back to OS X Mavericks or iOS 7 with that same app. This is possible because Xcode embeds a small Swift runtime library within your app’s bundle. Because the library is embedded, your app uses a consistent version of Swift that runs on past, present, and future OS releases.

### Binary Compatibility and Frameworks

While your app’s runtime compatibility is ensured, the Swift language itself will continue to evolve, and the binary interface will also change. To be safe, all components of your app should be built with the same version of Xcode and the Swift compiler to ensure that they work together.

This means that frameworks need to be managed carefully. For instance, if your project uses frameworks to share code with an embedded extension, you will want to build the frameworks, app, and extensions together. It would be dangerous to rely upon binary frameworks that use Swift — especially from third parties. As Swift changes, those frameworks will be incompatible with the rest of your app. When the binary interface stabilizes in a year or two, the Swift runtime will become part of the host OS and this limitation will no longer exist.

### Source Compatibility

Swift is ready to use today, in brand new apps or alongside your proven Objective-C code. We have big plans for the Swift language, including improvements to syntax, and powerful new features. And as Swift evolves, we will provide tools in Xcode to help you migrate your source code forward.

We can’t wait to see what you build!

[All Blog Posts](http://developer.apple.com/swift/blog/#article-2)



  1. [Developer](/)
  2. [Swift](/swift/)
  3. [Blog](/swift/blog/)
  4. Compatibility



Shop the [Apple Online Store](http://www.apple.com/store/) (1-800-MY-APPLE), visit an [Apple Retail Store](http://www.apple.com/retail/), or find a [reseller](http://www.apple.com/buy/locator/).

  * [News](/news/)
  * [Register](/register/)
  * [Report Bugs](/bug-reporting/)
  * [Contact Us](/contact/)



Copyright © 2014 Apple Inc. All rights reserved.

  * [Terms of Use](http://www.apple.com/legal/internet-services/terms/site.html)
  * [Privacy Policy](http://www.apple.com/privacy/)



  * [简体中文](/cn/ "Simplified Chinese")
  * [日本語](/jp/ "Japanese")
  * [한국어](/kr/ "Korean")

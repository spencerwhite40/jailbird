Source: https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity
Retrieved: 2026-12-21T04:18:50.370Z

# NSAppTransportSecurity

Availability: iOS 9.0+, iPadOS 9.0+, macOS 10.11+, visionOS 1.0+

A description of changes made to the default security for HTTP connections.

### Discussion

On Apple platforms, a networking feature called App Transport Security (ATS) improves privacy and data integrity for all apps and app extensions. ATS requires that all HTTP connections made with the [URL Loading System](https://developer.apple.com/documentation/foundation/url-loading-system)—typically using the [URLSession](https://developer.apple.com/documentation/foundation/urlsession) class—use HTTPS. It further imposes extended security checks that supplement the default server trust evaluation prescribed by the Transport Layer Security (TLS) protocol. ATS blocks connections that fail to meet minimum security specifications. For additional details, see [Preventing Insecure Network Connections](https://developer.apple.com/documentation/security/preventing-insecure-network-connections).

You can circumvent or augment these protections by adding the [NSAppTransportSecurity](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity) key to your app’s [Information Property List](https://developer.apple.com/documentation/bundleresources/information-property-list) file and providing an ATS configuration dictionary as the value. For example, you can:

- Allow insecure loads for web views while maintaining ATS protections elsewhere in your app using the [NSAllowsArbitraryLoadsInWebContent](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsallowsarbitraryloadsinwebcontent) key.
- Enable additional security features like Certificate Transparency using the [NSRequiresCertificateTransparency](https://developer.apple.com/documentation/bundleresources/information-property-list/nsrequirescertificatetransparency) key, or Certificate Pinning using the [NSPinnedDomains](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nspinneddomains) key.
- Reduce or remove security requirements for communication with particular servers using the [NSExceptionDomains](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsexceptiondomains) key.

> **Important:** Always look for ways to improve server security before adding ATS exceptions. Loosening ATS restrictions reduces the security of your app.

All keys in the ATS configuration dictionary are optional, with default values that are suitable for most apps. Keys that define global exceptions apply to all network connections made by your app, except connections to domains specified in the [NSExceptionDomains](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsexceptiondomains) sub-dictionary. That sub-dictionary allows you to separately manage settings for individual domains.

#### Versioning

ATS operates by default for apps linked against the iOS 9.0 or macOS 10.11 SDKs or later. When you link your app against an older SDK, ATS is disabled no matter which version of operating system your app runs on.

If you specify a value for any of the global exceptions besides [NSAllowsArbitraryLoads](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsallowsarbitraryloads), then the ATS behavior depends on the version of the OS on which your app runs:

This behavior enables you to manage differences between OS versions. You provide a coarse exception ([NSAllowsArbitraryLoads](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsallowsarbitraryloads)) for older versions, and a more targeted exception, like [NSAllowsArbitraryLoadsInWebContent](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity/nsallowsarbitraryloadsinwebcontent), for when it’s available.

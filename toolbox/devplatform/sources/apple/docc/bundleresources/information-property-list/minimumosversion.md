Source: https://developer.apple.com/documentation/bundleresources/information-property-list/minimumosversion
Retrieved: 2026-12-21T05:00:19.196Z

# MinimumOSVersion

Availability: iOS 3.0+, iPadOS 3.0+, tvOS 9.0+, visionOS 1.0+, watchOS 1.0+

The minimum version of the operating system required for the app to run in iOS, iPadOS, tvOS, and watchOS.

### Discussion

The App Store uses this key to indicate the OS releases on which your app can run.

Don’t specify `MinimumOSVersion` in the `Info.plist` file for apps built in Xcode. It uses the value of the Deployment Target in the General settings pane.

For macOS, see [LSMinimumSystemVersion](https://developer.apple.com/documentation/bundleresources/information-property-list/lsminimumsystemversion).

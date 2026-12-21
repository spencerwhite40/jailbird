# Apple framework availability (iOS / iPadOS)

Source: DocC metadata at https://developer.apple.com/tutorials/data/documentation/<framework>.json, retrieved 2026-12-21T04:22:22.678Z.
Rule: code that links a framework cannot run on an iOS older than its iOS 'introducedAt'. Deprecated-at is when Apple stopped recommending it, not when it stopped working.

| Framework | iOS introduced | iOS deprecated | Abstract |
|---|---|---|---|
| Accessibility | 14.0 |  | Make your apps accessible to everyone who uses Apple devices. |
| ActivityKit | 16.1 |  | Share live updates from your app as Live Activities that appear in the Dynamic Island and other highly visible locations. |
| Address Book | 2.0 |  | Access the centralized database for storing users’ contacts. |
| App Intents | 16.0 |  | Make content and actions discoverable by Apple Intelligence and support system experiences like Siri, Spotlight, Shortcuts, and widgets. |
| Apple CryptoKit | 13.0 |  | Perform cryptographic operations securely and efficiently. |
| ARKit | 11.0 |  | Integrate hardware sensing features to produce augmented reality apps and games. |
| Assets Library | 4.0 |  | Access the assets in a user’s media library. |
| Audio Toolbox | 2.0 |  | Record or play audio, convert formats, parse audio streams, and configure your audio session. |
| AVFoundation | 2.2 |  | Work with audiovisual assets, control device cameras, process audio, and configure system audio interactions. |
| Background Tasks | 13.0 |  | Support background processing in your app by wrapping your app’s most critical work in framework-provided tasks. |
| CallKit | 10.0 |  | Display the system-calling UI for your app’s VoIP services, and coordinate your calling services with other apps and the system. |
| CFNetwork | 2.0 |  | Access network services and handle changes in network configurations. Build on abstractions of network protocols to simplify tasks such as working with BSD sockets, administering HTTP and FTP servers, and managing Bonjour services. |
| CloudKit | 8.0 |  | Store structured app and user data in iCloud containers that all users of your app can share. |
| Combine | 13.0 |  | Customize handling of asynchronous events by combining event-processing operators. |
| Contacts | 9.0 |  | Access the user’s contacts, and format and localize contact information. |
| Core Animation | 2.0 |  | Render, compose, and animate visual elements. |
| Core Audio | 2.0 |  | Use the Core Audio framework to interact with device’s audio hardware. |
| Core Bluetooth | 5.0 |  | Communicate with Bluetooth low energy and BR/EDR (“Classic”) Devices. |
| Core Data | 3.0 |  | Persist or cache data on a single device, or sync data to multiple devices with CloudKit. |
| Core Foundation | 2.0 |  | Access low-level functions, primitive data types, and various collection types that are bridged seamlessly with the Foundation framework. |
| Core Graphics | 2.0 |  | Harness the power of Quartz technology to perform lightweight 2D rendering with high-fidelity output. Handle path-based drawing, antialiased rendering, gradients, images, color management, PDF documents, and more. |
| Core Image | 5.0 |  | Use built-in or custom filters to process still and video images. |
| Core Location | 2.0 |  | Obtain the geographic location and orientation of a device. |
| Core ML | 11.0 |  | Integrate machine learning models into your app. |
| Core Motion | 4.0 |  | Process accelerometer, gyroscope, pedometer, and environment-related events. |
| Core Telephony | 4.0 |  | Access information about a user’s cellular service provider, such as its unique identifier and whether the carrier allows VoIP. |
| Core Text | 3.2 |  | Create text layouts, optimize font handling, and access font metrics and glyph data. |
| Dispatch | 8.0 |  | Execute code concurrently on multicore hardware by submitting work to dispatch queues managed by the system. |
| EventKit | 4.0 |  | Create, view, and edit calendar and reminder events. |
| External Accessory | 3.0 |  | Communicate with accessories that connect to a device with the Apple Lightning connector, or with Bluetooth wireless technology. |
| Foundation | 2.0 |  | Access essential data types, collections, and operating-system services to define the base layer of functionality for your app. |
| GameKit | 3.0 |  | Enable players to interact with friends, compare leaderboard ranks, earn achievements, and participate in multiplayer games. |
| GLKit | 5.0 |  | Speed up OpenGL ES or OpenGL app development. Use math libraries, background texture loading, pre-created shader effects, and a standard view and view controller to implement your rendering loop. |
| HealthKit | 8.0 |  | Access and share health and fitness data while maintaining the user’s privacy and control. |
| HomeKit | 8.0 |  | Configure, control, and communicate with home automation accessories. |
| iAd | 4.0 |  | The Apple Search Ads iAd Attribution API is a legacy framework for attributing app data that originates from Apple Search Ads campaigns on iOS devices. |
| Image I/O | 4.0 |  | Read and write most image file formats, and access an image’s metadata. |
| JavaScriptCore | 16.0 |  | Evaluate JavaScript programs from within an app, and support JavaScript scripting of your app. |
| Local Authentication | 8.0 |  | Authenticate users biometrically or with a passphrase they already know. |
| MapKit | 3.0 |  | Display map or satellite imagery within your app, call out points of interest, and determine placemark information for map coordinates. |
| Media Player | 2.0 |  | Find and play songs, audio podcasts, audio books, and more from within your app. |
| Messages | 10.0 |  | Create app extensions that allow users to send text, stickers, media files, and interactive messages. |
| Metal | 8.0 |  | Render advanced 3D graphics and compute data in parallel with graphics processors. |
| Multipeer Connectivity | 7.0 |  | Support peer-to-peer connectivity and the discovery of nearby devices. |
| Natural Language | 12.0 |  | Analyze natural language text and deduce its language-specific metadata. |
| Network | 12.0 |  | Create network connections to send and receive data using transport and security protocols. |
| Objective-C Runtime | 2.0 |  | Gain low-level access to the Objective-C runtime and the Objective-C root types. |
| Observation | 17.0 |  | Make responsive apps that update the presentation when underlying data changes. |
| OpenGL ES | 2.0 | 12.0 | Create 3D and 2D graphics effects with this compact, efficient subset of OpenGL. |
| os | 8.0 |  | Coordinate the scheduling and synchronization of your app’s tasks, and log information to the console to diagnose issues. |
| PassKit (Apple Pay and Wallet) | 6.0 |  | Process Apple Pay payments in your app, and create and distribute passes for the Wallet app. |
| PhotoKit | 8.0 |  | Work with image and video assets that the Photos app manages, including those from iCloud Photos and Live Photos. |
| PushKit | 8.0 |  | Respond to push notifications related to your app’s complications, file providers, and VoIP services. |
| Safari Services | 7.0 |  | Enable web views and services in your app. |
| SceneKit | 8.0 | 26.0 | Create 3D games and add 3D content to apps using high-level scene descriptions, and easily add animations, physics simulation, particle effects, and realistic physically based rendering. |
| Security | 2.0 |  | Secure the data your app manages, and control access to your app. |
| Social | 6.0 |  | Post content to supported social networking services, using standard system interfaces. |
| Speech | 10.0 |  | Perform speech recognition on live or prerecorded audio, and receive transcriptions, alternative interpretations, and confidence levels of the results. |
| SpriteKit | 7.0 |  | Add high-performance 2D content with smooth animations to your app, or create a game with a high-level set of 2D game-based tools. |
| StoreKit | 3.0 |  | Support Apple In-App Purchases and interactions with the App Store. |
| Swift | 8.0 |  | Build apps using a powerful open language. |
| SwiftData | 17.0 |  | Write your model code declaratively to add managed persistence and efficient model fetching. |
| SwiftUI | 13.0 |  | Declare the user interface and behavior for your app on every platform. |
| System Configuration | 2.0 |  | Allow applications to access a device’s network configuration settings. Determine the reachability of the device, such as whether Wi-Fi or cell connectivity are active. |
| UIKit | 2.0 |  | Construct and manage a graphical, event-driven user interface for your iOS, iPadOS, or tvOS app. |
| Uniform Type Identifiers | 14.0 |  | Provide uniform type identifiers that describe file types for storage or transfer. |
| User Notifications | 10.0 |  | Push user-facing notifications to the user’s device from a server, or generate them locally from your app. |
| Vision | ? |  | Analyze image and video content in your app using computer vision algorithms for object detection, text recognition, and image segmentation. |
| WebKit | 16.0 |  | Integrate web content seamlessly into your app, and customize content interactions to meet your app’s needs. |
| WebKit JS | ? |  | Access and modify DOM elements within a webpage, including touch events and visual effects. |
| WidgetKit | 14.0 |  | Extend the reach of your app by creating widgets, watch complications, Live Activities, and controls. |
| XCTest | ? |  | Create and run unit tests, performance tests, and UI tests for your Xcode project. |

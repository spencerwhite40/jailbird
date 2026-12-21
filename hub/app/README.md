# ARK app (Hub v1 on-device UI)

Terminal-styled UIKit app, Objective-C with manual memory management and iOS 3-era APIs only (no blocks, ARC or
iOS 5+ calls), so one source tree compiles for every era its profiles allow. It's a thin client: everything goes
through the ARK Agent (`ark`), run by `arkhelper`, a setuid-root helper that accepts only an allow-list of agent
subcommands, never a shell string, and only executes root-owned files nobody else can write.

| Screen | What it does |
| --- | --- |
| device | name, backend, last check-in, current theme (from `ark status`) |
| actions | check in now, sync theme, activate ARK theme, respring, safe mode, pair / re-pair |
| console | output of the last command |

Theme activation writes the engines' own preference formats, verified from their source (see
`ARKThemeActivator.h`): WinterBoard and Anemone are turned on directly; SnowBoard's format isn't documented
anywhere archived, so the app tells the user to enable the theme once in Settings > SnowBoard.

## Building

| Target | How | Where |
| --- | --- | --- |
| arm64, iOS 7+ rootful; iOS 15+ rootless | `python3 hub/app/build_app.py --sdk <iPhoneOS SDK> --ldid ldid --clang clang --deb` | anywhere (clang + ld64.lld + ldid); CI builds these into the ark-repo artifact |
| armv7 (A4-A6, iOS 6-10), roothide | `make package` with the variables in `Makefile` | Theos with Apple ld64 (a Mac), roothide Theos for roothide |
| armv6 (iPhone 2G/3G, iPod 1-2) | Xcode 4.4.1 era toolchain (rule ARCH-ARMV6) | an old Mac; these devices use the `ark` command line meanwhile |

Pick ARCHS and the deployment target from the device's dev profile (`dev_platform` MCP tool). Publish with
`jailbird repo add <deb> --publish`.

**Not yet verified on a device:** the full UI, setuid behaviour under each jailbreak, uicache registration and
letterboxing on modern screens (no launch storyboard). The first real-device run per era goes in the recipe test log.

# Add C++ makefile flags support.

Source: https://github.com/theos/theos/issues/752
State: open · opened 2023-07-13T20:34:18Z by IlannM
Relevant rules: ARCH-32BIT-END, ARCH-ARM64E-ABI-SPLIT, LANG-SWIFT-FLOOR, TOOL-HOST-MACOS

## Issue (IlannM)

### What problem are you trying to solve?

Create an `iphone/application` project, add a C++ file with any C++17 feature and inside the Makfile set the `project_CXXFLAGS` or `CXXFLAGS` to `-std=c++17`.\
At the moment this causes no effect on the project, at all. And setting that to `CCFLAGS` causes `error: invalid argument '-std=c++17' not allowed with 'Objective-C'`.

### Describe the solution you’d like

Make the `project_CXXFLAGS` var properly apply to the project's C++ files.

### Describe any alternatives you’ve considered

Perhaps if theos shipped with a toolchain that contains a newer clang, instead of the current one which comes with clang-10 from a commit that dates back to october 2020. 

### Documentation, Adoption, Migration Strategy

_No response_

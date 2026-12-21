# Theos build for the slices build_app.py can't make off a Mac (see build_app.py):
#   armv7 (A4-A6 on iOS 6-10):  make package TARGET=iphone:clang:9.3:6.0 ARCHS=armv7        (Apple ld64 needed)
#   rootful arm64 + armv7:      make package TARGET=iphone:clang:14.5:7.0 ARCHS="armv7 arm64"
#   roothide (Dopamine-roothide): make package THEOS_PACKAGE_SCHEME=roothide   (roothide Theos fork: jbroot())
# Take ARCHS and the deployment target from the device's dev profile (MCP dev_platform / toolbox/devplatform).
# The resulting .deb goes into the ARK repo with: jailbird repo add <file.deb> --publish  (or MCP repo_upload).
TARGET ?= iphone:clang:latest:7.0
ARCHS ?= arm64
INSTALL_TARGET_PROCESSES = ARK

include $(THEOS)/makefiles/common.mk

APPLICATION_NAME = ARK
ARK_FILES = main.m ARKAppDelegate.m ARKRootViewController.m ARKPairViewController.m ARKThemeActivator.m
ARK_FRAMEWORKS = UIKit Foundation CoreGraphics
ARK_CFLAGS = -fno-objc-arc -Wno-deprecated-declarations -Wno-enum-conversion
ARK_CODESIGN_FLAGS = -Sapp.entitlements
ARK_RESOURCE_DIRS = Resources

TOOL_NAME = arkhelper
arkhelper_FILES = arkhelper/arkhelper.c
arkhelper_INSTALL_PATH = /usr/libexec
arkhelper_CODESIGN_FLAGS = -Shelper.entitlements
ifeq ($(THEOS_PACKAGE_SCHEME),rootless)
arkhelper_CFLAGS += -DROOTLESS
endif
ifeq ($(THEOS_PACKAGE_SCHEME),roothide)
arkhelper_CFLAGS += -DROOTHIDE
endif

include $(THEOS_MAKE_PATH)/application.mk
include $(THEOS_MAKE_PATH)/tool.mk

after-stage::
	chmod 4755 $(THEOS_STAGING_DIR)$(THEOS_PACKAGE_INSTALL_PREFIX)/usr/libexec/arkhelper

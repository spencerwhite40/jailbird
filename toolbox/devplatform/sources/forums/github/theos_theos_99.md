# theos setup

Source: https://github.com/theos/theos/issues/99
State: closed · opened 2014-07-16T05:27:04Z by albfan
Relevant rules: ARCH-ARMV6

## Issue (albfan)

After clone project and download sdk, no luck with a hello world project. 

I have follow this guides
1. http://iphonedevwiki.net/index.php/Theos/Getting_Started#On_Mac_OS_X_or_Linux
2. http://ioscheaters.com/topic/767-tut-set-up-theos-with-sdk-61-on-linuxupdated/

Hope solving this issue helps others to setup theos on linux. Maybe a wiki could be helpful for setup

```
$ $THEOS/bin/nic.pl
```

choose iphone/application named autocameraroll

Debug make shows this:

```
$ make -n
[ -d "/home/alberto/bin/theos/sdks/iPhoneOS7.1.sdk" ] || { echo "Your current SYSROOT, \"/home/alberto/bin/theos/sdks/iPhoneOS7.1.sdk\", appears to be missing."; exit 1; }
\
abs_build_dir=.; \
if [ "" != "" ]; then \
  echo Making all in subprojects of application autocameraroll...; \
  for d in ; do \
    d="${d%:*}"; \
    if [ "${abs_build_dir}" = "." ]; then \
      lbuilddir="."; \
    else \
      lbuilddir="${abs_build_dir}/$d"; \
    fi; \
    if make -C $d -f Makefile --no-print-directory --no-keep-going all \
        THEOS_BUILD_DIR="$lbuilddir" \
       ; then\
       :; \
    else exit $?; \
    fi; \
  done; \
 fi; \
echo Making all for application autocameraroll...; \
make -f Makefile --no-print-directory --no-keep-going \
    internal-application-all \
    _THEOS_CURRENT_TYPE="application" \
    THEOS_CURRENT_INSTANCE="autocameraroll" \
    _THEOS_CURRENT_OPERATION="all" \
    THEOS_BUILD_DIR="."
Making all for application autocameraroll...
:
(mkdir -p "obj/autocameraroll.app/")
(mkdir -p "obj/autocameraroll.app/")
(mkdir -p "obj/autocameraroll.app/")
(echo " Copying resource directories into the application wrapper...";for d in Resources; do \
        if [ -d "$d" ]; then \
            rsync -a "$d/" "./obj/autocameraroll.app/" --exclude "_MTN" --exclude ".git" --exclude ".svn" --exclude ".DS_Store" --exclude "._*"; \
        else \
            echo "Warning: ignoring missing bundle resource directory $d."; \
        fi; \
    done)
```

this leads to (sorry my lang is ES)

```
$ make
Making all for application autocameraroll...
 Copying resource directories into the application wrapper...
make[2]: *** No hay ninguna regla para construir el objetivo «obj/main.m.390d8355.o», necesario para «obj/autocameraroll.app/autocameraroll.27541137.unsigned».  Alto.
make[1]: *** [internal-application-all_] Error 2
make: *** [autocameraroll.all.application.variables] Error 2
```

any clues?


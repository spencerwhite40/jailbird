# Theos on checkra1n iOS 13.2.3 broken

Source: https://github.com/theos/theos/issues/467
State: closed · opened 2019-12-09T19:34:30Z by KP2048
Relevant rules: ARCH-32BIT-END

## Issue (KP2048)

(Thanks for reporting an issue! Please make sure you click the link above to view the issue guidelines, then fill out the blanks below.)

What are the steps to reproduce this issue?
-------------------------------------------
1. Install theos on iOS device running checkra1n 
2. run make package
3. realize that checkra1n doesn’t include fakeroot in /bin

What happens?
-------------
Error 137

What were you expecting to happen?
----------------------------------
My tweak to compile 

Any logs, error output, etc?
----------------------------
(If it’s long, please paste to https://ghostbin.com/ and insert the link here.)

WitherTech-iPhone:~/Sandbox mobile$ make package   
> Making all for tweak CydiaRespring…              
==> Preprocessing Tweak.xm…                        
==> Preprocessing Tweak.xm…                        
==> Compiling Tweak.xm (arm64)…                    
==> Compiling Tweak.xm (armv7)…                    
==> Linking tweak CydiaRespring (arm64)…           
==> Generating debug symbols for CydiaRespring…    
rm /var/mobile/Sandbox/.theos/obj/debug/arm64/Tweak.xm.mm                                              
==> Linking tweak CydiaRespring (armv7)…           
==> Generating debug symbols for CydiaRespring…    
rm /var/mobile/Sandbox/.theos/obj/debug/armv7/Tweak.xm.mm                                              
==> Merging tweak CydiaRespring…                   
==> Signing CydiaRespring…                         
> Making stage for tweak CydiaRespring…            
/usr/bin/fakeroot: line 181:  5856 Killed: 9       
       FAKEROOTKEY=$FAKEROOTKEY DYLD_INSERT_LIBRARIES="$LIB" "$@"                                      
make: *** [/var/mobile/theos/makefiles/package/deb.mk:60: internal-package] Error 137                  
WitherTech-iPhone:~/Sandbox mobile$              

Any other comments?
-------------------
…

What versions of software are you using?
----------------------------------------
**Operating System:** iOS 

**Toolchain Version:** …

**SDK Version:** …


# Makefile error on iOS 7.0.4 and iPhone 5S

Source: https://github.com/theos/theos/issues/80
State: closed · opened 2013-12-30T11:15:27Z by galli-leo
Relevant rules: ARCH-32BIT-END, ARCH-ARMV6

## Issue (galli-leo)

Hello,
I wanted to test the theos application but when I do make package install it gives me the following error:
http://imgur.com/sVrAC1W
And the makefile is the default of the application template.
I also tried setting ARCHS to armv7 results in the same error and setting TARGET to iphone results in a similar one.

Any help?


## SMWARREN (NONE) — 2014-01-04T17:23:25Z

I keep on getting the same errors, when i installed theos from terminal with installtheos3 it worked but when i updated the files and the sdk to 7.0 i got this error as well. someone please help


## t0rz (NONE) — 2014-01-06T19:00:23Z

I have the same identical problem with the same identical device and iOS version.
iPhone 5S - iOS 7.0.4

Anyone going to fix this or upload a patch?


## t0rz (NONE) — 2014-01-07T15:32:51Z

@DJLectr0 please add the error message at the top of your comment, so that people will find it by Google and we will eventually find a solution!


## coolstar (CONTRIBUTOR) — 2014-01-12T06:41:08Z

Don't do installtheos3. it's out of date (and only supports armv6). Instead do this:
1. Open Cydia and install "iOS Toolchain". This will upgrade you from saurik's iOS 2.0 build tools to the latest ones
2. Delete /var/theos
3. Over SSH, type in this: "cd /var && git clone git://github.com/coolstar/theos.git
4. Grab a copy of a newer iOS SDK and place it so that it's in /var/theos/sdks/iPhoneOS<version>.sdk
5. Enjoy your updated version of theos with armv7 support!


## galli-leo (NONE) — 2014-01-12T11:32:04Z

Tried it but it gives me now this error:
http://imgur.com/YeHYQKn


## seeya (NONE) — 2014-01-12T12:54:59Z

having the same error too


## t0rz (NONE) — 2014-01-12T13:49:10Z

I will post the fix later. There are some files to edit for A7 devices.

> Il giorno 12/gen/2014, alle ore 13:55, seeya notifications@github.com ha scritto:
> 
> having the same error too
> 
> —
> Reply to this email directly or view it on GitHub.


## coolstar (CONTRIBUTOR) — 2014-01-12T19:00:55Z

You need to load an SDK in /var/theos/sdks (like iPhoneOS7.0.sdk)


## galli-leo (NONE) — 2014-01-12T19:11:29Z

Yes I put the iPhoneOS7.0.sdk in /sdks but how do I load it??


## coolstar (CONTRIBUTOR) — 2014-01-12T20:09:41Z

what do you get when you do "ls -l /var/theos/sdks"


## galli-leo (NONE) — 2014-01-12T20:45:24Z

This:
http://imgur.com/682pDjS


## coolstar (CONTRIBUTOR) — 2014-01-12T22:41:45Z

What do you get when you run "arch"?


## galli-leo (NONE) — 2014-01-13T06:38:54Z

arm64


## whateverx (NONE) — 2014-01-14T11:52:39Z

Hi, I have the same error (iphone5S ios7.0.4) did you find a fix ? thank you


## galli-leo (NONE) — 2014-01-29T16:26:29Z

Jup

Von meinem iPhone gesendet

> Am 29.01.2014 um 16:27 schrieb halston696 notifications@github.com:
> 
> Did you ever get what coolstar recommend working?
> 
> —
> Reply to this email directly or view it on GitHub.


## galli-leo (NONE) — 2014-01-30T09:33:29Z

No i did not get it working. (Sry missread your first comment)

Von meinem iPhone gesendet

> Am 30.01.2014 um 06:28 schrieb halston696 notifications@github.com:
> 
> What?
> 
> —
> Reply to this email directly or view it on GitHub.


## t0rz (NONE) — 2014-01-30T23:22:50Z

Fix: https://ghostbin.com/paste/4na79
If you have already installed an SDK and THEOS, start reading from line 41.

Regards

t0r


## t0rz (NONE) — 2014-01-31T07:44:41Z

@halston696 then you should not get the error mentioned on the first post.


## t0rz (NONE) — 2014-01-31T12:31:27Z

@coolstar willing to update the needed files to make theos work on 64bit devices? As you can see from the link I posted two posts above, it should be as easy as adding a new condition to the bootstrap.sh file and some minor editings. With those editings I made theos work on my iPhone 5S and iPad Air. And yes, it compiles fine. What I'm not sure about is if it compiles only for 64bits or for both types. If you need testing drop me a message.


## galli-leo (NONE) — 2014-02-01T16:55:55Z

Not working still same old error

Von meinem iPhone gesendet

> Am 31.01.2014 um 00:22 schrieb t0rz notifications@github.com:
> 
> Fix: https://ghostbin.com/paste/4na79
> If you have already installed an SDK and THEOS, start reading from line 41.
> 
> Regards
> 
> t0r
> 
> —
> Reply to this email directly or view it on GitHub.


## t0rz (NONE) — 2014-02-01T21:13:25Z

@DJLectr0: This is because theos can not detect your platform.
Fix: Go to /var/theos/makefiles/targets and rename the 'Darwin-arm' Folder to 'Darwin-arm64'
      Go to /var/theos/makefiles/platform and rename 'Darwin-arm.mk' to 'Darwin-arm64.mk'


## theiostream (COLLABORATOR) — 2014-02-24T22:49:12Z

As this only concerns @coolstar's fork (and I guess is even solved from what I could briefly read above), I'm closing it.


## coolstar (CONTRIBUTOR) — 2014-02-25T05:47:50Z

Actually no, this does not only concern my fork. This issue exists in stock theos as well.


## domoemmanuel99 (NONE) — 2014-10-06T22:16:44Z

Hi i've an ipad air and I want to compile apps for ipad...but when i compile and install, it be for iphone... I download the iphone os 7.0 sdk with theos (wget http://c1605162.r62.cf0.rackcdn.com/iPhoneOS7.0.sdk.tbz2
)... Do you know how i can download the ipad os 7.1.2 sdk without a mac or pc.. Pd: i have theos and minicode... Thanks and sorry for my bad inglish. :)


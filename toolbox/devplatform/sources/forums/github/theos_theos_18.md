# Make error

Source: https://github.com/theos/theos/issues/18
State: closed · opened 2012-02-23T09:52:53Z by CiraciNicolo
Relevant rules: ARCH-ARMV6

## Issue (CiraciNicolo)

When I try to make a project I see that error: /opt/theos/makefiles/targets/Darwin/iphone.mk:12: **\* first argument to `word' function must be greater than 0.  Stop.

Also I've Mac OS X 10.7 and the latest Xcode


## DHowett (COLLABORATOR) — 2012-02-23T10:09:44Z

`xcode-select -switch /Applications/Xcode.app/Contents/Developer/`


## ReDetection (NONE) — 2013-06-06T11:48:05Z

So how can I build for armv6? Latest Xcode can only build for armv7


## davidcorbin (NONE) — 2014-04-05T23:36:26Z

I'm getting this error on Theos for iOS. What should I do?


## alejzeis (NONE) — 2014-08-05T20:55:42Z

@daconex Me too!


## davidcorbin (NONE) — 2014-08-05T21:02:56Z

@jython234 I believe that the error is because you don't have your device's SDK for Theos to build for. You have get them from inside Xcode (Mac) and put them on your device in the SDKs directory of Theos.


## alejzeis (NONE) — 2014-08-05T21:28:28Z

I'm on iOS, @daconex, but I do have the files, I'll try that then.


## alejzeis (NONE) — 2014-08-05T21:38:39Z

Yay, it worked, thanks!


## davidcorbin (NONE) — 2014-08-05T23:16:02Z

No problem!


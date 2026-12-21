# git issue: error:1407742E:SSL routines:SSL23_GET_SERVER_HELLO:tlsv1

Source: https://github.com/theos/theos/issues/293
State: closed · opened 2018-03-06T21:45:37Z by iOSGods
Relevant rules: ARCH-ARMV6

## Issue (iOSGods)

I understand this isn't a theos specific issue, rather a GitHub one but it's affecting a lot of new users that are trying to setup theos on their iDevices. From what I know, Saurik did update **APT 0.7 Strict (lib)** to fix this issue, but it's still present. I tried on 2 devices & a few others have tested also.

What are the steps to reproduce this issue?
-------------------------------------------
1. Run the **git clone --recursive https://github.com/theos/theos.git $THEOS** command on any iOS terminal.

What happens?
-------------
Theos fails to clone and we're are presented with this error instead:
 git clone --recursive https://github.com/theos/theos.git /var/theostest
Cloning into '/var/theostest'...
fatal: unable to access 'https://github.com/theos/theos.git/': error:1407742E:SSL routines:SSL23_GET_SERVER_HELLO:tlsv1 alert protocol version

Apologies if this shouldn't be here. Remove/Mark as solved if so. 

Thank you! :)

## kirb (MEMBER) — 2018-03-06T21:49:45Z

The fix for APT only fixes APT. Git isn’t APT.

This… sucks. Looks like an OpenSSL update is needed now.

## iOSGods (NONE) — 2018-03-06T21:51:35Z

My bad. I just based it off reading your Tweet and thought it was related. https://twitter.com/hbkirb/status/968597962103300096

Yeah... it does.

## iOSGods (NONE) — 2018-03-08T13:56:50Z

@kirb, Is there a suggested way of installing it manually while we wait for this to be fixed?

## kirb (MEMBER) — 2018-03-08T21:14:09Z

Best/easiest thing I can think of is to clone it somewhere else (Mac, Linux, or Cygwin) and use `rsync` to copy everything to your phone. Make sure file permissions and symlinks are retained. `scp` won’t do that, and Windows outside of Cygwin will totally ruin permissions so don’t use WinSCP or similar.

Something like:

```console
$ git clone --recursive https://github.com/theos/theos.git
$ rsync -aP theos/ root@youriphone:/var/theos
```

(edited 2018-03-14 to add more detailed instructions)

## iOSGods (NONE) — 2018-03-09T00:18:50Z

Thank you, kirb! I cloned it to a Mac and then used rsync to copy it over to my iDevice and now it works fine.

## kirb (MEMBER) — 2018-03-14T08:30:47Z

Update on this: @uroboro spoke to saurik and he’s working on it.

## iOSGods (NONE) — 2018-04-05T21:47:31Z

@kirb Any other updates on this? :)

## ipadkid358 (NONE) — 2018-04-05T22:19:54Z

@sbingner has updated git for iOS on http://repo.bingner.com/

## sbingner (CONTRIBUTOR) — 2018-04-06T01:53:19Z

If you load that you may need my curl also.  I think coolstar released a curl with a newer version so you may need to “downgrade” to load it.

## XxDdosingDosaxX (NONE) — 2018-04-28T19:57:51Z

@sbingner I installed your git and curl and when I try git clone --recursive https://github.com/theos/theos.git it says dyld: lazy symbol binding failed:Symbol not found: _clock_gettime
Refrenced from: /usr/libexec/git-core/git
Expected in: dyld shared cache

## sbingner (CONTRIBUTOR) — 2018-04-28T21:12:38Z

Which iOS version are you on, and are you sure it is my curl and git?  I thought I had the iOS version requirements proper on both but I may need to go back and check again.  I was trying to make everything work to iOS2 for armv6 but I may not have tested every iOS for arm64

## XxDdosingDosaxX (NONE) — 2018-04-29T00:43:32Z

@sbingner Hi, thanks for responding. I'm on ios 9.0.2 and I installed both from your repo. Thanks. 

## isupport3r (NONE) — 2018-08-31T00:00:37Z

sh: rsync: command not found
rsync: connection unexpectedly closed (0 bytes received so far) [sender]
rsync error: error in rsync protocol data stream (code 12) at /BuildRoot/Library/Caches/com.apple.xbs/Sources/rsync/rsync-52/rsync/io.c(453) [sender=2.6.9]

## lyqflnh (NONE) — 2019-01-15T13:42:06Z

@sbingner I have the same problem @XxDdosingDosaxX had. 

My device is iOS 9.1

@XxDdosingDosaxX Did you find the solution for git?

## XxDdosingDosaxX (NONE) — 2019-01-15T19:45:04Z

Nope. I have still been waiting for a fix. Would really appreciate it @sbingner if you could double check the requirements.

## sbingner (CONTRIBUTOR) — 2019-01-15T20:30:34Z

I just updated that git with one that forced no clock_gettime - tested it working on iOS 9.0.1

## kirb (MEMBER) — 2019-12-02T09:26:35Z

I’ll close this as interest in the Telesphoreo platform is significantly reduced now - Git works fine on Elucubratus and Electra/Chimera. Anyone who encounters this should still find this thread via Google.

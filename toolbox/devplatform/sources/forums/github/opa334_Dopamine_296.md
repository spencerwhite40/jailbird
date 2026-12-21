# arm64: Touch broken on non Apple screens

Source: https://github.com/opa334/Dopamine/issues/296
State: closed · opened 2024-02-16T17:24:20Z by SternXD
Relevant rules: TWEAK-SCHEMES-IOS15

## Issue (SternXD)

When I jailbreak it all works good but as soon I go to the jailbroken state my touch doesn't work at all. on Dopamine 2.0.0

## SternXD (NONE) — 2024-02-17T17:03:17Z

A little bit of an update so I just tried on the latest 2.0.5 build and touch still does not work. But it does with other jailbreaks such as palera1n, and DNJT. Is there anything I can help with or what we do to fix this issue? @opa334 

## opa334 (OWNER) — 2024-02-17T22:47:43Z

> A little bit of an update so I just tried on the latest 2.0.5 build and touch still does not work. But it does with other jailbreaks such as palera1n, and DNJT. Is there anything I can help with or what we do to fix this issue? @opa334

there might be a daemon we need to block injection into, but I don't know which one

## SternXD (NONE) — 2024-02-17T23:31:05Z

> > A little bit of an update so I just tried on the latest 2.0.5 build and touch still does not work. But it does with other jailbreaks such as palera1n, and DNJT. Is there anything I can help with or what we do to fix this issue? @opa334
> 
> 
> 
> there might be a daemon we need to block injection into, but I don't know which one

Yeah, I am not sure I have seen other people have success on my same firmware and device that's why I think it's related to my screen replacement I did 4 years ago but it wouldn't really make sense for that if I can use other jailbreaks.



## SternXD (NONE) — 2024-02-19T07:36:36Z

Hey, @opa334 so I was able to get shell access is there anything I can do to help diagnose this I have a feeling it's backboardd but I am not 100% sure

## opa334 (OWNER) — 2024-02-19T12:17:59Z

it's definitely not backboardd

## opa334 (OWNER) — 2024-02-23T17:57:40Z

Can you try testing in latest nightly?

https://github.com/opa334/Dopamine/actions/runs/8023037614/artifacts/1270506846

Might be fixed, might not be, idk, we did fix a problem with arm64 though.

## SternXD (NONE) — 2024-02-23T20:18:46Z

Unfortunately that didn't fix my issue 

## opa334 (OWNER) — 2024-02-23T20:56:10Z

Had one more idea, try this one
https://github.com/opa334/Dopamine/actions/runs/8024937100/artifacts/1270945760

If it doesn't work, then we need to figure out what exact daemon handles this check and block injection into it.

## SternXD (NONE) — 2024-02-24T01:38:13Z

Yeah, so I tried the build you mentioned and it seems to have still not fixed. I'm personally not sure how to debug this issue but since I have SSH shell access it might be easier?

## opa334 (OWNER) — 2024-02-24T01:52:45Z

It still happens when you jailbreak without tweak injection, right?

Maybe a sysdiagnose could help...

## SternXD (NONE) — 2024-02-24T04:34:34Z

Yes it does still happen when tweak injection is off. But also what is an sysdiagnose?

## opa334 (OWNER) — 2024-02-24T14:17:54Z

Reproduce the issue once, reboot, then do these steps and send me the files to opa334@protonmail.com

https://it-training.apple.com/tutorials/support/sup075

or even better: produce the diagnose while the issue is occuring (using the button combination), then reboot and send it

## SternXD (NONE) — 2024-02-24T14:42:49Z

I've tried using the button combo and the only thing it does is bring up emergency SOS

## opa334 (OWNER) — 2024-02-24T14:54:46Z

then try doing it via assistive touch after the reboot

also ignore anything involving a mac, once the diagnose has appeared in the settings app, just email it from there to me

## SternXD (NONE) — 2024-02-24T15:09:16Z

Alright there ya go

## opa334 (OWNER) — 2024-02-24T15:53:39Z

Hm I can't seem to find anything interesting in it. Let's verify this isn't a stock issue with userspace reboots.

https://www.mediafire.com/file/mf2nc0murgr6v5p/Dopamine_nojb.tipa/file

Try this build, it will do a userspace reboot without activating the jailbreak.

## SternXD (NONE) — 2024-02-24T16:01:26Z

> Hm I can't seem to find anything interesting in it. Let's verify this isn't a stock issue with userspace reboots.
> 
> 
> 
> https://www.mediafire.com/file/mf2nc0murgr6v5p/Dopamine_nojb.tipa/file
> 
> 
> 
> Try this build, it will do a userspace reboot without activating the jailbreak.

Interesting on this build it doesn't work either but I can see Sileo on the Home Screen

## opa334 (OWNER) — 2024-02-24T16:28:52Z

> > Hm I can't seem to find anything interesting in it. Let's verify this isn't a stock issue with userspace reboots.
> > https://www.mediafire.com/file/mf2nc0murgr6v5p/Dopamine_nojb.tipa/file
> > Try this build, it will do a userspace reboot without activating the jailbreak.
> 
> Interesting on this build it doesn't work either but I can see Sileo on the Home Screen

if that build doesn't work then this is a stock issue and can't be fixed most likely

## SternXD (NONE) — 2024-02-24T16:57:30Z

Is there a way to respring into the jailbroken state like other jailbreaks do instead of a userspace reboot?

## opa334 (OWNER) — 2024-02-24T17:08:01Z

such an option is not something that I plan on adding.

## SternXD (NONE) — 2024-02-24T17:15:16Z

Oh well. Okay thanks for trying to help fix this issue.

## eglacias (NONE) — 2024-02-25T17:42:54Z

This is a pretty big deal. It seems as if an iPhone 8+ will not run this jailbreak if your screen has been replaced. this should at least be added to a black list of non working devices. iE that’s the exact model with a screen replacement I was going to update to iOS 16 to try this out, that would’ve been a big mistake as I would’ve ruined this device

## eglacias (NONE) — 2024-02-25T17:45:02Z

screens get replaced all the time, making this model of phone really a no go for this jailbreak!
Of course having the ability to respring into jailbreak would solve it for this hardware. This is the last and fastest iPhone that still has the check rain exploit making it a very important device

## eglacias (NONE) — 2024-03-10T10:51:22Z

I just finished a 20 hour long project future restoring an 8+ to iOS 16.6.1.
I was able to up date without losing my data, open, troll store from the task manager, and install Dopamine and get everything back working with all my tweaks.

This is the same model that other people have had screen replacements causing the touch response to stop working, etc.

this device has also had a screen replacement, not from the Apple store but from a reputable third-party dealer and I have no problems with the screen.

Therefore, I suggest anyone with this problem go get their screen replaced at an Apple Store, or even just another store with a different screen might solve your issue

## wumbomumbo (NONE) — 2024-08-16T01:25:20Z

anyone know any jailbreaks for 16.1.1 that doesn't have this issue? i don't wanna use palera1n as i want to keep my passcode 

## eglacias (NONE) — 2024-08-16T20:28:33Z

I have a non-Apple replaced screen and have been running it all year with no problems. I inquired about the issue before I went to replace a screen.
Therefore you shouldn’t have any issue. If you have such a device, just try it! If it doesn’t work, reboot it, and use something else. If you do have the issue, report it back here!

Sent with Spark
On Aug 15, 2024 at 6:25 PM -0700, saulcheeseman ***@***.***>, wrote:
> anyone know any jailbreaks for 16.1.1 that doesn't have this issue? i don't wanna use palera1n as i want to keep my passcode
> —
> Reply to this email directly, view it on GitHub, or unsubscribe.
> You are receiving this because you commented.Message ID: ***@***.***>


## wumbomumbo (NONE) — 2024-08-16T20:47:47Z

> I have a non-Apple replaced screen and have been running it all year with no problems. I inquired about the issue before I went to replace a screen. Therefore you shouldn’t have any issue. If you have such a device, just try it! If it doesn’t work, reboot it, and use something else. If you do have the issue, report it back here! Sent with Spark
> […](#)
> On Aug 15, 2024 at 6:25 PM -0700, saulcheeseman ***@***.***>, wrote: anyone know any jailbreaks for 16.1.1 that doesn't have this issue? i don't wanna use palera1n as i want to keep my passcode — Reply to this email directly, view it on GitHub, or unsubscribe. You are receiving this because you commented.Message ID: ***@***.***>

[I made a fork](https://github.com/saulcheeseman/Cheapamine) of Dopamine where it doesn't do a userspace reboot, a little hacky rn but it works, and I'd imagine there's some caveats to it.

## miacate (NONE) — 2025-01-23T01:57:30Z

Thought I would also add something here.

I regularly replace my screen to stay on my old iPhone 8+

but the company I previously was buying them from changed to a screen that now has this issues.

I was able to work around it by jailbreaking with my old screen and camera still plugged in, and then while the device was on I would switch out the screen.

## opa334 (OWNER) — 2025-01-23T19:07:59Z

> Thought I would also add something here.
> 
> I regularly replace my screen to stay on my old iPhone 8+
> 
> but the company I previously was buying them from changed to a screen that now has this issues.
> 
> I was able to work around it by jailbreaking with my old screen and camera still plugged in, and then while the device was on I would switch out the screen.

If you do this stuff professionally, it's probably time to complain to the company for selling you broken screens.

## gayeshankavishka-lgtm (NONE) — 2026-08-08T08:41:59Z

hey , is there any updates on fixing this issue?


## opa334 (OWNER) — 2026-08-08T14:10:54Z

> hey , is there any updates on fixing this issue?

It's a stock issue unrelated to Dopamine. I would look into if there was a good way of working around it, but I unfortunately do not have a device with such a screen.

## gayeshankavishka-lgtm (NONE) — 2026-08-10T18:11:19Z

Oh I understand if your trying to fix or need help regarding my iphone you can ask me


## eglacias (NONE) — 2026-08-11T00:00:18Z

That paragraph did not make any sense at all!

If the developer had a device with one of these crappy screens, he could test it. If one of us wants to send the developer a device with the problem he might be able to test it.

If you take your phone to an Apple Store or reputable repair place, it shouldn’t happen. I have a device with a replaced screen where the issue didn’t happen probably because of the quality of my repair place.

## gayeshankavishka-lgtm (NONE) — 2026-08-11T09:33:47Z

OK , I i will try that

## KrisButIAmAnOSDev (NONE) — 2026-10-04T05:52:28Z

Seems like this even happened on arm64e somehow? Im using dopamine 3.0.10,it also happened every few days,i has to somehow userspace reboot to fix it? Seems like its the same issue but "less" problematic 

## opa334 (OWNER) — 2026-10-20T05:35:27Z

This should be fully fixed in 3.0.12 now. Please let me know if it fixed it for you.

## KrisButIAmAnOSDev (NONE) — 2026-10-20T05:40:34Z

Fixed,before this i has to try an super duper workaround,which is.. vnc

## zanraff77-sketch (NONE) — 2026-11-22T18:55:13Z

iOS .16.7.16


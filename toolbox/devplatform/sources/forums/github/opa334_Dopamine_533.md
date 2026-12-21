# Cannot enable Tweak Injection - continuous Watchdog errors

Source: https://github.com/opa334/Dopamine/issues/533
State: open · opened 2024-04-22T11:07:19Z by MannyFresh80
Relevant rules: TWEAK-SCHEMES-IOS15

## Issue (MannyFresh80)

Hi there,

I was directed here from my post on r/jailbreak ([link](https://www.reddit.com/r/jailbreak/comments/1c911zf/what_is_the_correct_way_to_rejailbreak/)). I'm currently using an iPhone 12 running iOS 15.3.1 and jailbroken with Dopamine 2.0.11. Despite only having a few tweaks installed (iCleaner Pro, Watusi, Bioprotect, and Legizmo), I'm experiencing frequent crashes with Dopamine, often without warning.

I've attempted to resolve the issue by re-jailbreaking multiple times over the past few days, but unfortunately, I've had no success. Each attempt seems to result in a different outcome, which is incredibly frustrating.

Initially, I tried removing the jailbreak entirely and reinstalling it from scratch. While this appeared to work initially, as soon as I installed iCleaner, the device froze and eventually rebooted with a userpanic error. Subsequent attempts yielded varying results, sometimes freezing during the "Patchfinding" stage, and other times rebooting with the same error.

In another attempt, after successfully jailbreaking, I installed PreferenceLoader and ElleKit. However, upon rebooting as prompted, the device again encountered the panic error and Sileo disappeared. Restarting Springboard brought Sileo back, but attempting to enable Tweak Injection caused the device to crash repeatedly.

Even after uninstalling all tweaks and starting fresh, I'm still unable to enable Tweak Injection. I was advised to delete the udid folder in /private/preboot/ using Filza, but unfortunately, the delete option is greyed out, preventing me from doing so.

Do you have any suggestions on how to resolve this issue? Any help would be greatly appreciated.

## opa334 (OWNER) — 2024-04-22T16:53:00Z

Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...

Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at opa334@protonmail.com https://it-training.apple.com/tutorials/support/sup075.

## MannyFresh80 (NONE) — 2024-04-22T17:37:16Z

Hey @opa334 thanks for responding. I've eventually gotten around the issue by erasing and restoring my phone. Everything now works the way it should do. Hopefully that'll be the last of my problems with it.

## Leeksov (NONE) — 2024-08-14T18:30:36Z

> Hey @opa334 thanks for responding. I've eventually gotten around the issue by erasing and restoring my phone. Everything now works the way it should do. Hopefully that'll be the last of my problems with it.

I had the same problem, I erased the device, but now it has happened again

## Leeksov (NONE) — 2024-08-14T18:31:30Z

> Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> 
> Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.

Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her

## opa334 (OWNER) — 2024-08-15T22:32:10Z

> > Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> > Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.
> 
> Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her

sure

## Leeksov (NONE) — 2024-08-16T21:32:16Z

![280594CE-4894-4F66-9E96-A9DFBB14206E](https://github.com/user-attachments/assets/2f8bbd0e-7eca-4dd6-a920-89e233ca2af1)

After activating Tweak inject, I get such a Watchdog error. After I press OK, the device hangs. When should I make a sysdiagnose? After I do a hard reboot?

## Leeksov (NONE) — 2024-08-16T21:36:00Z

And the question is, what exactly is the name of the .ips file in analytics? I tried to find him, but it didn't work out.

## Leeksov (NONE) — 2024-08-17T00:04:08Z

I found ips of watchdog:

Device Model:   iPhone12,1
Device Version: Version 15.2.1 (Build 19C63)
Architecture:   arm64e


no successful checkins from SpringBoard since monitoring enabled by backboardd (189 seconds ago)
service: backboardd, total successful checkins since load (190 seconds ago): 20, last successful checkin: 0 seconds ago
service: SpringBoard, no successful checkins since monitoring enabled by backboardd (189 seconds ago)
service: mediaserverd, total successful checkins since load (190 seconds ago): 13, last successful checkin: 0 seconds ago
service: logd, total successful checkins since load (190 seconds ago): 20, last successful checkin: 0 seconds ago
service: thermalmonitord, total successful checkins since load (190 seconds ago): 19, last successful checkin: 0 seconds ago
service: runningboardd, total successful checkins since load (190 seconds ago): 20, last successful checkin: 0 seconds ago
service: wifid, total successful checkins since load (190 seconds ago): 20, last successful checkin: 0 seconds ago


This panic was prevented by Dopamine and a userspace reboot was done instead.

## Leeksov (NONE) — 2024-08-20T07:08:27Z

> > > Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> > > Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.
> > 
> > 
> > Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her
> 
> sure

can you check?

## opa334 (OWNER) — 2024-08-20T10:23:12Z

> > > > Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> > > > Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.
> > > 
> > > 
> > > Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her
> > 
> > 
> > sure
> 
> can you check?

I have not received a sysdiagnose

## Leeksov (NONE) — 2024-08-20T10:28:40Z

> After activating Tweak inject, I get such a Watchdog error. After I press OK, the device hangs. When should I make a sysdiagnose? After I do a hard reboot?

After activating Tweak inject, I get such a Watchdog error. After I press OK, the device hangs. When should I make a sysdiagnose? After I do a hard reboot?

## Leeksov (NONE) — 2024-08-23T08:05:28Z

> > > > > Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> > > > > Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.
> > > > 
> > > > 
> > > > Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her
> > > 
> > > 
> > > sure
> > 
> > 
> > can you check?
> 
> I have not received a sysdiagnose

i send you sysdiagnose, but im upload it to dropmefiles

## opa334 (OWNER) — 2024-08-23T14:41:21Z

> > > > > > Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> > > > > > Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.
> > > > > 
> > > > > 
> > > > > Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her
> > > > 
> > > > 
> > > > sure
> > > 
> > > 
> > > can you check?
> > 
> > 
> > I have not received a sysdiagnose
> 
> i send you sysdiagnose, but im upload it to dropmefiles

`iconservicesagent` gets stuck which caused SpringBoard to get stuck aswell, leading to the watchdog timeout.

## Leeksov (NONE) — 2024-08-23T14:56:47Z

> > > > > > > Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> > > > > > > Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.
> > > > > > 
> > > > > > 
> > > > > > Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her
> > > > > 
> > > > > 
> > > > > sure
> > > > 
> > > > 
> > > > can you check?
> > > 
> > > 
> > > I have not received a sysdiagnose
> > 
> > 
> > i send you sysdiagnose, but im upload it to dropmefiles
> 
> `iconservicesagent` gets stuck which caused SpringBoard to get stuck aswell, leading to the watchdog timeout.

can you fix it?

## opa334 (OWNER) — 2024-08-23T15:35:32Z

> > > > > > > > Let me start off by saying that you should NEVER DELETE THE FUCKING UDID FOLDER AND IT WOULD HAVE RECOVERY LOOPED YOU IF IT WASN'T FOR THIS FOLDER BEING READ-ONLY BY DEFAULT ON IOS 15 (on iOS 16 it is read-write)...
> > > > > > > > Regarding the issue you're reporting, it is known but I have no clue what causes it or anything. Never been able to reproduce it either. It's something to do with the icon cache, but the thing that doesn't really make sense is that it works when tweak injection is disabled. Maybe produce a sysdiagnose right after the watchdog timeout and send it to me via email at [opa334@protonmail.com](mailto:opa334@protonmail.com) https://it-training.apple.com/tutorials/support/sup075.
> > > > > > > 
> > > > > > > 
> > > > > > > Can I send you a sysdiagnose? I have the same problem. I wrote to you earlier about her
> > > > > > 
> > > > > > 
> > > > > > sure
> > > > > 
> > > > > 
> > > > > can you check?
> > > > 
> > > > 
> > > > I have not received a sysdiagnose
> > > 
> > > 
> > > i send you sysdiagnose, but im upload it to dropmefiles
> > 
> > 
> > `iconservicesagent` gets stuck which caused SpringBoard to get stuck aswell, leading to the watchdog timeout.
> 
> can you fix it?

since I have no clue what causes this, no

## Leeksov (NONE) — 2024-10-30T00:42:41Z

I think I know the reason for this error. Recently, after installing a large number of applications from GBox, my device started hanging again, I found the folder where this cache is stored, I cleared this folder and magically the device installed the application from GBox without any freezes. 

Here is the path to the cache folder that I found: /var/containers/Shared/SystemGroup/systemgroup.com.apple.lsd.iconscache/Library/Caches/com.apple.IconsCache

## Leeksov (NONE) — 2024-10-30T00:49:25Z

After installing one application through GBox, there were 4 files. But after reactivating Dopamine, there were 1394 files
![image](https://github.com/user-attachments/assets/8ac6a116-b0d8-4ca8-a86e-294cac95f65d)
![image](https://github.com/user-attachments/assets/068c6e09-2739-4a1b-8283-cca5ac3a1daa)


## opa334 (OWNER) — 2024-10-30T13:32:11Z

That's a stock bug, but TrollStores "Reload Icon Cache" option should wipe that folder aswell, no?

## Leeksov (NONE) — 2024-10-30T13:37:10Z

I started the process, waited, and the device went into respring.  There are 435 files left

I think that the device cannot cope with a very large number of files because of this, the resping process freezes
![image](https://github.com/user-attachments/assets/112cb495-be99-451c-86ec-e3a7aac1646c)
![image](https://github.com/user-attachments/assets/e3e6f528-7c28-4769-81b0-9da839816268)


## iswaxan (NONE) — 2024-12-19T23:53:29Z

I found a "fix" for it that's pretty dumb in my opinion (that miraculously worked "instantly"), so after the watchdog timeout, go on dopamine, turn on tweak injection, ⚠️REBOOT LATER⚠️, go back to the main menu of dopamine & click on "reboot springboard" (or whatever has springboard in its name cause my version isn't in English & idk the right term)

EDIT: do this only if rebuilding icon cache doesn't work ;)
EDIT 2: changed "restart environment" to "reboot springboard"

## opa334 (OWNER) — 2024-12-20T18:22:21Z

> I found a "fix" for it that's pretty dumb in my opinion (that miraculously worked "instantly"), so after the watchdog timeout, go on dopamine, turn on tweak injection, ⚠️REBOOT LATER⚠️, go back to the main menu of dopamine & click on "restart environment (or springboard, try both cause I don't remember well lol)
> 
> EDIT: do this only if rebuilding icon cache doesn't work ;)

That doesn't fix anything.

## iswaxan (NONE) — 2024-12-20T21:47:54Z

Really ? That works for me... every time I jailbreak, watchdogs removes inject tweaks toggle, then I re-enable them, click on reboot later & reboot springboard... but I also noticed that by doing this, CraneSupport.dylib isn't getting loaded in the springboard... so I can't use Crane at all :(, is there any other way that can fix the watchdog timeout ? I tried rebuilding Icon cache too, but that didn't help

## opa334 (OWNER) — 2024-12-20T23:08:41Z

It is very unlikely the icon cache is even the cause for these issues. If it was then it makes no sense why booting with no tweaks works, that should crash the same way, disabling tweaks does not change anything about the icon cache.

## iswaxan (NONE) — 2024-12-20T23:11:17Z

Oh alright, btw, I have just managed to finally get it all working ! No more need for all that annoying extra steps... but I feel kinda idiot now lmfao, so what I did to "fix it" was to disable custom tweak injection in springboard (I had denied Autotouch & satella for some reason), & also just straight up deleted Autotouch. So now I'm happy lol, sorry if I wasted your time 

## iswaxan (NONE) — 2024-12-26T18:18:35Z

Im back, I still have that issue and found it quite peculiar that by opening Filza & going to the jb directory & just wandering there a few seconds (and in the settings app too), re-enabling the tweaks (without rebooting now) & reloading environment works to successfully jailbreak... (I know I've explained it shittyfully, would sharing my watchdog sysdiagnose help ?)(Edit: or even a video ?)

## Bello419 (NONE) — 2025-03-03T13:21:02Z

> I found a "fix" for it that's pretty dumb in my opinion (that miraculously worked "instantly"), so after the watchdog timeout, go on dopamine, turn on tweak injection, ⚠️REBOOT LATER⚠️, go back to the main menu of dopamine & click on "reboot springboard" (or whatever has springboard in its name cause my version isn't in English & idk the right term)
> 
> EDIT: do this only if rebuilding icon cache doesn't work ;)
> EDIT 2: changed "restart environment" to "reboot springboard"

This worked for me. Tnx 

## iswaxan (NONE) — 2025-03-22T22:45:19Z

> This worked for me. Tnx 

Np, but I think if you just have a dopamine version above 2.2 it shouldn't happen anymore

## gr33k (NONE) — 2025-11-14T19:46:28Z

Rebuilding Icon Cache resolved the issue of immediate crash/delay with Springboard presenting via Watchdog after jailbreaking. I had tested with and without tweak injection and both would still result in the error and reboot/crash loop. 

So I had to immediately shut down the phone (before the watchdog error pops up). Started it back up without jailbreak....went to troll store and rebuilt icon cache. Once I did that and jailbroke again, no more error. 

Maybe this will happen again in the future, but at least I know how to fix it now....was very frustrating - so THANK YOU to ALL in this thread which suggested this and brainstormed to find a solution!

## hostedbyjustus (NONE) — 2026-07-20T21:33:32Z

@MannyFresh80 From what I've gathered some kind of solution was found for this issue which should mean this is able to be closed, correct?

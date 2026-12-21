# Overheating and Sileo issues

Source: https://github.com/roothide/Bootstrap/issues/276
State: open · opened 2024-09-08T10:03:10Z by TomerGamerTV
Relevant rules: TWEAK-ROOTHIDE

## Issue (TomerGamerTV)

### Device Model

iPad Air 5

### iOS Version

17.0

### Bootstrap Version

Beta 1.2.6

### Serotonin Version

_No response_

### What happened

After installing bootstrap and installing some small tweaks and apps I noticed my device started heating up real bad, I tried removing some tweaks that I thought were the issue but it didn’t help, I also tried disabling tweaks and URL schemes in bootstrap but it didn’t help…
I also have an issue with Sileo where after I put some tweaks in queue the queue list just goes missing, I assume it’s off screen somewhere because when I flip the screen I can see like the side of it but can’t click anything, and if I click on the queue button on a tweak it just turns the screen gray. The search bar also breaks after I search something.

Also does anybody know how I can disable bootstrap without uninstalling?

### Log output

_No response_

### Acknowledgement of README and FAQ

- [X] I have read both the README and the FAQ.

## spleenish (NONE) — 2024-09-08T13:05:14Z

enable the sKiBi4Div2 label

## roothider (CONTRIBUTOR) — 2024-09-08T13:11:21Z

1: Install CocoaTop from the roothide repo and use it to see the CPU usage of processes (click on the "%" in the table header to sort)

2: Regarding Sileo, there may be some potential bugs on iPad, can you record a video for us to analyze?

## TomerGamerTV (NONE) — 2024-09-08T13:51:01Z

It seems like there were some Filza leftovers and one plist that was using 99% cpu, I deleted those and termed the process and ima check now if it fixed the heating issue.

I will send the Sileo video later it sometimes works sometimes doesn’t 

## roothider (CONTRIBUTOR) — 2024-09-08T14:01:26Z

what plist using 99%???

## TomerGamerTV (NONE) — 2024-09-08T14:03:18Z

I killed it before taking a picture but it was some weird Filza file or
something, if you can give me a picture of that app’s processes I might be
able to point out

On Sun, 8 Sep 2024 at 17:01 roothider ***@***.***> wrote:

> what plist using 99%???
>
> —
> Reply to this email directly, view it on GitHub
> <https://github.com/roothide/Bootstrap/issues/276#issuecomment-2336697598>,
> or unsubscribe
> <https://github.com/notifications/unsubscribe-auth/AKRXGATNM5VSVAAQNALLF5TZVRKEXAVCNFSM6AAAAABN223ZNCVHI2DSMVQWIX3LMV43OSLTON2WKQ3PNVWWK3TUHMZDGMZWGY4TONJZHA>
> .
> You are receiving this because you authored the thread.Message ID:
> ***@***.***>
>


## roothider (CONTRIBUTOR) — 2024-09-08T14:06:17Z

> I killed it before taking a picture but it was some weird Filza file or something, if you can give me a picture of that app’s processes I might be able to point out
> […](#)
> On Sun, 8 Sep 2024 at 17:01 roothider ***@***.***> wrote: what plist using 99%??? — Reply to this email directly, view it on GitHub <[#276 (comment)](https://github.com/roothide/Bootstrap/issues/276#issuecomment-2336697598)>, or unsubscribe <https://github.com/notifications/unsubscribe-auth/AKRXGATNM5VSVAAQNALLF5TZVRKEXAVCNFSM6AAAAABN223ZNCVHI2DSMVQWIX3LMV43OSLTON2WKQ3PNVWWK3TUHMZDGMZWGY4TONJZHA> . You are receiving this because you authored the thread.Message ID: ***@***.***>

please to give us details if it happens again 

## roothider (CONTRIBUTOR) — 2024-09-08T14:14:02Z

is the Filza installed in trollstore or from roothide repo in sileo?

## TomerGamerTV (NONE) — 2024-09-08T14:15:16Z

> is the Filza installed in trollstore or from roothide repo in sileo?

It was installed from sileo with the special roothide patch

## roothider (CONTRIBUTOR) — 2024-09-08T14:19:09Z

> it happens again

ok take a screenshot it happens again

## TomerGamerTV (NONE) — 2024-09-08T21:30:35Z

Regarding the Sileo issue.
https://github.com/user-attachments/assets/5ff8f588-2356-4117-89ad-4293d0230b1a



## roothider (CONTRIBUTOR) — 2024-09-08T22:02:59Z

> Regarding the Sileo issue. https://github.com/user-attachments/assets/5ff8f588-2356-4117-89ad-4293d0230b1a

whats your device language?

## TomerGamerTV (NONE) — 2024-09-08T22:04:59Z

> > Regarding the Sileo issue. https://github.com/user-attachments/assets/5ff8f588-2356-4117-89ad-4293d0230b1a
> 
> whats your device language?

Oh its an old enchanting table language, also known as Hebrew 😂

## roothider (CONTRIBUTOR) — 2024-09-08T22:09:29Z

> > > Regarding the Sileo issue. https://github.com/user-attachments/assets/5ff8f588-2356-4117-89ad-4293d0230b1a
> > 
> > 
> > whats your device language?
> 
> Oh its an old enchanting table language, also known as Hebrew 😂

👌 i will test, before that you can try running Sileo in iphone view via Stage Manager on ipad

## TomerGamerTV (NONE) — 2024-09-08T22:14:54Z

> > > > Regarding the Sileo issue. https://github.com/user-attachments/assets/5ff8f588-2356-4117-89ad-4293d0230b1a
> > > 
> > > 
> > > whats your device language?
> > 
> > 
> > Oh its an old enchanting table language, also known as Hebrew 😂
> 
> 👌 i will test, before that you can try running Sileo in iphone view via Stage Manager on ipad

And I assume opening the app and putting it to the side should work too? (like the multitasking thing)

## roothider (CONTRIBUTOR) — 2024-09-08T22:27:40Z

> > > > > Regarding the Sileo issue. https://github.com/user-attachments/assets/5ff8f588-2356-4117-89ad-4293d0230b1a
> > > > 
> > > > 
> > > > whats your device language?
> > > 
> > > 
> > > Oh its an old enchanting table language, also known as Hebrew 😂
> > 
> > 
> > 👌 i will test, before that you can try running Sileo in iphone view via Stage Manager on ipad
> 
> And I assume opening the app and putting it to the side should work too? (like the multitasking thing)

yes, the bug comes from when you return to sileo from the patcher, the taskbar in the right buttom disappears

<img width="967" alt="image" src="https://github.com/user-attachments/assets/7899acea-56ef-4185-8ad3-a5a2be74e8ba">

unfortunately I was not able to reproduce this bug on iPad Air (ios16), Perhaps you could provide more details on how to trigger this bug?

## TomerGamerTV (NONE) — 2024-09-09T04:44:21Z

Usually it happens when I return from the patcher, but then again it sometimes works sometimes doesn’t…
Does Sileo got a log file somewhere I can share?

## roothider (CONTRIBUTOR) — 2024-09-09T07:08:34Z

> Usually it happens when I return from the patcher, but then again it sometimes works sometimes doesn’t… Does Sileo got a log file somewhere I can share?

Sileo itself does not have log output, if you have macos I can send you a version of Sileo that adds log output.

I have two guesses about this issue:

1: this may be related to the language of the system settings (representing the UI layout direction). You can try to change the system language to English to see if this bug is still triggered.

2: this may be related to ios17. I used Bootstrap to test it on an ipad air5 (ios16) but failed to reproduce this bug.


## roothider (CONTRIBUTOR) — 2024-09-09T18:39:50Z

I finally figured it out. when you rotate the iPad screen, the view size of the sileo changes, and the Task Bar at the bottom switches between inline and float. When you rotate the screen multiple times quickly, it may trigger a bug that causes the Task Bar to no longer appear.

## TomerGamerTV (NONE) — 2024-09-09T18:41:28Z

> I finally figured it out. when you rotate the iPad screen, the view size of the sileo changes, and the Task Bar at the bottom switches between inline and float. When you rotate the screen multiple times quickly, it may trigger a bug that causes the Task Bar to no longer appear.

Do you know if it's fixable?

## roothider (CONTRIBUTOR) — 2024-09-09T18:47:33Z

try this beta, should be fixed:

https://cdn.discordapp.com/attachments/1002450165443072041/1282774333374205995/org.coolstar.sileo_2.5-15_iphoneos-arm64e.deb?ex=66e09431&is=66df42b1&hm=b96a935adaf9c9a1048978c0aecc047d3acdd0e201c006125a117e79b86d302d&

## TomerGamerTV (NONE) — 2024-09-09T18:48:40Z

> try this beta, should be fixed:
> 
> 
> 
> https://cdn.discordapp.com/attachments/1002450165443072041/1282774333374205995/org.coolstar.sileo_2.5-15_iphoneos-arm64e.deb?ex=66e09431&is=66df42b1&hm=b96a935adaf9c9a1048978c0aecc047d3acdd0e201c006125a117e79b86d302d&

Can I switch to my previous language?

## roothider (CONTRIBUTOR) — 2024-09-09T18:49:30Z

> > try this beta, should be fixed:
> > https://cdn.discordapp.com/attachments/1002450165443072041/1282774333374205995/org.coolstar.sileo_2.5-15_iphoneos-arm64e.deb?ex=66e09431&is=66df42b1&hm=b96a935adaf9c9a1048978c0aecc047d3acdd0e201c006125a117e79b86d302d&
> 
> Can I switch to my previous language?

sure, It now supports RTL languages ​​better

## TomerGamerTV (NONE) — 2024-09-09T19:03:24Z

> > > try this beta, should be fixed:
> > > https://cdn.discordapp.com/attachments/1002450165443072041/1282774333374205995/org.coolstar.sileo_2.5-15_iphoneos-arm64e.deb?ex=66e09431&is=66df42b1&hm=b96a935adaf9c9a1048978c0aecc047d3acdd0e201c006125a117e79b86d302d&
> > 
> > 
> > Can I switch to my previous language?
> 
> sure, It now supports RTL languages ​​better

Is this Deb file already converted or do I need to do that?

## roothider (CONTRIBUTOR) — 2024-09-09T19:10:05Z

> > > > try this beta, should be fixed:
> > > > https://cdn.discordapp.com/attachments/1002450165443072041/1282774333374205995/org.coolstar.sileo_2.5-15_iphoneos-arm64e.deb?ex=66e09431&is=66df42b1&hm=b96a935adaf9c9a1048978c0aecc047d3acdd0e201c006125a117e79b86d302d&
> > > 
> > > 
> > > Can I switch to my previous language?
> > 
> > 
> > sure, It now supports RTL languages ​​better
> 
> Is this Deb file already converted or do I need to do that?

its a roothide package, just install it via sileo/zebra/filza directly, then relaunch sileo app

## TomerGamerTV (NONE) — 2024-09-12T14:49:06Z

It seems like the queue tab is fixed now but the search bar still breaks 
![IMG_1101](https://github.com/user-attachments/assets/ea3ac09f-bb29-4adb-83d5-f12c7aa15c8a)


## roothider (CONTRIBUTOR) — 2024-09-12T15:22:35Z

> It seems like the queue tab is fixed now but the search bar still breaks ![IMG_1101](https://private-user-images.githubusercontent.com/44266242/366931254-ea3ac09f-bb29-4adb-83d5-f12c7aa15c8a.jpeg?jwt=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJnaXRodWIuY29tIiwiYXVkIjoicmF3LmdpdGh1YnVzZXJjb250ZW50LmNvbSIsImtleSI6ImtleTUiLCJleHAiOjE3MjYxNTQ4MjMsIm5iZiI6MTcyNjE1NDUyMywicGF0aCI6Ii80NDI2NjI0Mi8zNjY5MzEyNTQtZWEzYWMwOWYtYmIyOS00YWRiLTgzZDUtZjEyYzdhYTE1YzhhLmpwZWc_WC1BbXotQWxnb3JpdGhtPUFXUzQtSE1BQy1TSEEyNTYmWC1BbXotQ3JlZGVudGlhbD1BS0lBVkNPRFlMU0E1M1BRSzRaQSUyRjIwMjQwOTEyJTJGdXMtZWFzdC0xJTJGczMlMkZhd3M0X3JlcXVlc3QmWC1BbXotRGF0ZT0yMDI0MDkxMlQxNTIyMDNaJlgtQW16LUV4cGlyZXM9MzAwJlgtQW16LVNpZ25hdHVyZT0xYzEzZTQzNWNhOTZiY2ZmNzRiMDkwMTI5YjlkNWI0MTNiZGZmZWJlMWVhMTg1NTQ1YmYxMGFhOThkNWY2YWQ4JlgtQW16LVNpZ25lZEhlYWRlcnM9aG9zdCZhY3Rvcl9pZD0wJmtleV9pZD0wJnJlcG9faWQ9MCJ9.N1CRzr-ABDsouJ9ScNjw8FzWZ2Nvgml97x9dpDlYtTM)

whats wrong with it?  can you take a video?

## TomerGamerTV (NONE) — 2024-09-12T20:00:57Z

Here

https://github.com/user-attachments/assets/3c89dfe4-eb57-40b8-89e4-4e40ab26b513



## TomerGamerTV (NONE) — 2024-09-12T20:01:38Z

Also I tried installing the iGameGod app and I got this weird log (it also took some time to install)

`Reading package lists...
Building dependency tree...
Reading state information...
The following packages were automatically installed and are no longer required:
  arpoison libnet9 libpcapa network-cmds p7zip unrar unzip ws.hbang.alderis
  zip
Use 'apt autoremove' to remove them.
The following NEW packages will be installed:
  com.gamegod.igg.rootless
0 upgraded, 1 newly installed, 0 to remove and 55 not upgraded.
After this operation, 206 MB of additional disk space will be used.
Selecting previously unselected package com.gamegod.igg.rootless.
(Reading database ... 12645 files and directories currently installed.)
Preparing to unpack .../com.gamegod.igg.rootless_0.4.3_iphoneos-arm64e.deb ...
Unpacking com.gamegod.igg.rootless (0.4.3) ...
Setting up com.gamegod.igg.rootless (0.4.3) ...
Rootless
No matching processes were found
Processing triggers for org.coolstar.sileo (2.5-15) ...
Processing triggers for uikittools (2.1.6-2) ...
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Error: sizeofcmds is not a multiple of 8.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Error: sizeofcmds is not a multiple of 8.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x3f0.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x544.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x258.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x324.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Ignoring unknown command: 0x3ac.
Error: sizeofcmds is not a multiple of 8.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Ignoring unknown command: 0x4bc.
Updating Icon Cache
`

## roothider (CONTRIBUTOR) — 2024-09-12T22:17:38Z

the package need to be update

## roothider (CONTRIBUTOR) — 2024-09-12T22:20:42Z

> Here
> 
>  RPReplay_Final1726166266.mp4

I still don't understand what's going on

And why is your search bar in the middle of the screen instead of on the left?

And I assume your system language is set to Hebrew, and you changed the app language in Sileo, right?

## TomerGamerTV (NONE) — 2024-09-12T22:25:53Z

Yea my system language is it Hebrew, and I didn’t change any settings in
Sileo…

And that’s exactly what I’m asking why the search bar is bugged…
On Fri, 13 Sep 2024 at 1:21 roothider ***@***.***> wrote:

> Here
>
> RPReplay_Final1726166266.mp4
>
> I still don't understand what's going on
>
> And why is your search bar in the middle of the screen instead of on the
> left?
>
> And I assume your system language is set to Hebrew, and you changed the
> app language in Sileo, right?
>
> —
> Reply to this email directly, view it on GitHub
> <https://github.com/roothide/Bootstrap/issues/276#issuecomment-2347342392>,
> or unsubscribe
> <https://github.com/notifications/unsubscribe-auth/AKRXGAWYTZJPOBNQQNALZQDZWIHU7AVCNFSM6AAAAABN223ZNCVHI2DSMVQWIX3LMV43OSLTON2WKQ3PNVWWK3TUHMZDGNBXGM2DEMZZGI>
> .
> You are receiving this because you authored the thread.Message ID:
> ***@***.***>
>


## roothider (CONTRIBUTOR) — 2024-09-13T01:57:55Z

Can you describe in detail what is wrong with your search bar? I don't see any functional issues in your video (except that it is not displayed on the left).  

and check language setting in Sileo->Featured Page-> Your personal Icon on the left-top ->Settings->Language



## TomerGamerTV (NONE) — 2024-09-13T07:24:22Z

My language is set to English, and the issue is the search bar keeps
randomly glitching out. As you can see in the video I had to click on a
random spot to start writing again and the cancel or X buttons won’t work

On Fri, 13 Sep 2024 at 4:58 roothider ***@***.***> wrote:

> Can you describe in detail what is wrong with your search bar? I don't see
> any functional issues in your video (except that it is not displayed on the
> left).
>
> and check language setting in Sileo->Featured Page-> Your personal Icon on
> the left-top ->Settings->Language
>
> —
> Reply to this email directly, view it on GitHub
> <https://github.com/roothide/Bootstrap/issues/276#issuecomment-2347893183>,
> or unsubscribe
> <https://github.com/notifications/unsubscribe-auth/AKRXGAUJFIP7EECANKXFKZDZWJBDRAVCNFSM6AAAAABN223ZNCVHI2DSMVQWIX3LMV43OSLTON2WKQ3PNVWWK3TUHMZDGNBXHA4TGMJYGM>
> .
> You are receiving this because you authored the thread.Message ID:
> ***@***.***>
>


## roothider (CONTRIBUTOR) — 2024-09-13T14:24:19Z

> My language is set to English, and the issue is the search bar keeps randomly glitching out. As you can see in the video I had to click on a random spot to start writing again and the cancel or X buttons won’t work
> […](#)
> On Fri, 13 Sep 2024 at 4:58 roothider ***@***.***> wrote: Can you describe in detail what is wrong with your search bar? I don't see any functional issues in your video (except that it is not displayed on the left). and check language setting in Sileo->Featured Page-> Your personal Icon on the left-top ->Settings->Language — Reply to this email directly, view it on GitHub <[#276 (comment)](https://github.com/roothide/Bootstrap/issues/276#issuecomment-2347893183)>, or unsubscribe <https://github.com/notifications/unsubscribe-auth/AKRXGAUJFIP7EECANKXFKZDZWJBDRAVCNFSM6AAAAABN223ZNCVHI2DSMVQWIX3LMV43OSLTON2WKQ3PNVWWK3TUHMZDGNBXHA4TGMJYGM> . You are receiving this because you authored the thread.Message ID: ***@***.***>

Do you mean you set the system language to English or the language of the sileo app to English?

Does this bug occur every time or does it only occur randomly after certain operations?

## TomerGamerTV (NONE) — 2024-09-13T22:07:58Z

My system is in Hebrew and the app is in English.

and this glitch occurs like 90% of the time when I search for something, open the tweak/leave that tab and return

## roothider (CONTRIBUTOR) — 2024-09-13T22:53:16Z

> My system is in Hebrew and the app is in English.
> 
> and this glitch occurs like 90% of the time when I search for something, open the tweak/leave that tab and return

can you try this to see if it works:
1: disable tweak injection in the settings of Bootstrap
2: relaunch sileo app


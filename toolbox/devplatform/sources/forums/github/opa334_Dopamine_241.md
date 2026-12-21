# Cannot jailbreak with tweak injection

Source: https://github.com/opa334/Dopamine/issues/241
State: closed · opened 2023-08-10T11:25:36Z by Aberdyfi
Relevant rules: TWEAK-SCHEMES-IOS15

## Issue (Aberdyfi)

Device: iPad Pro (12.9in, 5th Gen) running iPadOS 15.4.1
First of all, thanks for this amazing software! It is the most exciting project I have ever seen on iPhone/iPad! 
My issue is this. Originally I had installed Dopamine 1.1 without any issues. Now I am trying to upgrade to Dopamine 1.1.4. Dopamine bootstraps with high reliability, but the jailbreak always fails when "Tweak Injection" is enabled in Settings and pretty much always succeeds when it is disabled. I noticed that ElleKit Tweak Injection was not installed, so I installed it in the jailbroken state. But jailbreak still fails when "Tweak Injection" is enabled.
If I am the only person with this issue, then the following information may be relevant. When I was using Dopamine 1.1, I installed just one tweak, namely ichitaso's OTADisabler. 
I'd be happy to supply any further information needed.


## opa334 (OWNER) — 2023-08-10T13:26:06Z

Afaik this happens when you have an app that's installed both in TrollStore and by Dopamine, maybe you have Sileo or Zebra installed in TrollStore?

## Aberdyfi (NONE) — 2023-08-10T14:21:32Z

Aha! When I installed Dopamine 1.1, I believe that I initially installed Filza (and possibly also Apps Manager) from the BigBoss Repository. I then realised that TIGI Software was offering an ipa for TrollStore, which seemed a better solution. I would hope that I would have had the sense to uninstall Filza (and Apps Manager) from Sileo before installing them using Trollstore, but hope springs eternal. Whatever the truth of my hopes, everything was working fine under Dopamine 1.1 once I had finished (except possibly that I may not have tried re-jailbreaking).
Right now, I have only three apps in TrollStore: Dopamine, Apps Manager & Filza. Sileo does not report either Apps Manager or Filza as being installed, either through BigBoss or through TIGI Software's own repository.
I do not think that it would have occurred to me to install Sileo or Zebra through TrollStore. Certainly the only ipa files in my downloads folder are for Apps Manager & Filza. 

## taavaar (NONE) — 2023-08-27T14:32:43Z

I’ve the same iPad Pro, the same iOS version and the same issue.
Have zero apps installed through dopamine. Older version worked like a charm but now nothing works with tweak enabled. And hints? Tks

## n4-1m (NONE) — 2023-09-14T09:48:23Z

Anyone solved this issue ? I have the same problem but haven't installed anything jailbreak related on trollstore 

## taavaar (NONE) — 2023-09-14T12:11:56Z

Nope, tryied older versions of dopamine, uninstalled all my sideloaded apps, can´t jb yet.

## n4-1m (NONE) — 2023-09-14T20:15:33Z

That's a shame...only dopamine 1.1 working for me now so I'll stay on it until it's fixed.
@opa334 Do you think the M1 IPad might have an issue with the newer versions of dopamine ?

## opa334 (OWNER) — 2023-09-14T20:58:18Z

> That's a shame...only dopamine 1.1 working for me now so I'll stay on it until it's fixed. @opa334 Do you think the M1 IPad might have an issue with the newer versions of dopamine ?

M1 iPad works fine, just the success rate of the exploit is low but it's the same on all versions

## taavaar (NONE) — 2023-09-15T13:21:28Z

@opa334 so it´s worth to try how many times, on your experience? I´ve tryied a dozen times in a row, no success... Will try from 1.0 again. TIR

## Aberdyfi (NONE) — 2023-09-15T14:27:37Z

Just trying to tie the various strands of discussion together. On my iPad Pro (12.9in, 5th Gen) running iPadOS 15.4.1:

With Dopamine 1.1, it is possible to jailbreak **with** Tweak Injection without difficulty. Works essentially every time. (I just double checked this this morning.) It would be great to get [taavaar](https://github.com/taavaar)'s input on this too.

With Dopamine 1.1.6, it is possible to jailbreak **without** Tweak Injection without difficulty. But so far I have never succeeded in jailbreaking with Tweak injection. The feedback from the log varies slightly, but the main message is that some kind of failure occurs when the final Reboot Userspace takes place. I.e. we go into the userspace reboot, there is an abnormally long delay, and the device emerges having done a full reboot. I will try to locate the log in the file system.

[@opa334 ](https://github.com/opa334) When you say all versions, do you mean that all versions of devices? (I ask because I am definitely getting different experience with different versions of Dopamine.)

## opa334 (OWNER) — 2023-09-15T16:05:14Z

> @opa334 so it´s worth to try how many times, on your experience? I´ve tryied a dozen times in a row, no success... Will try from 1.0 again. TIR

There is zero reason to use anything but 1.1.6

## taavaar (NONE) — 2023-09-15T16:08:29Z

I know, but previous version (I can´t remember which one) worked like a charm, so I thought about trying from the beginning. 
Although this may take a long time... well, perhaps I´ll insist on 1.1.6 a couple times.

## opa334 (OWNER) — 2023-09-15T16:12:55Z

There was never a version where it "worked like a charm", M1 support was highly unreliable all along...

## taavaar (NONE) — 2023-09-15T16:14:12Z

I meant... it worked great, minor issues 

## n4-1m (NONE) — 2023-09-15T20:03:40Z

> Just trying to tie the various strands of discussion together. On my iPad Pro (12.9in, 5th Gen) running iPadOS 15.4.1:
> 
> 
> 
> With Dopamine 1.1, it is possible to jailbreak **with** Tweak Injection without difficulty. Works essentially every time. (I just double checked this this morning.) It would be great to get [taavaar](https://github.com/taavaar)'s input on this too.
> 
> 
> 
> With Dopamine 1.1.6, it is possible to jailbreak **without** Tweak Injection without difficulty. But so far I have never succeeded in jailbreaking with Tweak injection. The feedback from the log varies slightly, but the main message is that some kind of failure occurs when the final Reboot Userspace takes place. I.e. we go into the userspace reboot, there is an abnormally long delay, and the device emerges having done a full reboot. I will try to locate the log in the file system.
> 
> 
> 
> [@opa334 ](https://github.com/opa334) When you say all versions, do you mean that all versions of devices? (I ask because I am definitely getting different experience with different versions of Dopamine.)

@Aberdyfi describes perfectly my situation. Dopamine 1.1 100% success rate on my m1 iPad but i think ever since 1.1.4 no success unless I'm turning off tweak injection. I've tried all versions since then up until 1.1.6 and still nothing.

Our experiences seem to suggest that between 1.1 and the newest versions, something has changed but what ? I can't tell.

## opa334 (OWNER) — 2023-09-15T21:24:19Z

> > Just trying to tie the various strands of discussion together. On my iPad Pro (12.9in, 5th Gen) running iPadOS 15.4.1:
> > With Dopamine 1.1, it is possible to jailbreak **with** Tweak Injection without difficulty. Works essentially every time. (I just double checked this this morning.) It would be great to get [taavaar](https://github.com/taavaar)'s input on this too.
> > With Dopamine 1.1.6, it is possible to jailbreak **without** Tweak Injection without difficulty. But so far I have never succeeded in jailbreaking with Tweak injection. The feedback from the log varies slightly, but the main message is that some kind of failure occurs when the final Reboot Userspace takes place. I.e. we go into the userspace reboot, there is an abnormally long delay, and the device emerges having done a full reboot. I will try to locate the log in the file system.
> > [@opa334 ](https://github.com/opa334) When you say all versions, do you mean that all versions of devices? (I ask because I am definitely getting different experience with different versions of Dopamine.)
> 
> @Aberdyfi describes perfectly my situation. Dopamine 1.1 100% success rate on my m1 iPad but i think ever since 1.1.4 no success unless I'm turning off tweak injection. I've tried all versions since then up until 1.1.6 and still nothing.
> 
> Our experiences seem to suggest that between 1.1 and the newest versions, something has changed but what ? I can't tell.

If it works when tweak injection is disabled then it's not exploit unreliability and has nothing to do with the fact you're running on M1. That issue is when it panics instantly, you all need to start describing the issue better... Again as I already explained this is either
1. You having an app installed in TrollStore that's also installed by Dopamine
2. You having installed a broken tweak

## Aberdyfi (NONE) — 2023-10-01T19:59:12Z

I would really appreciate some guidance. Based on my programming experience (I have no experience at all as a developer), I think that the only way to isolate the problem would be to start with a completely clean sheet and introduce one app/tweak at a time. (I only really have three apps/tweaks anyway: the app Filza, the app Apps Manager and the tweak OTADisabler.) 

So what I need to understand is: what constitutes a clean sheet in this setting? Is it enough to do a factory reset? Will that get rid of any traces of: 
1. My initial installation of Filza and Apps Manager via Sileo.
2. OTADisabler.
3. Dopamine itself. (I believe that the method of installation changed slightly at some point, possibly with the introduction of 1.1.3, meaning that there could be two slightly different sets of installation files to consider.)

## n4-1m (NONE) — 2023-10-23T12:24:00Z

1.1.8 still having the same issues, i think we should enable logs when we jailbreak and screenshot the results to better help the developers fix the problem.
Personally I'm still on dopamine 1.1 and that's working like a charm.

## opa334 (OWNER) — 2023-10-23T17:55:44Z

So 1.1.3 works, but 1.1.4 does not? I have reuploaded the 1.1.3 TIPA, please confirm



## Aberdyfi (NONE) — 2023-10-23T18:18:24Z

Thanks for this! I'll try to determine exactly when in the sequence tweak injection stops working. It would be great if [@n4-1m](https://github.com/n4-1m) could join in, because we might have slightly different histories on our tablets, leading to different outcomes.

## opa334 (OWNER) — 2023-10-23T18:57:53Z

> Upload.from.GitHub.for.iOS.MOV

I'm fairly sure that's a 1.1.3 bug that was fixed in a later version...

What device is this? A14?

## opa334 (OWNER) — 2023-10-23T19:37:40Z

The logs are completely irrelevant unfortunately. KFD probably doesn't work due to these iPads having way too much RAM. 

So 1.1.9 gets stuck on blackscreen, then panics? Can you send a panic log (Settings -> Privacy -> Analytics -> Analytics Data), send me the bottom-most panic log right after it restarted after showing "Rebooting Userspace".

## Aberdyfi (NONE) — 2023-10-23T19:52:44Z

Preliminary result: 1.1.2 works: does allow tweak injection.

How do I identify a panic log? (Does it say panic in the title somewhere?)

## Aberdyfi (NONE) — 2023-10-23T20:09:46Z

Preliminary result: 1.1.3 does not work: tweak injection induces panic.

I have identified the panic logs and will not try to make a clean run with a new log.

## Aberdyfi (NONE) — 2023-10-23T20:26:07Z

Here is the experience with 1.1.3. My approach was to jailbreak without tweak injection and then to add tweak injection (which induces a userspace reboot). On both trials, I only succeeded in jailbreaking on the second attempt. When I then altered Settings in Dopamine to ask for tweak injection, there was a userspace reboot followed by a panic. Here is the log from the second attempt: 
[panic-full-2023-10-23-211344.000.ips.json](https://github.com/opa334/Dopamine/files/13078869/panic-full-2023-10-23-211344.000.ips.json)


## opa334 (OWNER) — 2023-10-23T20:30:27Z

> Here is the experience with 1.1.3. My approach was to jailbreak without tweak injection and then to add tweak injection (which induces a userspace reboot). On both trials, I only succeeded in jailbreaking on the second attempt. When I then altered Settings in Dopamine to ask for tweak injection, there was a userspace reboot followed by a panic. Here is the log from the second attempt: [panic-full-2023-10-23-211344.000.ips.json](https://github.com/opa334/Dopamine/files/13078869/panic-full-2023-10-23-211344.000.ips.json)

Hm now that panic is interesting... Just wondering... how many apps do you have installed on your device?

## Aberdyfi (NONE) — 2023-10-23T20:32:01Z

About 40 in total, I think.

## Aberdyfi (NONE) — 2023-10-23T20:34:00Z

34 *not* including Apple apps

## opa334 (OWNER) — 2023-10-23T20:35:06Z

Hm that's not quite enough to be an issue...

So the issue is that apparently launchd is exceeding it's jetsam memory limit, which causes the system to kill it and panic.

I'm unsure what could cause this honestly. There must be some sort of memory leak.

## opa334 (OWNER) — 2023-10-23T20:41:25Z

Please also send the panic from 1.1.9 just to be sure...

## Aberdyfi (NONE) — 2023-10-23T20:53:22Z

Here is the log for 1.1.9. 
[panic-full-2023-10-23-214859.000.ips.json](https://github.com/opa334/Dopamine/files/13079074/panic-full-2023-10-23-214859.000.ips.json)


## opa334 (OWNER) — 2023-10-23T21:17:16Z

Please test this build:
https://www.mediafire.com/file/j7oaytxaoqx56hr/Dopamine_Test_Build.tipa/file

I did end up finding a few issues and one minor memory leak, but I'm not sure whether that would have been enough to cause the panic.

## Aberdyfi (NONE) — 2023-10-23T21:41:17Z

Unfortunately, there is still the issue. I will attach two logs. Basically, the first jailbreak fails, apparently inducing a panic. The second seems to succeed. But when I change settings to tweak injection, and dopamine triggers a userspace reboot, I get a second panic. 

Panic on first jailbreak:
[panic-full-2023-10-23-223413.000.ips.json](https://github.com/opa334/Dopamine/files/13079387/panic-full-2023-10-23-223413.000.ips.json)

Panic on trying for tweak injection:
[panic-full-2023-10-23-223619.000.ips.json](https://github.com/opa334/Dopamine/files/13079390/panic-full-2023-10-23-223619.000.ips.json)


## Aberdyfi (NONE) — 2023-10-23T21:41:37Z

I am going to sign off for now. Long day tomorrow!

## opa334 (OWNER) — 2023-10-23T21:49:16Z

Yeah not fixed then. But I also wasn't really expecting it to be fixed, debugging this will be hard :/

## opa334 (OWNER) — 2023-10-23T22:32:23Z

I have reuploaded 1.1, 1.1.1 and 1.1.2.

Please give me a rundown of which versions work and which don't.

## n4-1m (NONE) — 2023-10-23T22:44:35Z

![image](https://github.com/opa334/Dopamine/assets/102061539/24784278-8ee4-4757-b4f1-31c786a0e186)

![image](https://github.com/opa334/Dopamine/assets/102061539/3ac98ffe-4eef-42fe-9a88-c81b9cc262c6)

Can confirm jailbreaking works up to 1.1.2 

So 1.1 up to 1.1.2 works

1.1.3 jailbreak fails 

I wasn't able to find the logs in settings but, something changed between 1.1.2 and 1.1.3 

## taavaar (NONE) — 2023-10-24T00:06:36Z

Can confirm jailbreaking working from 1.1 up to 1.1.2 here too. Tryied all newer versions dozens of times for several days, even 1.1.9 today not works 

## Aberdyfi (NONE) — 2023-10-24T05:55:18Z

> I wasn't able to find the logs in settings but, something changed between 1.1.2 and 1.1.3

[@n4-1m](https://github.com/n4-1m) If your iPad is the same as mine, you open Settings, scroll down to Privacy, In Privacy, at the bottom, you will find "Analytics and improvements". Open that to find "Analytics Data". There you pull down to get a search box and type in "panic". The resulting logs are nicely numbered by date and time, so it pays to keep careful track of the timing of any trial so that you can find the corresponding log effortlessly.

## Aberdyfi (NONE) — 2023-10-24T05:58:38Z

[@n4-1m](https://github.com/n4-1m) Aha! You may need to enable "Share iPad Analytics" in "Analytics and Improvements". (I see that I have it enabled. More luck than judgment there, I think.)

## opa334 (OWNER) — 2023-10-24T11:43:29Z

https://www.mediafire.com/folder/r0jn4a2sghiyd/Dopamine_Test_Builds

Please test all the builds in this folder and report back which work and which don't.

## taavaar (NONE) — 2023-10-24T12:02:17Z

As soon as I get some time I´ll test too and post the results. Thanks!

## Aberdyfi (NONE) — 2023-10-24T14:38:50Z

Here are some results. I'll do one comment per trial.
# 1(05e5d).tipa
Tweak injection disabled
Initial jailbreak. Does not ask for mobile password.  Restarts machine in unjailbroken state.
Second jailbreak succeeds
Enable tweak injection
Userspace reboot succeeds
Collect log(s) (1 in this case)
Shutdown, restart, remove jailbreak (first in Dopamine, then in Trollstore), reboot

[panic-full-2023-10-24-145612.0002.ips.json](https://github.com/opa334/Dopamine/files/13116935/panic-full-2023-10-24-145612.0002.ips.json)


## Aberdyfi (NONE) — 2023-10-24T14:39:53Z

# 2(08a00).tipa
Tweak injection disabled
Initial jailbreak. Does not ask for mobile password.  Restarts machine in unjailbroken state.
Disable tweak injection again
Second jailbreak succeeds
Enable tweak injection
Userspace reboot succeeds
Collect log(s) (1 in this case)
Shutdown, restart, remove jailbreak (first in Dopamine, then in Trollstore), reboot
[panic-full-2023-10-24-151142.000.ips.json](https://github.com/opa334/Dopamine/files/13116941/panic-full-2023-10-24-151142.000.ips.json)


## Aberdyfi (NONE) — 2023-10-24T14:41:04Z

# 3(c01557).tipa
Tweak injection disabled
Initial jailbreak. Does not ask for mobile password.  Restarts machine in unjailbroken state. Have to refresh app registrations.
Disable tweak injection again
Second jailbreak succeeds
Enable tweak injection
Userspace reboot fails
Collect log(s) (2 in this case)
Shutdown, restart & remove jailbreak (first in Dopamine, then in Trollstore), reboot
[panic-full-2023-10-24-152208.000.ips.json](https://github.com/opa334/Dopamine/files/13116958/panic-full-2023-10-24-152208.000.ips.json)
[panic-full-2023-10-24-152613.000.ips.json](https://github.com/opa334/Dopamine/files/13116969/panic-full-2023-10-24-152613.000.ips.json)


## Aberdyfi (NONE) — 2023-10-24T14:42:15Z

# 4(f513b9).tipa
Tweak injection disabled
Initial jailbreak. Does not ask for mobile password.  Restarts machine in unjailbroken state. 
Disable tweak injection again
Second jailbreak succeeds
Enable tweak injection
Userspace reboot fails
Collect log(s) (2 in this case)
[panic-full-2023-10-24-153409.000.ips.json](https://github.com/opa334/Dopamine/files/13117041/panic-full-2023-10-24-153409.000.ips.json)
[panic-full-2023-10-24-153551.000.ips.json](https://github.com/opa334/Dopamine/files/13117043/panic-full-2023-10-24-153551.000.ips.json)


## opa334 (OWNER) — 2023-10-24T16:31:19Z

After carefully reviewing the changes of build 3, there is only one thing that could cause this issue. Test this build.

https://www.mediafire.com/file/np805sya20kup48/Dopamine_New.tipa/file

If this one does not work, then it means the PPLRW solution added in 1.1.3 is flawed and I need to revert it :(.

## Aberdyfi (NONE) — 2023-10-24T16:53:06Z

My understanding is that this works, in the sense that I only get one panic log and I do end up with tweak injection enabled. Log is at the end of the comment.

# DopamineNew.tipa
Tweak injection disabled
Initial jailbreak. Does not ask for mobile password.  Restarts machine in unjailbroken state.
Second jailbreak succeeds
Enable tweak injection
Userspace reboot succeeds
Collect log(s) (1 in this case)
[panic-full-2023-10-24-174504.000.ips.json](https://github.com/opa334/Dopamine/files/13121700/panic-full-2023-10-24-174504.000.ips.json)


## taavaar (NONE) — 2023-10-24T16:59:23Z

@Aberdyfi have you tryied with tweak injection enabled?

## Aberdyfi (NONE) — 2023-10-24T17:04:42Z

Not directly, no. I have been jailbreaking first and then enabling tweak injection in a *third* round, in the sense that two rounds are necessary to get the initial jailbreak. I wanted to isolate the problem. (I suspect that jailbreaking directly with tweak injection enabled simply does automatically what I am doing manually, at least in the second round. I did not want to mess up the first round.)

## opa334 (OWNER) — 2023-10-24T17:09:28Z

The reason why jailbreaking without tweak injection works is because it doesn't do a userspace reboot, you do not need to test that.

Anyways I'm glad this works, although I still find it a bit weird... I guess I will have to check whether it causes any regressions on other devices

## n4-1m (NONE) — 2023-10-24T17:46:16Z

> After carefully reviewing the changes of build 3, there is only one thing that could cause this issue. Test this build.
> 
> 
> 
> https://www.mediafire.com/file/np805sya20kup48/Dopamine_New.tipa/file
> 
> 
> 
> If this one does not work, then it means the PPLRW solution added in 1.1.3 is flawed and I need to revert it :(.

Can confirm that this new build works !
Don't know what you did but i appreciate the work.      @Aberdyfi i managed to find the logs, thought it was in the dopamine settings at first, that's why.
If you need me to send logs for the new Dopamine let me know.
Do you recommend staying on this updated version or wait for a publicly available one ?


## opa334 (OWNER) — 2023-10-24T18:51:04Z

Fixed in 1.1.10.

## taavaar (NONE) — 2023-10-24T23:35:47Z

Confirmed 1.1.10 jailbreaking with tweaks enabled, Thanks a lot!!!

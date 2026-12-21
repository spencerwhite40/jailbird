# Download Mode Timed Out

Source: https://github.com/palera1n/palera1n/issues/494
State: closed · opened 2024-09-25T14:32:21Z by skyline69
Relevant rules: TWEAK-SCHEMES-IOS15

## Issue (skyline69)

### Device

iPad (6th Generation) (32GB)

### Version

iPadOS 17.7

### Passcode?

- [X] Passcode is enabled.

### Start going into detail..

# Download mode timed out?
### Details
- I am using a **USB-A** to Lightning cable via a USB-hub
- Running on a M2 MacBook Air (MacOS Sequoia 15.0)

## The Error
> Note: I have a stable internet connection

After DFU mode gets disconnected on the device I get the following error:
```
 - [09/25/24 16:17:34] <Error>: Timed out waiting for download mode (error code: -status_exploit_timeout_error)
 ```
 Command executed: `palera1n -l`
Entire Console Output:
```
#
# palera1n: v2.0.2
#
# ========  Made by  =======
# Made by: Nick Chan, Ploosh, Khcrysalis, Mineek, staturnz, kok3shidoll, HAHALOSAH
# ======== Thanks to =======
# Thanks to: llsc12, Nebula, Lrdsnow, nikias (libimobiledevice),
# checkra1n team (Siguza, axi0mx, littlelailo et al.),
# Procursus Team (Hayden Seay, Cameron Katri, Keto et.al)
# ==========================

 - [09/25/24 16:16:49] <Info>: Waiting for devices
 - [09/25/24 16:16:49] <Info>: Entering recovery mode
 - [09/25/24 16:17:00] <Info>: Press Enter when ready for DFU mode

Hold home + power button (0)
Hold home button (3)
 - [09/25/24 16:17:12] <Info>: Device entered DFU mode successfully
 - [09/25/24 16:17:13] <Info>: About to execute checkra1n
#
# Checkra1n 0.1337.3
#
# Proudly written in nano
# (c) 2019-2023 Kim Jong Cracks
#
#========  Made by  =======
# argp, axi0mx, danyl931, jaywalker, kirb, littlelailo, nitoTV
# never_released, nullpixel, pimskeks, qwertyoruiop, sbingner, siguza
#======== Thanks to =======
# haifisch, jndok, jonseals, xerub, lilstevie, psychotea, sferrini
# Cellebrite (ih8sn0w, cjori, ronyrus et al.)
#==========================

 - [09/25/24 16:17:13] <Verbose>: Starting thread for Apple TV 4K Advanced board
 - [09/25/24 16:17:13] <Info>: Waiting for DFU mode devices
 - [09/25/24 16:17:13] <Verbose>: DFU mode device found
 - [09/25/24 16:17:13] <Info>: Checking if device is ready
 - [09/25/24 16:17:13] <Verbose>: Attempting to perform checkm8 on 8010 11
 - [09/25/24 16:17:13] <Info>: Setting up the exploit
 - [09/25/24 16:17:13] <Verbose>: == checkm8 setup stage ==
 - [09/25/24 16:17:13] <Verbose>: Entered initial checkm8 state after 1 steps
 - [09/25/24 16:17:13] <Verbose>: Stalled input endpoint after 1 steps
 - [09/25/24 16:17:14] <Verbose>: DFU mode device disconnected
 - [09/25/24 16:17:14] <Verbose>: DFU mode device found
 - [09/25/24 16:17:14] <Verbose>: == checkm8 trigger stage ==
 - [09/25/24 16:17:14] <Info>: Checkmate!
 - [09/25/24 16:17:14] <Verbose>: Device should now reconnect in download mode
 - [09/25/24 16:17:14] <Verbose>: DFU mode device disconnected
 - [09/25/24 16:17:34] <Error>: Timed out waiting for download mode (error code: -status_exploit_timeout_error)
```

### Familiarity with palera1n

- [ ] I am familiar with palera1n and how to use it!

### Familiarity with CLI

- [X] I am familiar with the command-line!

## sr0lle (NONE) — 2024-09-27T19:05:22Z

I'm facing exactly the same issue with a ATV4k (1st gen) on tvOS 18.0 using a DCSD cable and a Golden Eye cable[^1]. 

[^1]: Both the cables worked when jailbreaking another ATV4K 1st gen on tvOS13.4 with checkr1an 0.12.4.

## Informatique75015 (NONE) — 2024-09-27T19:28:58Z

Hi Guys, 

I've just come across your problem because I've just jailbroken my iPad A1652.
I tested the Rootless method: palera1n -l 
As a result, I got the error TimeOut blocked in command line 4 or 5 lines on the ipad.

I tried something before turning it off and it worked : ) (I hope for you too) 

I left the iPad on the apple with the command lines. I disconnected and reconnected the cable
and in my terminal I ran the “Rootful” command: palera1n -f
and all is good. 

Have a nice evening.

## skyline69 (NONE) — 2024-09-28T00:04:26Z

I don't know why, but it recognizes it as an Apple TV I guess, look at here:
` - [09/25/24 16:17:13] <Verbose>: Starting thread for Apple TV 4K Advanced board`

## claration (MEMBER) — 2024-09-28T02:33:16Z

> I don't know why, but it recognizes it as an Apple TV I guess, look at here: ` - [09/25/24 16:17:13] <Verbose>: Starting thread for Apple TV 4K Advanced board`

Ignore that, its not relevant.

## sr0lle (NONE) — 2024-09-28T14:00:31Z

> I'm facing exactly the same issue with a ATV4k (1st gen) on tvOS 18.0 using a DCSD cable and a Golden Eye cable[1](#user-content-fn-1-6c3aeadfc31f7c880fd7e5d896549ff6).
> 
> ## Footnotes
> 1. Both the cables worked when jailbreaking another ATV4K 1st gen on tvOS13.4 with checkr1an 0.12.4. [↩](#user-content-fnref-1-6c3aeadfc31f7c880fd7e5d896549ff6)

I gave it another shot with my RaspberryPi to see if the time-out was because of my USB-A-to-USB-C adapter, but sadly, it’s still the same.

## skyline69 (NONE) — 2024-09-29T16:42:54Z

@khcrysalis do you maybe have an idea on what's going on here?

## tgrtyrvthrvt (NONE) — 2024-10-12T15:36:06Z

upgrade tweaks and restart both of device and pc

## skyline69 (NONE) — 2024-10-13T00:28:46Z

What do you mean with "tweaks"?

## SavvyRat (NONE) — 2024-10-22T06:32:41Z

Any progress about this issue? Facing the same problem, on Nobara Linux 40 GNOME 46.

## claration (MEMBER) — 2024-10-22T07:25:34Z

No progress as its out of our control.

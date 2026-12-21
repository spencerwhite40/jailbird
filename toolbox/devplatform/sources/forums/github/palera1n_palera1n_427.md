# no "SMS" or iMessage can be received or sent

Source: https://github.com/palera1n/palera1n/issues/427
State: closed · opened 2024-06-07T15:21:08Z by MysteryWorld2020
Relevant rules: TWEAK-SCHEMES-IOS15

## Issue (MysteryWorld2020)

### Device

iPhone X

### Version

iOS 16.7.8

### Passcode?

- [ ] Passcode is enabled.

### Start going into detail..

i just updated my iPhone X to iOS 16.7.8, and jailbreak it using "v2.0.0 beta 9 Update." Ever since, i can't receive SMS messages, nor able to send any. For example, i don't get the verification code (for any 2-step verification website/app). What have changed? or what should i do? because i can't log-in to important apps/websites. Please be informed that i use the "rootfull" version. However, as soon i have switched to "rootless" the problem is gone!

### Familiarity with palera1n

- [X] I am familiar with palera1n and how to use it!

### Familiarity with CLI

- [X] I am familiar with the command-line!

## hg13bs (CONTRIBUTOR) — 2024-06-08T12:27:09Z

hm so my rootless suggestion worked, but I'll take a wild guess it's because of the iOS update that broke your rootful partition.

## MysteryWorld2020 (NONE) — 2024-06-11T11:45:59Z

Yes, the “rootless” option has fixed problem, however, most of my tweaks can’t be installed, because they are not rootless compatible. Is there any possibility that I can go back to rootfull? (With a fix of the messages issue)

## hg13bs (CONTRIBUTOR) — 2024-06-11T15:40:31Z

try using derootifier to install those rootful tweaks on rootless

## hg13bs (CONTRIBUTOR) — 2024-06-11T15:41:09Z

may not always work on every tweak but worth a shot

## MysteryWorld2020 (NONE) — 2024-06-16T01:58:28Z

respectfully, my main reason of creating this post, is if you ever going to issue a new version/update for "palera1n - rootfull," please consider a fix for this problem. thank you in advance.

## brandon-fryslie (NONE) — 2024-09-07T19:05:11Z

I can't imagine it's recommended to not only jailbreak your primary phone with rootful jb, but then to also upgrade it to a new iOS version.  Apple patches the bugs that allow jailbreaks.  I would highly recommend not updating your phone if you manage to get everything working how you want it.

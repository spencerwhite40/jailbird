# Theos uses /usr/bin/ld instead of the ld in the toolchain (WSL)

Source: https://github.com/theos/theos/issues/528
State: closed · opened 2020-06-26T11:57:39Z by Muirey03
Relevant rules: ARCH-32BIT-END, LANG-SWIFT-FLOOR

## Issue (Muirey03)

What are the steps to reproduce this issue?
-------------------------------------------
1. Install a toolchain that uses `arm64-apple-darwin14-` for binary prefixes
2. Attempt to compile a tweak
3. Observe the error `/usr/bin/ld: unrecognised emulation mode: ultiply_defined`

What happens?
-------------
The `ld` binary in `/usr/bin` is used instead of the binary at `$THEOS/toolchain/linux/iphone/bin/arm64-apple-darwin14-ld`

What were you expecting to happen?
----------------------------------
The binary at `$THEOS/toolchain/linux/iphone/bin/arm64-apple-darwin14-ld` should be used instead.

Any other comments?
-------------------
This issue is fixed by removing the prefix (eg. `$THEOS/toolchain/linux/iphone/bin/ld`). This issue occurred after updating to the latest theos commit this morning (what was previously the `next` branch)

What versions of software are you using?
----------------------------------------
**Operating System:** WSL Debian

**Toolchain Version:** sbigner's Linux toolchain

**SDK Version:** 13.0


## SamHep0803 (NONE) — 2020-06-30T07:32:21Z

Can confirm and reproduce


## LukasErg (NONE) — 2020-07-01T07:10:21Z

same for me ... any way to "downgrade" theos?

## Muirey03 (NONE) — 2020-07-01T09:17:35Z

@electroniix As I said in the report, you just need to remove the prefixes, you don't need to downgrade theos.

## SamHep0803 (NONE) — 2020-07-01T14:16:23Z

@Muirey03 well i tried that and it made more issues :(

## seia-soto (NONE) — 2020-07-04T19:00:46Z

I am one of the newbies to the iOS tweak development and the issue had happened in my environment too.

```
OS: Ubuntu
Version: 18.04.3 LTS (Desktop)
Shell: Bash
```

To resolve the issue that theos using ld binary at `/usr/bin/ld` instead of `$THEOS/toolchain/linux/iphone/bin/arm64-apple-darwin14-ld`, I have created a temporal symlink to `/usr/bin` directory.

1. First, move the original old binary file

```sh
sudo mv /usr/bin/ld /usr/bin/ld.old
```

2. Create a symlink to `/usr/bin`

```sh
sudo ln -s $THEOS/toolchain/linux/iphone/bin/arm64-apple-darwin14-ld /usr/bin/ld
```

Or you can register the folder that customized `ld` binary to the path env variable by using your shell's configuration file. In my case, I use Ubuntu to start iOS tweak development, so, I can append the `PATH` variable in `.bashrc` (only in my project folder).

## Muirey03 (NONE) — 2020-07-04T19:33:31Z

@Seia-Soto That is not a good solution. As I have said, you can fix it by simply removing the prefixes from the binaries in `$THEOS/toolchain/linux/iphone/bin`.

## seia-soto (NONE) — 2020-07-05T09:40:04Z

This is temporal but to make sure for me, I just have found my way. Also, I would create an additional symlink in `$THEOS/toolchain/linux/iphone/bin`. I think you have already identified what is the problem. Thank you.

## LukasErg (NONE) — 2020-07-09T09:10:13Z

> @Seia-Soto That is not a good solution. As I have said, you can fix it by simply removing the prefixes from the binaries in `$THEOS/toolchain/linux/iphone/bin`.

Can you explain it further please? Which prefixes ? In which file?

## seia-soto (NONE) — 2020-07-09T09:32:54Z

@electroniix I want to reply to your question to deny my opinion myself and want to follow original opinion too.

In following gist you can see ‘find’ command that creates symlinks. In this case, as you can see the prefix is ‘arm64-apple-darwin14-‘. Also, if you download the latest version of Sam bingner’s toolchain, already there is no prefix. So, installing bingner’s toolchain will resolve this issue too.

https://gist.github.com/cbyrne/ffb790ff70311c17d23552b25fc54ac3

## LukasErg (NONE) — 2020-07-09T09:36:42Z

> @electroniix I want to reply to your question to deny my opinion myself and want to follow original opinion too.
> 
> In following gist you can see ‘find’ command that creates symlinks. In this case, as you can see the prefix is ‘arm64-apple-darwin14-‘. Also, if you download the latest version of Sam bingner’s toolchain, already there is no prefix. So, installing bingner’s toolchain will resolve this issue too.
> 
> https://gist.github.com/cbyrne/ffb790ff70311c17d23552b25fc54ac3

I used exactly those command lines, still same error...

## seia-soto (NONE) — 2020-07-09T09:41:33Z

In my case, installing correct ‘clang’ binaries from LLVM repository fixed many errors. (I skipped it very easily in the guide from wiki)

## caem1420 (NONE) — 2020-07-31T19:38:39Z




> @electroniix I want to reply to your question to deny my opinion myself and want to follow original opinion too.
> 
> In following gist you can see ‘find’ command that creates symlinks. In this case, as you can see the prefix is ‘arm64-apple-darwin14-‘. Also, if you download the latest version of Sam bingner’s toolchain, already there is no prefix. So, installing bingner’s toolchain will resolve this issue too.
> 
> https://gist.github.com/cbyrne/ffb790ff70311c17d23552b25fc54ac3

Same error i've tried and nothing seems to help


## seia-soto (NONE) — 2020-08-01T04:48:22Z

@caem1420 You might install incorrect dependencies while installing theos. Make sure you have added a valid LLVM repository from [apt.llvm.com](https://apt.llvm.org/).

## caem1420 (NONE) — 2020-08-01T23:42:26Z

@Seia-Soto That's what i did and still the same error

## kabiroberai (MEMBER) — 2020-10-31T23:34:46Z

While removing the prefix may be one solution, I have a feeling this is actually a regression introduced by 8771215f765e774bfefdacc6ddf0e151c2973d49. In particular, I just noticed the space after `call __exists,` here: https://github.com/theos/theos/blob/8771215f765e774bfefdacc6ddf0e151c2973d49/makefiles/targets/Linux/iphone.mk#L15
and here: https://github.com/theos/theos/blob/8771215f765e774bfefdacc6ddf0e151c2973d49/makefiles/targets/Linux/iphone.mk#L17
which shouldn't be there regardless of whether that's the root cause or not. I also believe there could be a few more issues there, for example the fact that `-target` is specified twice – once there (hardcoded to arm64, which seems strange) and then again in darwin_tail.mk. That should be looked into as well.

As for the issue at hand, could someone please try removing the spaces in the lines above to check if that fixes it?

## DGh0st (CONTRIBUTOR) — 2021-02-21T09:51:29Z

Ah didn't realize the extra spaces when I did that PR, though I haven't noticed those cause issues on Debian or Ubantu. Though I agree they shouldn't be there.

> I also believe there could be a few more issues there, for example the fact that -target is specified twice – once there (hardcoded to arm64, which seems strange) and then again in darwin_tail.mk. That should be looked into as well.

I hadn't realize this either but Its actually specified 3 times, twice in that file and once in darwin_tail.mk (though I think this was a newer addition). `_THEOS_TARGET_CFLAGS` and `_THEOS_TARGET_CCFLAGS` are both adding triple target, both of which are used in tandem everywhere. Whoops.

Anyways, darwin_tail.mk approach seems better so I think `_THEOS_TARGET_TRIPLE_FLAG` should be replaced with that new approach.

> (hardcoded to arm64, which seems strange)

I am personally not a fan of hardcoding values, but the reason why it was hardcoded to arm64 is because the previous toolchains seem to all pass their hardcoded file prefixes to clang regardless of what arch its currently being compiled for. But I agree with moving away from hardcoded value.

[`8771215`](https://github.com/theos/theos/commit/8771215f765e774bfefdacc6ddf0e151c2973d49) checks for the prefix for the ld binary of the toolchain in following order:
1) `armv7-apple-darwin11-` (if present all other toolchain binaries that theos uses will expect this prefix)
2) `arm64-apple-darwin14-` (if present all other toolchain binaries that theos uses will expect this prefix)
3) else no prefix

For both 1 and 2, it'll expect the toolchain to specify the target which sbingner's toolchain does not so avoid adding prefix to that. 

As for this issue, I have tested all the combinations of Kabir's and sbingner's toolchain on Debian Buster and Ubantu Bionic Beaver and haven't seen any issues. Even when manually changing prefixes of toolchain, I am seeing a different error.

When I have a toolchain with prefix and modify it so that `ld` doesn't have prefix, then I get the following error:
```
bash: /home/dgh0st-ubantu/theos/toolchain/linux/iphone/bin/clang++: No such file or directory
```
When I have a toolchain without prefix and modify it so that `ld` has the `arm64-apple-darwin14-` prefix, then I get the following error:
```
bash: /home/dgh0st-ubantu/theos/toolchain/linux/iphone/bin/arm64-apple-darwin14-clang++: No such file or directory
```
Both of which make sense based on how iphone.mk works.

I am more curious about the environment people are seeing this in if removing space doesn't resolve the issue. Specifically the naming of files in toolchain's bin directory and the distro/os.

## ghost (NONE) — 2021-03-08T02:50:59Z

The issue seems to have stemmed from Kabir's toolchain (https://kabiroberai.com/toolchain/download.php?toolchain=ios-linux) not being compatible with the iOS 14 sdk. Switching over to the iOS 12 sdk solved the issue for me.

## Muirey03 (NONE) — 2021-03-08T09:27:48Z

@SomeNowTakenUsername This issue was created before iOS 14 had even released...

## ghost (NONE) — 2021-03-08T16:59:30Z

Switching to CKatri's toolchain (https://github.com/CRKatri/llvm-project/releases/tag/swift-5.3.2-RELEASE) also worked and I think is the actual solution.

## kirb (MEMBER) — 2022-10-31T04:54:17Z

Fixed with #664 

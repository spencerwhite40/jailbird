# Random Reboots (Spinlock Timeout Panic) on iOS 15 arm64e

Source: https://github.com/opa334/Dopamine/issues/274
State: closed · opened 2023-10-24T11:19:56Z by opa334
Relevant rules: TWEAK-SCHEMES-IOS15

## Issue (opa334)

Mapping on top of dyld_shared_cache executable pages seems to trigger an edge case behaviour in the PPL that sometimes causes a timeout on the spinlock of a memory page, resulting in a kernel panic.

The more tweaks that hook C functions are installed and the more processes those inject into, the more often this behaviour seems to be triggered.

It appears this issue could be fixed by wiring down all pages that have been hooked, but the userspace cannot take such a lock and finding the vm_page object in kernel memory to flip the `wired` bit directly is proving to be difficult.

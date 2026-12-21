# CarPlay causes panic.

Source: https://github.com/opa334/Dopamine/issues/16
State: closed · opened 2023-04-14T03:52:28Z by nintendowii111
Relevant rules: THEME-ENGINES

## Issue (nintendowii111)

Apple CarPlay causes a panic on Beta 4, iPhone 13 Pro Max, iOS 15.4.

## Vorshim92 (NONE) — 2023-04-14T09:13:48Z

yes. me too. 15.4 iPhone 12

## MarcoSolorzanoZ-65 (NONE) — 2023-04-14T18:10:47Z

Same here iOS 15.3 iPhone 12

## HuChundong (NONE) — 2023-04-17T09:40:58Z

remove snowboard

## jecoteco (NONE) — 2023-04-18T01:22:46Z

Same on iPhone 12 Pro Max on iOS 15.4.1
Still persisting on beta 7. Still freezing. 

Confirmed, caused by snowboard tweak.

## 20ksaul (NONE) — 2023-04-23T20:44:38Z

Also have the problem. Removed Snowboard but problem still persists. 

Public Beta 1. iPhone 13 Pro Max 15.3

## corruptedkiwi (NONE) — 2023-04-26T23:39:48Z

> Public Beta 1. iPhone 13 Pro Max 15.3

Why are you using Public Beta 1? That's probably why.

## Vorshim92 (NONE) — 2023-04-26T23:45:22Z

with beta 8 and snowboard icon pack disabled it works perfectly. so I create a shortcut automations where I disable the theme when Carplay is connected and viceversa with ssh script using "snowboardutil" command.
like this:
![photo_2023-04-27_01-43-57](https://user-images.githubusercontent.com/7747380/234725581-f9630952-1403-465d-95af-4529cd8d6edc.jpg)

snowboardutil -u /theme/path/     DISABLE THEME
snowboardutil -t /theme/path/     ENABLE THEME


## opa334 (OWNER) — 2023-04-29T20:36:13Z

this should already be fixed in upstream, if this still happens in the final release when that's out, open another issue

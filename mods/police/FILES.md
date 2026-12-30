# What each file is for

Police Overhaul 1.0 for Mafia III: Definitive Edition.

There are **two downloads**, because the game files differ a little between the editions. The plugin and the script are the same in both. All files belong together: **install all of them or none**.

| Your game | Download |
|---|---|
| GOG | GOG-and-Steam-2020 |
| Steam, up to date (October 2026) | Steam-2026 |
| Steam, older versions of 2020 | GOG-and-Steam-2020, **as it is**: no promise of fixes. June 2020 has the same game files as GOG. The release day version (May 2020, the one with the test maps) has older ones; ours replace them, not tested there, and the station of Sinclair Parish stays as it was |

**There is no check of the version.** In a version it does not know, the plugin looks for its places in the game's code by itself. A part of the mod whose place is not there stays off, the rest runs; `PoliceOverhaul.log` says which. So a small update of the game should not break the plugin. The replaced game files are another matter: after an update, take the ones made for it.

## Where they go

Everything goes into the folder with `Mafia3DefinitiveEdition.exe`, in the same subfolders as in the download.

| File | New or replaced | What it does |
|---|---|---|
| `dinput8.dll` | new | Ultimate ASI Loader by ThirteenAG, unchanged. Loads plugins when the game starts. If you already use an ASI loader, keep yours |
| `PoliceOverhaul.asi` | new | Our plugin. Runs the script in the game and lifts the rules that kept Hangar 13's parts from working together |
| `PoliceOverhaul.lua` | new | Our script: tickets, arrests, who attacks, what is said, patrols in Sinclair Parish |
| `PoliceOverhaul.ini` | new | Two settings: `Log=1` writes down everything the mod does, `RealisticReload=1` turns on the optional reload |
| `PoliceOverhaul\` | new | License, notices, credits, checksums |
| `sds_retail\tables\tables.sds` | replaced | Offences, wanted levels, patrol cars |
| `sds_retail\tables\ingame.sds` | replaced | How officers behave: 12 entries changed. 10 new ones: the banknote and the pen of the ticket scene |
| `sds_retail\tables\temp_tables.sds` | replaced | Close combat and patrols by district: 14 entries changed |
| `sds_retail\basic_anim\script_prop_grips.sds`, `anim_project.sds` | replaced | Eight animations for ticket and arrest. They belong together with `ingame.sds` and the script |
| `sds_retail\gui\ingame_gui.sds` | replaced | The police label over the health bar |
| `sds_retail\combinables\spawnprofiles.sds` | replaced | Four deputies who are policemen, and Vito's guns |
| `sds_retail\combinables\behavior_profiles.sds` | replaced | One rule more, for Vito's pistol |
| `sds_retail\script\quest_get_grecco_p.sds`, `sds_retail\cutscenes\fmv\act_2\fmv_0320_a2_get_grecco.sds`, `fmv_0340_a2_greccos_demise.sds` | replaced | Vito's leather jacket in "Get Michael Grecco" |
| `sds_retail\string_tables\*.sds` (14 languages) | replaced | Three things: the name of the Samson Protector, "Spotted", and what the ammunition perks say |
| `dlc\598020\...\quest_dlc01_sheriff_ambient_s.sds` | replaced | The station of Sinclair Parish belongs to the police |

## Uninstalling

Delete the new files, then bring back the 26 replaced ones: from your own backup, or with **Verify integrity of game files** (Steam) or **Verify / Repair** (GOG Galaxy). Remove `dinput8.dll` only if no other mod needs it. Saves are not changed by the mod.

## Together with other mods

Other mods that replace one of the files above need merging: see `PoliceOverhaul\merging\MERGING.txt`, with a tool that does it. Plugins without game files, like M3 Mirror Fix, are fine as they are.

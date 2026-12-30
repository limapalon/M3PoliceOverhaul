# Using Police Overhaul together with other mods

Police Overhaul replaces 26 files of the game. If another mod replaces one of them too, the one you install last wins and the other one is broken. This guide shows how to put both into one file.

**Plugins (`.asi`) never need merging**, and neither does M3 Mirror Fix.

## 1. Do you need this at all?

Compare the other mod's files with this list:

| File | What we change in it | Can you leave ours out? |
|---|---|---|
| `string_tables\stringtable_*.sds` (14 languages) | A few texts | **Yes.** The Samson Protector has no proper name then, the screen says "Combat" instead of "Spotted", and the ammunition perks still promise 20, 40 and 60 percent |
| `gui\ingame_gui.sds` | 11 bytes: the police label over the health bar | **Yes**, the label may be missing or wrong |
| `tables\tables.sds` | 2 of 153 entries: offences, wanted levels, patrol cars, driving | No |
| `tables\ingame.sds` | 12 of 2,766 entries: how officers behave, and 10 new ones: banknote and pen | No |
| `tables\temp_tables.sds` | 14 of 157 entries: close combat, patrols by district | No |
| `basic_anim\script_prop_grips.sds`, `anim_project.sds` | 8 animations for ticket and arrest | No, and **these two cannot be merged** with another mod that adds animations |
| `combinables\spawnprofiles.sds`, `quest_dlc01_sheriff_ambient_s.sds` | The deputies of Sinclair Parish are policemen; Vito's guns | No. Use both or neither mod |
| `combinables\behavior_profiles.sds`, `script\quest_get_grecco_p.sds`, `cutscenes\fmv\act_2\fmv_0320_a2_get_grecco.sds`, `fmv_0340_a2_greccos_demise.sds` | Vito in "Get Michael Grecco": his jacket and his pistol | **Yes**, all four together |

## 2. The easy way: the merge tool

In `PoliceOverhaul\merging\` is `merge.py`. It needs [Python 3](https://www.python.org/) and nothing else. You need three files with the same name:

1. the **original** of your game, unmodded, of the same edition (GOG or Steam)
2. the one from the **other mod**
3. **ours**

Then, in that folder:

    python merge.py original.sds othermod.sds ours.sds result.sds

Copy `result.sds` into the game under the original name. The tool only reads your three files.

**To get the original back** if you have no backup: "Verify integrity of game files" (Steam) or "Verify / Repair" (GOG Galaxy), copy the file away, then install the mods again.

What it does:

- Entries that only one of the mods changes are taken from that mod.
- If both change the same entry in different places, both changes are kept.
- Entries that only one of the mods has are added.
- If both change **the same place**, it names the conflict and writes **nothing**. Then you decide: `--ours` (Police Overhaul wins there) or `--theirs` (the other mod wins there).

To see what a mod changes in a file:

    python merge.py --list original.sds othermod.sds

## 3. By hand

`changes.txt` in the same folder lists every single change, before and after. For `.xml` entries you can copy them over with a tool that opens `.sds` files, for example Mafia Toolkit. The numbers in `tables.sds` are better left to the merge tool, there are more than 300.

## 4. If something is odd afterwards

- **Officers do nothing, or shoot at once for a red light:** `tables.sds` or `ingame.sds` is not ours or was merged with `--theirs`.
- **Tickets and arrests without the scene, or a crash at the start:** one of the two animation files is not ours. They belong together.
- **Deputies in Sinclair Parish are enemies:** `spawnprofiles.sds` or the quest file is not ours.

Merged files are not tested by us. Please try without the other mod before you report an error.

## For authors of other mods

You may use `merge.py` for your own mods (GPL 3 or later): it knows nothing about ours. A mod that only contains its changes instead of whole files is easier for everybody.

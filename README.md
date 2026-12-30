# Police Overhaul

**Classic Mafia series police for Mafia III: Definitive Edition.**

<!-- PICTURE OR VIDEO HERE: the ticket scene, with the note changing hands -->

The game's own tutorial tells you this: *"The Police will attack if you commit crimes, act suspiciously, or **break traffic laws** within range of their Awareness."*

Go ahead, run a red light in front of a patrol car. Nothing. Speeding, reckless driving, driving on the sidewalk: they're all in the game's files, and they're all switched off. Now bump into that same patrol car, and the whole department wants you dead.

So New Bordeaux's police know exactly two moods: asleep, and firing squad. Mafia 2 had something in between back in 2010. So, what happened?

## What happened

Hangar 13 built most of it, and then left it lying in the files. There are traffic offences nobody counts, arrest behaviour nobody uses, a second police car nobody ever drove, cops with voice lines threatening a ticket and placing you under arrest, and a dispatcher with a line about roadblocks that she never gets to say.

What Mafia 3 really doesn't have is the scenes themselves: an officer writing a ticket, an officer holding you at gunpoint until your hands go up. Hangar 13 made those four years later, for the Mafia 1 remake. On the same engine, and this older version of the game can play those scenes with some adjustments.

You can see where this is going.

## The three steps

| Wanted level | Before | Now |
|---|---|---|
| **1** | They shoot you | **Ticket.** Pull over, get out, stand still. An officer walks over, takes out his notebook and writes you up. $50 |
| **2** | They shoot you | **Arrest.** You're held at gunpoint. Hit the button in time to break free, or give up |
| **3 and up** | They shoot you | They shoot you. You've earned it by now |

And it stays deadly up there. Stupid actions lead to stupid results. This is not GTA.

**Some things you'll find out the hard way, so here they are:**

- The $50 come out of your **wallet**, never the safe. Keep some pocket change. Empty wallet? Then it's an arrest.
- You can't bribe your way out. Lincoln is a Black man in 1968's Louisiana, nobody is taking his money and wishing him a nice day with a pat on the back. They'll belittle him, call him "BOY" and shake him down.
- Stay in the car and you're told to get out three times. After that, you're "helped" out of your vehicle and onto the floor.
- Drive off in the middle of a stop and it's an arrest.
- Somebody shoots at you next to a cop? *You* get arrested. Again, 1968.

## What else you get

- **Police who don't read your mind.** When a witness calls, they know where you were at that moment. If you're gone by the time they get there, they have to look for you. Same when you shake them off.
- **Police against gangsters.** Lead the cops into a compound and see who's left. They used to ignore each other completely (And were set to friendly in the game files).
- **Quiet or loud at a compound really matters now.** Take out a compound with stealth and nobody calls anybody. Fire a gun, and somebody outside will find a phone. And you'll have to navigate Marcano's men AND NBPD.
- **Rampages with an end.** Kill enough officers and the reinforcements dry up for a while. Use it to get away.
- **No more shooting from police cars** before level 4, and no ramming over a red light.
- **Cops drop their guns**, and lethal takedowns work on them like on everybody else. So rampages can feed on themselves.
- **The Samson Protector**, Hangar 13's forgotten classic police car, finally on patrol in the city.
- **Sundown County doesn't mean shoot to kill in broad daylight.** The deputies in Sinclair Parish write tickets too, patrol the country roads and walk their beat around the station.
- **You know who's after you.** "New Bordeaux Police" or "Sinclair Parish Sheriff" over the health bar, for as long as they're looking.
- **Ammo reserves that make sense.** With every ammo perk, the original gives you 33 rounds for a pistol with a 7 round magazine (That's stupid). Now every perk is simply one more magazine, for every weapon.
- **Realistic reload, like Mafia 1 Remake**, if you want it. Swap a magazine and the rounds left in it are gone. Hard difficulty only, and off until you switch it on.
- **Vito dressed for the job.** In "Get Michael Grecco" he wears his iconic leather jacket, and brings a Trench 1938 and a Masterson as he's shown prepping in the cinematic.

Every number, every offence and every difference to the original is in [CHANGES-FROM-VANILLA.md](mods/police/CHANGES-FROM-VANILLA.md).

## Does it break the story?

It shouldn't. The mod stays active in missions, so your own crimes count there as well. But when a mission sends the police after you, they behave the way the mission wants, and where the game switches offences off, there are no tickets and no arrests, just shoot to kill as Hangar 13 stripped down the system.

## Download

**[Get it on Nexus Mods](https://www.nexusmods.com/mafia3/mods/301).** There are two downloads, so take the one for your game:

| Your game | Download |
|---|---|
| Steam, up to date (October 2026) | `Steam-2026` |
| GOG | `GOG-and-Steam-2020` |
| Steam, still on a 2020 build of the Definitive Edition | `GOG-and-Steam-2020`, **as is** |

You won't find a release here on GitHub. The changed game files belong to 2K, so this place only has my source code, plus a script that makes those files **from your own copies of the games**. If you'd rather build it than download it: [BUILD.md](BUILD.md).

## Install

1. Close the game.
2. **Back up the files that get replaced.** There are 26 of them, listed in [FILES.md](mods/police/FILES.md). If you skip this, you can still get them back later by verifying the game files in Steam or GOG Galaxy.
3. Copy everything into the game folder, where `Mafia3DefinitiveEdition.exe` is, and let it replace.
4. Play. Drive carefully. Or don't.

**All files belong together.** Installing half of them gets you half a police force, and not the good half.

**Linux and Steam Deck:** also set this launch option in Steam:

```
WINEDLLOVERRIDES="dinput8=n,b" %command%
```

In Heroic or Lutris, add an environment variable named `WINEDLLOVERRIDES` with the value `dinput8=n,b`.

**Already using an ASI loader, or Mirror Fix?** Then keep the `dinput8.dll` you have.

**Uninstall:** delete `PoliceOverhaul.asi`, `PoliceOverhaul.lua`, `PoliceOverhaul.ini`, the `PoliceOverhaul` folder and its logs, then restore your backup or verify the game files. Delete `dinput8.dll` too, unless another mod needs it. Your saves aren't changed.

## Settings

Open `PoliceOverhaul.ini` in any text editor. Changes count from the next start of the game.

| Setting | Default | What it does |
|---|---|---|
| `RealisticReload` | 0 | 1 throws away the rounds left in a magazine when you swap it. Hard difficulty only. |
| `Log` | 0 | 1 writes down everything the mod does. Switch it on before you report a bug. |

## Other mods

Unlike Mirror Fix, this one has to replace game files. If another mod replaces the same file, the last one you install wins and the other one is broken.

I made a small tool that puts two mods into one file. It's in the download, and [MERGING.md](mods/police/MERGING.md) explains how it works. Mods that only bring an `.asi`, like [Mirror Fix](https://github.com/limapalon/M3MirrorFix), are fine as they are.

## Which versions

| Version | Status |
|---|---|
| **Steam**, October 2026 update | supported, tested |
| **GOG** | supported, tested |
| **Steam, 2020 builds** of the Definitive Edition | **as is, with no guarantee** |
| Future updates | **as is.** The plugin looks for its places by itself, and what it can't find stays off. But an update may bring back the original game files, and then you need new ones from me |
| Anything from before the Definitive Edition (`mafia3.exe`) | doesn't work |

**Not tested on Windows yet.** I play on Linux with Proton. If you try it on Windows, tell me how it went.

## Known limits

- There's a rare crash near the police station in Sinclair Parish. I haven't found the cause yet, so save before you go sightseeing there.
- Police still ignore gangsters as long as they don't want anything from you.
- An officer with a shotgun switches to a handgun before he arrests you. The scenes I have are for handguns.
- Officers sometimes need a moment to get going when they're sent over. If one gets stuck, another one takes his place.
- Five of the 19 police voices don't have a fitting line for every moment, so they stay quiet there.
- The few new words on the screen haven't been checked by native speakers in Japanese, Korean, Chinese, Polish, Czech and Russian. If one reads like a robot wrote it, tell me.

## A word on language

Every line you hear is an original Mafia 3 recording, and that includes the racist language of 1968. Hangar 13 chose not to whitewash that time, and neither do I. It isn't there because I agree with it. It's been switched on to make sure Hangar 13's vision is played straight and not softened.

## Something doesn't work?

1. Set `Log=1` in `PoliceOverhaul.ini`.
2. Make it happen again.
3. Send me `PoliceOverhaul.log`, where you were, and what you did. "I was just standing there" is fine if it's true.

## Credits

- Hangar 13, for building most of a police system and leaving it in the files, and for the eight ticket and arrest animations from Mafia 1: Definitive Edition.
- [Ultimate ASI Loader](https://github.com/ThirteenAG/Ultimate-ASI-Loader) by ThirteenAG (MIT License), included in the download unchanged as `dinput8.dll`.
- MartinJK's Mafia3-ScriptHook, which confirmed where the game keeps its scripts. No code taken.
- The Mafia Toolkit team, for years of work on these file formats.

The long version of who made what is in [CREDITS.md](mods/police/CREDITS.md).

## Licence

My code is GPL-3.0-or-later, with an extra permission to load it into the game. See `LICENSE.txt` and `NOTICE.txt`. The games' files, voices, models and animations belong to 2K and Hangar 13.

Not affiliated with 2K or Hangar 13.

# Police Overhaul for Mafia III: Definitive Edition

In the original game, the police know two states: they ignore Lincoln, or they shoot him. This mod brings back what lies in between, in the spirit of Mafia II: a ticket for a small offence, an arrest for a serious one, and guns only when it is earned.

It also makes an old promise true. The game's own tutorial says: "The Police will attack if you commit crimes, act suspiciously, or **break traffic laws** within range of their Awareness." In the original game, speeding, red lights, reckless driving and driving on the sidewalk are all switched off.

## At a glance

| Wanted level | Original game | With this mod |
|---|---|---|
| **1** | Police attack | **Ticket.** One officer walks over and writes a $50 fine |
| **2** | Police attack | **Arrest.** Lincoln is held at gunpoint. He can surrender or break free |
| **3 to 5** | Police attack | **Shoot to kill**, as before. Levels 4 and 5 take longer to reach |

## Level 1: the ticket

- Stop, get out of the car and stand still. One officer puts his gun away, walks over, takes out his notebook and pen and writes the ticket. Lincoln hands him the money. The others hold their fire.
- The fine is **$50, from Lincoln's wallet only**. The money in his safe is never touched.
- **Less than $50 in the wallet?** The officer takes what is there.
- **Empty wallet?** The ticket becomes an arrest.
- **Staying in the car?** The officer comes to the driver's door and orders Lincoln out three times. If he still refuses, he is dragged out and arrested.
- **Driving off** once an officer has come over raises the wanted level to 2: arrest.
- Lincoln cannot bribe his way out. He is a Black man in 1968's Louisiana.
- After paying, the wanted level goes away and the dispatcher calls off the pursuit. The officers stay in the world. They are not removed.

## Level 2: the arrest

- An officer holds Lincoln at gunpoint. If he carries a shotgun or another long gun, he switches to a handgun first.
- Lincoln puts his own weapon away before he raises his hands.
- **Press the button shown on screen in time** and Lincoln breaks free. That raises the wanted level to 3, and the police open fire.
- He does not have to stand still for it: whoever walks past an officer at arm's length is grabbed after about a second. Running past still works.
- **Do nothing** and Lincoln surrenders. The screen fades to black and he respawns as he does after dying in the original game, including the loss of half the money in his wallet.

## Offences

Offences are sorted by how serious they are, modelled on Mafia II. The response below is what one offence leads to when the police see it.

| Response | Offences |
|---|---|
| **Ticket** | Running a red light \*, speeding \*, reckless driving \*, driving on the sidewalk \*, knocking over street objects \*, hitting another vehicle |
| **Arrest** | Carrying a weapon openly, aiming at people or police, firing a gun in the street, shooting at vehicles, explosions, planting explosives, breaking shop or car windows, setting off a shop alarm, throwing a driver or an officer out of a car, stealing a police car, ramming a police car, running someone over, takedowns, interrogations |
| **Shoot to kill** | Shooting at a civilian or an officer, shooting at a police vehicle, killing a civilian (other than with a car) or an officer, blowing up a vehicle |

\* Switched off in the original game. Its files contain these offences, but they never counted.

- Carrying a weapon and aiming build up over time: first a ticket, then an arrest. So there is a moment to put the gun away.
- An offence stops counting once its own level is reached. More red lights will not turn a ticket into an arrest.

## Police behaviour

| | Original game | With this mod |
|---|---|---|
| **Pursuit driving** | Most aggressive setting at every level | Calm at level 1, rougher with every level |
| **Stopping Lincoln's car, levels 1 and 2** | Police cars only follow or come at him head-on | They pull alongside and block the road, without ramming |
| **Officers on foot, levels 1 and 2** | Take up positions up to 24 m away | Close in on him from all sides, to about 4 m, and follow |
| **Officers searching on foot** | 15 at level 1, 17 at level 2, all at once | 3 and 6 |
| **When nobody sees Lincoln** | The search goes round the place the police know | The same, and our officers keep to it: they only know where he was **when the witness called**, or where they **lost sight of him**, not where he is now |
| **Shooting from police cars and boats** | Passengers shoot at every level | Only from level 4 |
| **Reinforcements** | Every dead officer is replaced, without end | After 12, 16 or 24 dead officers at level 3, 4 or 5 no new ones come for a while. Use it to get away |
| **Police boats** | Only while Lincoln sits in a boat | From level 3 also when he is within 40 m of the water, on foot, swimming or in a car. Never more than two at a time there. They give up 15 seconds after he has left it. In a lull no new boats come either |
| **Police and gangsters** | They ignore each other and cannot even hurt each other | While Lincoln is wanted, officers and gangsters near him fight each other. Lead the police into a compound and see who is left |
| **Police at compounds** | Witnesses do not count in places like the sports bar, so nobody calls the police | Witnesses who hear shots, his or the gangsters', call them. As long as nobody fires, nobody calls: stealth takedowns and forced doors stay between Lincoln and the gangsters. Up to four officers at a time go in and fight the gangsters. They shoot at Lincoln too, even at level 2 |
| **Trespassing on police property, crimes an officer notices** | A ticket's worth of points | Arrest at once. That includes a fist fight, and somebody else shooting at Lincoln next to an officer: he gets arrested for being shot at. This is 1968 |
| **Driving off during a stop** | No tickets, so nothing | Arrest |
| **Shots by Lincoln's friends** | Heard by an officer, they count as his own | They only count if he has fired himself in the last 30 seconds |
| **After a stop** | Officers who got out are not all sent back to their car (seen while testing, still to be checked in the untouched game) | The car waits for the partner, and both drive on |
| **Fists** | Officers hit Lincoln when he gets close | They do not |
| **Levels 1 and 2** | Officers attack and flank | They keep back and let one officer do his job |
| **Spare ammo** | 21 rounds for the Masterson's magazine of 7, and Jean-Baptiste's perks add 20, 40 and 60 percent: 33 rounds, four and a bit magazines | **Whole magazines** for every weapon, and **one more magazine with every perk**: 21, 28, 35, 42 |
| **Realistic reload** (optional, off) | Rounds left in a magazine always go back to the reserve | With `RealisticReload=1` in `PoliceOverhaul.ini`, and only on the hard difficulty, they are lost when Lincoln swaps the magazine. Weapons loaded round by round are not affected |
| **Dropped weapons** | City police drop nothing | **City police drop their weapons**, like everybody else |
| **Silent takedowns** | Never lethal on city police | Lethal, if the game's own Lethal Takedowns option is on and Lincoln has the knife |
| **Brutal takedowns** | City police get a special version | The same as for other enemies |
| **Finishers against a wall** | Not possible on city police | Possible, like on other enemies |
| **Who is after Lincoln** | Only the Sheriff's Deputies of the DLC have their name above the health bar | "New Bordeaux Police", or "Sinclair Parish Sheriff" in the DLC's district, as long as he is wanted, also while they search, at every wanted level and in every language of the game. No name means gangsters |

Bystanders are still never killed by takedowns, and bounty targets still survive them.

## Story missions

The mod stays active during missions, as traffic offences do in Mafia II. Whatever Lincoln does himself is treated as usual.

Two exceptions keep the story intact:

- When a **mission sends the police after Lincoln itself**, they behave as in the original game until the wanted level is gone. One mission is left out of this rule, the one where Lincoln tails the Haitian: there the police only come if he attacks the officers.
- Where the game **switches offences off**, in certain story missions and in races, there are no tickets and no arrests either.

## Vito in "Get Michael Grecco"

Vito wears his leather jacket in this mission and its cutscenes, and carries a Trench 1938 and a Masterson. As a friend he keeps these two guns in the rest of the game as well.

## Dialogue

- Officers speak during a stop: when they walk over, during the ticket, during the arrest, when Lincoln surrenders or breaks free, and when they let him go. A colleague may comment.
- Every line is an original Mafia III recording.
- Officers standing nearby no longer shout combat lines over the scene.
- The dispatcher stays silent during a ticket or an arrest, so she no longer reports a lost suspect who is standing right there.

## A note on language

This mod uses Mafia III's original police dialogue, including the racist language of 1968. It is there because the game chose not to whitewash that time, not because anyone here agrees with it.

## What stays the same

- How witnesses run to a phone and report a crime. What is new is where they count, see "Police at compounds"
- Police reacting to Lincoln driving a police car (an officer has to be close enough to see him)
- Calling off the police through your underbosses
- Sinclair Parish deputies, who already dropped weapons and could already be killed in takedowns

## Known limitations

- Police still ignore gangsters as long as Lincoln is not wanted himself.
- Five of the 19 police voices have no fitting line for some moments and stay silent there.

## Requirements and compatibility

- Mafia III: Definitive Edition, **GOG or Steam**. There is a separate package for each, see `FILES.md`. In a game program it does not know, the plugin searches for the places it needs and leaves off the parts it cannot place. Played on both, on Linux with Proton. Not tested on Windows yet.
- The mod replaces 26 files of the game, listed in `FILES.md`. Another mod that changes one of them has to be merged: see `MERGING.md`, there is a tool for it.
- What each file of the mod is for, how to install and how to uninstall: see `FILES.md`.

## Technical details

| Level | Points needed, original | Points needed, mod |
|---|---|---|
| 1 | 100 | 100 |
| 2 | 300 | 300 |
| 3 | 900 | 900 |
| 4 | 1,800 | 4,500 |
| 5 | 3,600 | 9,000 |

An offence seen by the police is worth up to 100 points for a ticket, 300 for an arrest and 900 for shooting on sight.

## Credits

- **Hangar 13** for Mafia III, and for Mafia: Definitive Edition, whose ticket and arrest animations are used here
- **ThirteenAG** for Ultimate ASI Loader
- **MartinJK** for Mafia3-ScriptHook, which helped us understand the game's scripts
- The **Mafia Toolkit** team

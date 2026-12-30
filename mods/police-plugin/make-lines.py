#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Writes the table LINES into dev/PoliceOverhaul.lua: which recording each police voice uses at which moment of a stop. Source: tools/speech.py (the game's own recordings). usage: make-lines.py <script.lua>
The slurs are in on purpose: authentic to Hangar 13, whose game opens with a statement that it does not share these views but will not whitewash 1968. Lines about shotguns and machine guns stay out, because the officer holds a revolver."""
import sys, re, pathlib; W = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / 'tools')); import speech
PICK = {   # moment: {situation: lines, by the beginning of their text}
 'stop': {'AvoidingCar': ['You want a damn ticket'], 'PlayerBumpPolice': ['Slow your ass down', 'Watch your step, n', 'Now you just watch your step', "Come back here! Hey, I'm talkin'"], 'Greeting_Hostile_Black_Man': ['You gotta reason to be here', "Wanna tell me what you're doing", 'You got reason to be around', "What's this colored boy doing", 'Gotta a lotta attitude', "How 'bout I violate those new civil rights", 'I can do whatever I want'], 'SawSomethingBattleSearch': ['State your name', 'Identify yourself!'], 'TargetWarning': ["We're the law here, son"], 'TargetApproaches': ["What's dis jig", 'Hey, dat n', "What's dis n"]},
 'approach': {'Greeting_Hostile': ['I outa take you downtown'], 'SawSomethingBattleSearch': ["Don't move!", 'Identify yourself!'], 'PlayerBumpPolice': ["Come back here! Hey, I'm talkin'", 'Slow your ass down'], 'TargetWarning': ["We're the law here, son", 'You see dis fuckin']},
 'watch': {'TargetApproaches': ['Hey, dat n', "What's dis", 'Dis boy as stupid', "Doesn't have a lick of sense", 'Look at dis'], 'TargetOverstays': ["Boy's either stupid or deaf"], 'TargetLeaves': ['And I was hopin', "Boy's smarter than he looks", "Guess he ain't as dumb"]},
 'done': {'Greeting_Hostile_Black_Man': ['N', 'Get the fuck out of here', 'Get lost. Now'], 'TargetLeaves': ['Stay out of trouble', "We're gone be watchin'", "Dat's it. Move on", 'Watch yourself out there', 'Just saved yourself a world', "Boy's smarter than he looks", "That's what I like to see", "That's it, boy! Just keep walkin'", "That's it. Move on", "We're gonna be watchin'"]},
 'arrest': {'#59f3c96906b88621': ["Okay, that's it. You're under arrest", 'Enough of this shit. I am placing you under arrest', "Who do you think you're dealing with! I will lock"], 'TargetArmed': ['Boy, we still lynch'], 'SawSomethingBattleSearch': ["Don't move!", "Don't make this worse"], 'TargetOverstays': ['Now you got the law on your ass', 'Boy, you are shit outta luck', 'Just had to push it', "Buck, you're luck", 'This colored boy is asking', 'Jig thinks'], 'AvoidingCar': ['You wanna go straight to']},
 'broke': {'#59f3c96906b88621': ["Okay, that's it. You're under arrest", 'Enough of this shit. I am placing you under arrest', "Who do you think you're dealing with! I will lock"], 'HonkedAtWhileDriving': ['You must wanna spend'], 'TargetOverstays': ['Boy, you are shit outta luck', 'This colored boy is asking'], 'AvoidingCar': ['You wanna go straight to']},
 'surrender': {'TargetLeaves': ['Look who came to his senses', "Now you're using your noggin", 'Better for everybody', "Guess he ain't as dumb", 'And I thought you had some backbone', 'Just saved yourself a world', "That's what I like to see"]},
 'resist': {'TargetArmed': ['This badge means'], 'TargetAiming': ["He's gettin' rowdy", "He's all riled up", "You're way out of your league", 'You are one stupid', "You're dead now", 'Now you pushed it too far', "Watch yourselves, he's fightin'", 'Boy, you just fucked up'], 'ThrownOutOfCar': ["Son, you don't wanna do this", "You're making a mistake", 'You do not wanna do this']},
 'colleagues': {'PoliceCalledOff': ['Back to the cars', 'Holster your weapons', 'Dispatch wants us back', "Dispatch says we're done"]}}
# A number is not unique: the same one stands for a line tagged Alone and another tagged Group, and the game chooses. A number is used only if EVERY line behind it fits, by PICK or by this list of partners that are acceptable too.
ALSO = {'approach': ['Is that our suspect', 'You! Hey!'],
 'watch': ["Dis is trouble you don't", "Don't test me today", 'You need to turn it around', "Now you're using your noggin", 'And I thought you had some backbone', 'Just saved yourself a world', 'N'],
 'done': ["Guess he didn't like the odds", 'Better for everybody', 'Now get and stay'],
 'arrest': ['Time to teach this', 'Is that our suspect'], 'broke': ["Jig thinks we're"],
 'surrender': ["And I was hopin'", "Boy's smarter than he looks"],
 'resist': ["Oh, I think he's got", "I ain't the one dying", 'You want to meet your maker']}
# The game reads a text that starts with a digit as the number itself (0x142cc9c40), so a situation without a known name is written as its number.
sid = lambda s: int(s[1:], 16) if s[0] == '#' else speech.f64(s)
said = lambda s: "'%d'" % sid(s) if s[0] == '#' else "'%s'" % s
def numbers(c, s, B, also):
    g = {}
    for v, _, t in V[c].get(sid(s), []): g.setdefault(v, []).append(t)
    ok = lambda t, L: any(t.startswith(b) for b in L)
    return [v for v, T in g.items() if any(ok(t, B) for t in T) and all(ok(t, B + also) for t in T)]
R = speech.load(); V = R['voices']; COP = speech.f64('PlayerStealsSquadCar'); cops = [c for c in V if COP in V[c]]; out = ['-- LINES BEGIN (made by make-lines.py)', 'local LINES = {']; miss = {}
NAME = {s: said(s) for S in PICK.values() for s in S}
for c in cops:
    row = []
    for m, S in PICK.items():
        x = [(s, v) for s, B in S.items() for v in numbers(c, s, B, ALSO.get(m, []))]
        if m == 'arrest' and any(a[0] == '#' for a, _ in x): x = [y for y in x if y[0][0] == '#']      # who has the real one says it
        if x: row.append('%s = {%s}' % (m, ', '.join('{%s, %d%s}' % (NAME[a], v, ", 'the arrest line'" if a[0] == '#' else '') for a, v in x)))
        else: miss.setdefault(m, []).append(c)
    out.append("  ['%d'] = {%s}," % (c, ', '.join(row)))
out += ['}', '-- LINES END']; p = pathlib.Path(sys.argv[1]); s = p.read_text(); b = '\n'.join(out)
s = re.sub(r'(?s)-- LINES BEGIN.*?-- LINES END', lambda _: b, s) if '-- LINES BEGIN' in s else b + '\n' + s; p.write_text(s)
print(len(cops), 'voices;', {m: len(cops) - len(miss.get(m, [])) for m in PICK}, 'voices have a line')

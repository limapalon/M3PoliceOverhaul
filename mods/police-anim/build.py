#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Puts the remake's ticket and arrest scenes (officer and hero) into Mafia III's small animation file script_prop_grips.sds. usage: build.py build | on | off | status
Source: Mafia: Definitive Edition, basic_anim.sds (readable copy in m1de-anim). The clean GOG file is kept in clean/."""
import sys, os, shutil, struct, hashlib, pathlib, subprocess
W = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / 'tools')); import sds20, sds20_patch
F = 'script_prop_grips.sds'; GAME = pathlib.Path(os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III')) / 'sds_retail/basic_anim' / F; CLEAN = W / 'clean' / F; OUT = pathlib.Path(__file__).parent / F; HK = OUT.with_suffix('.hk')
# The game only finds animations that its index (anim_project.sds) knows. These two names are in the index, but no archive of the GOG game holds data for them (all 797 with animations searched).
BORROWED = 'sc_dlc3_acid_party_entrance_'      # 922 frames in the index; the ticket scene has 671
ARREST = [('sc_police_pistol_surrender_male', 'sc_jumping_jacks_male1'), ('sc_police_pistol_surrender_hero', 'sc_jumping_jacks_male'),
    ('sc_police_pistol_arrest_male', 'sc_kill_tommy_bouncer_frisk_walk_up_m'), ('sc_police_pistol_arrest_hero', 'sc_kill_tommy_bouncer_frisk_walk_up_s'),      # a real pair with a joint state
    ('sc_police_pistol_resist_hero', 'sc_vitos_safehouse_drag_body_drop_m'), ('sc_police_pistol_resist_male', 'sc_vitos_safehouse_drag_body_drop_s')]          # Lincoln leads, as in the remake
NAMES = ['sc_police_nw_fine_male=' + BORROWED + 'male', 'sc_police_nw_fine_hero=' + BORROWED + 'hero',
    # the arrest at gunpoint (revolver and pistol officers). Free places found with tools/free_scenes.py: in no archive, called by no script
    *('%s=%s' % x for x in ARREST)]              # 121 of 139
# Dragged out of the car: Mafia III's own carjacking (basic_anim.sds) in a free pair, because the script may not call it under its own state names with Lincoln as the victim.
CARJACK = [('hero_nw_carjack_male_def', 'sc_standing_scuffle_03_m'), ('hero_nw_carjack_male_atk', 'sc_standing_scuffle_03_s')]      # Lincoln leads: he is at the seat
DRAG_START = 34                      # frames 0 - 33: he sits and is pulled through the door; but he is out of the seat already, so he would stand in the car with his head through the roof. At 34 he is 1.06 m beside the seat, on the street, falling. The script's places and times belong to this number
OWN = GAME.parent / 'basic_anim.sds'; NOT_THERE = (1, 2, 3, 4, 5, 91, 106, 107, 109)      # left out: StartDock / EndDock / ReleaseDock (the two stay aligned to each other and drag each other away: 88 m with 0.67, still 3 m too far with 0.71; the script puts both in their exact places instead), StartDock2 / EndDock2 (second alignment, to the car: the scene broke off at EndDock2, frame 32), BarkAudio, Car_Start/StopDoorControl, Car_ApplySeatImpulse
KNOWN = pathlib.Path(__file__).parent / 'known.txt'      # every version this script has built
# In the index Lincoln's half starts at frame 282 (he joined the old scene late): 282.0 -> 0.0, so both halves start together. Same size, one number.
IDX = 'anim_project.sds'; IGAME = GAME.parent / IDX; ICLEAN = W / 'clean' / IDX; IOUT = OUT.parent / IDX
NOT_HERE = ('police_ticket',)      # things of the remake's scene that no archive of Mafia III holds; money_folded and pen need mods/police-money
HANDOVER = 498.0      # 16.6 s: both men's fingers are at the note. In the remake it hangs on the officer from 12.6 s on, also while Tommy holds it; but Lincoln's hand is not where Tommy's was, so it floated just below it. His own GunHand_R makes the same way (less than 1 cm apart all the time), so he holds it himself until then
def build_index():
    import index_swap
    A = sds20.Archive(ICLEAN); d = at = None
    for t, v, fh, size, rd in A.resources():
        if t == 'Generic' and size > 1 << 26: at = A.pos; d = rd(size)
    de = next(rd(size) for t, v, fh, size, rd in sds20.Archive(W / 'm1de-anim/anim_project.sds').resources() if t == 'Generic' and size > 1 << 24)
    pairs = [(b, a) for a, b in ARREST] + [(BORROWED + 'male', 'sc_police_nw_fine_male'), (BORROWED + 'hero', 'sc_police_nw_fine_hero')]
    new, rep = index_swap.swap(d, de, pairs, without=NOT_HERE, move={('sc_police_nw_fine_male', 131, 'money_folded'): HANDOVER}, more={'sc_police_nw_fine_hero': [('sc_police_nw_fine_male', 131, 'money_folded', 378.0), ('sc_police_nw_fine_male', 132, 'money_folded', HANDOVER)]})      # the officer's notebook comes and goes by the scene's own events (take at frame 31, drop at 660)
    new, rep2 = index_swap.swap(new, d, [(b, a) for a, b in CARJACK], skip=NOT_THERE, start=DRAG_START); rep += rep2
    print('  ' + '\n  '.join(rep)); grow = len(new) - len(d); new = bytearray(new); struct.pack_into('<I', new, 12, struct.unpack_from('<I', d, 12)[0] + grow)      # memory the block asks for: room for all that is new
    def budget(b, x, y): assert b[0] == b[1] == b[3] == 0 and b[2]; return (0, 0, b[2] + grow, 0)
    print(sds20_patch.replace(ICLEAN, IOUT, {at: bytes(new)}, budget), 'index resources, %+d bytes, read back the same' % grow); note(IOUT)
sha = lambda p: hashlib.sha1(p.read_bytes()).hexdigest() if p.exists() else None
def known(): return set(KNOWN.read_text().split()) if KNOWN.exists() else set()
def note(p=OUT):
    if p.exists(): KNOWN.write_text('\n'.join(sorted(known() | {sha(p)})) + '\n')
def build():
    note()
    subprocess.run([sys.executable, W / 'tools/hkadd.py', W / 'm1de-anim/basic_anim.sds', CLEAN, HK, *NAMES], check=True)
    first = HK.with_name(HK.name + '.1'); shutil.move(HK, first); subprocess.run([sys.executable, W / 'tools/hkadd.py', OWN, first, HK, *('%s=%s' % x for x in CARJACK)], check=True); first.unlink()
    A = sds20.Archive(CLEAN); at = None
    for t, v, fh, size, rd in A.resources():
        if t == 'hkAnimation': at = A.pos; old = rd(size)
    pack = lambda d: struct.unpack_from('<I', d, d.index(bytes.fromhex('57e0e05710c0c010')) - 4)[0]
    def budget(b, x, y): assert b == (0, 0, pack(x), 0); return (0, 0, pack(y), 0)
    print(sds20_patch.replace(CLEAN, OUT, {at: HK.read_bytes()}, budget), 'resources, read back the same'); note()
a = sys.argv[1] if len(sys.argv) > 1 else 'status'
if a in ('on', 'off') and subprocess.run(['pgrep', '-i', '^mafia3defin'], capture_output=True).stdout: sys.exit('Close the game first.')
if not CLEAN.exists(): shutil.copy2(GAME, CLEAN); print('clean copy saved')
if not ICLEAN.exists(): shutil.copy2(IGAME, ICLEAN); print('clean index saved')
if a == 'build' or (a == 'on' and not OUT.exists()): build()
if a == 'build' or (a == 'on' and not IOUT.exists()): note(IOUT); build_index()
if a in ('on', 'off'):
    if sha(GAME) not in known() | {sha(CLEAN), sha(OUT)}: sys.exit('The file in the game is none of our versions; nothing changed.')
    if sha(IGAME) not in known() | {sha(ICLEAN), sha(IOUT)}: sys.exit('The index in the game is none of our versions; nothing changed.')
    shutil.copy2(OUT if a == 'on' else CLEAN, GAME); shutil.copy2(IOUT if a == 'on' else ICLEAN, IGAME)
print('ticket animation:', 'on' if sha(GAME) == sha(OUT) else 'off' if sha(GAME) == sha(CLEAN) else 'an older version of ours' if sha(GAME) in known() else 'unknown file')
print('index:', 'on' if IOUT.exists() and sha(IGAME) == sha(IOUT) else 'off' if sha(IGAME) == sha(ICLEAN) else 'an older version of ours' if sha(IGAME) in known() else 'unknown file')

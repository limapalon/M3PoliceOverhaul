#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Police tests for the GOG copy of Mafia III.   usage: police.py off | offences | holdfire | calm | stop | ticket | ticket2 | ticket3 | ticket4 | ticket5 | ticket6 | ticket7 | ticket8 | ticket9 | ticket10 | ticket11 | ticket12 | ticket13 | status
off       original files
offences  traffic offences count (speeding, red light, reckless, sidewalk)
holdfire  the same, and the standard policeman moves and acts as if unarmed in every fight role, also as a car passenger (v2)
calm      holdfire for all four policeman types, no melee role, and police cars drive slowly at wanted level 1, normally at level 2
stop      calm, but officers keep their original car actions (test: do they get out again?), no melee role at levels 4-5 either, driving grows with the level
ticket    stop, but nobody shoots out of police cars, and close combat ranks below the police's normal wanted behaviour
ticket2   ticket, plus no melee role in the general tactics file (30 -> 0). TEST ONLY: gangsters use that file too
ticket3   ticket, and any policeman who sees the player within 16 m (sniper 12 m) switches to the NoWeapon role, by the game's own reaction rule; the shotgunners' 7 m Assault rule and 10 m script are off
ticket4   ticket3, but the switch happens at 60 m, and the NoWeapon role keeps the normal police car behaviour (idle keeps them in their seats)
ticket5   ticket, and a policeman who sees the player within 8 m switches to NoWeapon, checked all the time and through obstacles (pattern: the Sinclair Parish shotgunner). They leave the car in the Attack role first
ticket6   the same at 4 m: police cars park 6-7 m away, and an officer who switches inside the car stays there
ticket7   the same at 4 m, but into the CalmRecognition role: NoWeapon still hits the player at 1-2 m (seen live)
ticket8   ticket, and the police profiles are excluded from get_off_me_attack (config/game/melee/attacks: anyone in combat hits the player within 2 m, whatever his role)
ticket9   ticket, and nobody with the tag bp_ai_type=police may use get_off_me_attack (ticket8's profile names are not attached to street policemen, seen live)
ticket10  ticket9 with offences sorted as in Mafia II: fines stop at level 1, arrests at level 2, shooting at people and killing goes straight to level 3
ticket11  ticket10, and the arrest as a melee move with the game's own Y prompt, wired like the remake's Police_Arrest (six copies of Mafia III's paired knife attack under the scenes' names)
ticket12  ticket11, and at level 1 and 2 nobody is told to attack or flank, as in the remake's tacticswitching_police_fine; level 3 uses the game's aggressive tactics file instead
ticket13  ticket12, and brutal takedowns on policemen are the ordinary lethal ones (Takedown_Brutal_Police stays for bounty targets, who have to live); the finisher against a wall on a stunned man works on them too
ticket14  ticket13, and far fewer officers are sent at level 1 and 2
ticket15  ticket14, and police cars at level 1 and 2 pull over and block instead of only following and coming head-on, no ramming
ticket16  ticket15, and no shots out of cars at level 1, only at wheels at level 2 (test ALONE: holdfire v1 changed the same field and crashed)
ticket17  ticket15, and every second police car is the unused Samson Wizard (samson_wizard_p, "Samson Wizard Police Special")
ticket23  ticket22, and the remake's pace: officers run and sprint after him at level 1 and 2 (Mafia III let them walk within 15 m) and think about their place more often; driving off during a stop is worth an arrest by itself
ticket24  ticket23, and from level 3 on the armed officers' own close combat role (7 m in, 10 m out), which the police file of the game does not know, and 3 m instead of 1 m kept from him
ticket25  ticket23, and from level 3 on 3 m kept from him and searchers as in the game's general file (1 / 0 / 50 instead of 15 / 15 / 15): the armed officers' searchers cannot shoot, the city policeman's could
ticket26  ticket25, and no close combat for the police (0 instead of the program's own 5 / 7 m): there pistol and submachine gun officers stood still without firing
ticket22  ticket21, and the type for arrests (level 2, given by the script): aims, never shoots, thinks about its place all the time; it lives in archetype_tony_base, a type nobody uses
ticket21  ticket20, and officers at level 1 and 2 close in to about 4 m from all sides and follow, instead of taking up positions up to 24 m away
ticket20  ticket19, and police cars drive a little harder at level 2 (1.5 -> 2.5) and 3 (2.5 -> 3.0); what they may do is unchanged
ticket19  ticket18, and police passengers have their original action "shoot" back, marked for the plugin, which allows it from level 4 only
ticket18  ticket17, and street patrols drive Protectors too, more of them where the police take their time (district_definitions, policeDelayTime)
v1 of holdfire also changed Behaviour, MoveTactic, ShootTarget and the cars' ShootTo: crashed on the first offence"""
import sys, struct, shutil, hashlib, pathlib, subprocess, os
W = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / 'tools')); import sds20, sds20_patch, m2xml
GAME = pathlib.Path(os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III')) / 'sds_retail/tables'; CLEAN = W / 'clean'; OUT = W / 'mods/police/build'; FILES = ('tables.sds', 'ingame.sds', 'temp_tables.sds')
OFFENCES = {0, 38, 39, 40}; ROLES = 'Calm Base AssaultApproach Assault Support Searcher Reserve Flanking Suppressed DefendArea StandShoot'.split()
ALL = ('offences', 'holdfire', 'calm', 'stop', 'ticket', 'ticket2', 'ticket3', 'ticket4', 'ticket5', 'ticket6', 'ticket7', 'ticket8', 'ticket9', 'ticket10', 'ticket11', 'ticket12', 'ticket13', 'ticket14', 'ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26')
LATE = ('ticket10', 'ticket11', 'ticket12', 'ticket13', 'ticket14', 'ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26')
sha = lambda p: hashlib.sha1(p.read_bytes()).hexdigest()

# Mafia II's police_offences.tbl gives every offence a response: 1 fine, 2 arrest, 3 shoot. Here: points an officer gives for it, and the level from which it no longer counts.
BARS = {0x283b4: (100, 100), 0x2844c: (300, 300), 0x284e4: (900, 900), 0x2857c: (1800, 4500), 0x28614: (3600, 9000)}     # points needed per level: vanilla, new
FINE, ARREST_PTS, SHOOT = (100, 1), (300, 2), (900, 0)      # 0: keep the game's own limit, so killing goes on to level 4 and 5
LIKE_M2 = {**dict.fromkeys((1, 3, 31, 37, 38), FINE),   # crash objects, cars, red light. Speeding, reckless and sidewalk driving (points per second) keep their values and stop at 1 already
    **dict.fromkeys((5, 6, 7, 8, 9, 10, 11, 14, 17, 22, 27, 29, 30, 32, 33, 41, 43), ARREST_PTS), **dict.fromkeys((18, 19, 20, 21, 23, 24), SHOOT),
    2: (30, 2), 15: (100, 2), 16: (100, 2)}             # carrying a weapon, aiming: per second, so there is time to put it away
def like_m2(d, r, ty):
    pts, stop = LIKE_M2[ty]; old = struct.unpack_from('<10fI', d, r + 12); ref = max(old[4:7]); f = pts / ref if ref else 1
    scale = (lambda x: min(pts, round(x * f))) if ty in (2, 15, 16) else (lambda x: pts if x else 0)     # the offence decides, not who saw it; whoever ignored it before still does
    new = [scale(x) for x in old[:4]] + [pts] * 3 + [scale(x) for x in old[7:10]]
    return struct.pack('<10fI', *old), struct.pack('<10fI', *new, stop or max(old[10], 3))

def table_edits(mode):
    for t, v, fh, size, rd in (A := sds20.Archive(CLEAN / 'tables.sds')).resources():
        if t != 'SystemObjectDatabase': continue
        st = A.pos; d = rd(size)
        if b'/xbin/tables_group.xbin' in d: break
    b = d.index(b'Bourbon City\0') - 8; e = []
    for k in range(struct.unpack_from('<I', d, b)[0]):
        r = b + 40 + 92 * k; ty, on = struct.unpack_from('<II', d, r + 4)
        if mode in LATE and ty in LIKE_M2:
            a, c = like_m2(d, r, ty)
            if a != c: e.append((st + r + 12, a, c))
            if not on: e.append((st + r + 8, struct.pack('<I', 0), struct.pack('<I', 1)))
            continue
        if ty in OFFENCES: assert on == 0; e.append((st + r + 8, struct.pack('<I', 0), struct.pack('<I', 1)))
    if mode in ('ticket23', 'ticket24', 'ticket25', 'ticket26'):      # offence 28 (OFFENCE_TEST), reported by our script when he drives off: quick reports are merged into one, a single officer's 100 points were not enough
        for k in range(struct.unpack_from('<I', d, b)[0]):
            r = b + 40 + 92 * k
            if struct.unpack_from('<I', d, r + 4)[0] == 28: LIKE_M2[28] = ARREST_PTS; a, c = like_m2(d, r, 28); del LIKE_M2[28]; e.append((st + r + 12, a, c))
    assert len(e) == 4 or mode in LATE
    if mode in LATE:
        for o, (a, c) in BARS.items():
            assert struct.unpack_from('<I', d, o)[0] == a
            if a != c: e.append((st + o, struct.pack('<I', a), struct.pack('<I', c)))
    if mode in ALL[2:]:
        for o, bar, ag in ((0x283b4, 100, 0.5), (0x2844c, 300, 1.5)) + (((0x284e4, 900, 2.5), (0x2857c, 1800, 3.5)) if mode in ALL[3:] else ()):   # developers' scale: 0-1 slow, 1-2 normal, 2-3 aggressive, 3-4 pirate; the game has 4 everywhere
            if mode in ('ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26'): ag = {1.5: 2.5, 2.5: 3.0}.get(ag, ag)      # whole number = profile (0 slow, 1 normal, 2 aggressive, 3 pirate), the rest = its strength (0x3750f30); exactly 3.0 = aggressive at full strength
            assert struct.unpack_from('<I', d, o)[0] == bar; e.append((st + o + 76, struct.pack('<f', 4.0), struct.pack('<f', ag)))
    if mode in ('ticket14', 'ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26'):                    # officers per group, each number stands twice (plans/police/research/4-reinforcements.md, 1.2). Level 1: 3 search, 3 chase (was 15 and 5); level 2: 6 and 4 (was 17 and 8)
        for o, x, y in ((0x28388, 5, 1), (0x28394, 2, 1), (0x288bc, 2, 1), (0x28420, 5, 2), (0x28a8c, 3, 1), (0x2842c, 2, 1), (0x28cd0, 2, 1)):
            assert struct.unpack_from('<2I', d, o) == (x, x); e.append((st + o, struct.pack('<2I', x, x), struct.pack('<2I', y, y)))
    if mode in ('ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26'):      # what police cars may do (RedZoneCarHuntRoleFlags): 1 / 2 ram the rear, 4 poke, 8 / 16 stop left / right, 32 block ahead, 64 follow, 128 head-on, 256 front block. The remake: 120 and 379; without its ramming (1 + 2) at level 2, because I wanted them to stop you without going all out into pirate driving
        for o, x, y in ((0x283bc, 192, 120), (0x28454, 192, 376)): assert struct.unpack_from('<I', d, o)[0] == x; e.append((st + o, struct.pack('<I', x), struct.pack('<I', y)))
    if mode == 'ticket16':                    # shots out of cars (ShootTo): 1 wheels, 2 engine, 4 driver. The remake: nothing at level 1, wheels at level 2
        for o, x, y in ((0x283c0, 7, 0), (0x28458, 7, 1)): assert struct.unpack_from('<I', d, o)[0] == x; e.append((st + o, struct.pack('<I', x), struct.pack('<I', y)))
    if mode in ('ticket12', 'ticket13', 'ticket14', 'ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26'):      # level 3 no longer shares the file of level 1 and 2
        o = 0x284e4 + 60; assert struct.unpack_from('<Q', d, o)[0] == 0xf500acff3d0a15d1 and struct.unpack_from('<Q', d, 0x2857c + 60)[0] == 0xd1e245f7cc423ea; e.append((st + o, struct.pack('<Q', 0xf500acff3d0a15d1), struct.pack('<Q', 0xd1e245f7cc423ea)))
    if mode in ('ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26'): e += wizards(d, st, e) + badge()
    return e

SMITH, WIZARD = 0x468178c5131af6b1, 0xf02bd62839095e0d          # FNV-1 64 of smith_mainline_p / samson_wizard_p
def wizards(d, st, e):
    """every second Smith Mainline in the car lists of the five wanted levels, counted over the groups that are really sent after the edits in e"""
    b = bytearray(d); u = struct.unpack_from; seen = []
    for at, a, c in e: b[at - st:at - st + len(c)] = c
    for p in BARS:
        for f in (p - 0x24, p - 0x30):                       # chase first, then search
            o, n, _ = u('<iII', b, f)
            for g in range(n):
                for w in (0x0c, 0x18):                       # InCar, PlayerInCar
                    q = f + o + 0x40 * g + w; oo, m, _ = u('<iII', b, q)
                    for j in range(m):
                        z = q + oo + 24 * j + 16
                        if u('<Q', b, z)[0] == SMITH and z not in seen: seen.append(z)
    return [(st + z, struct.pack('<Q', SMITH), struct.pack('<Q', WIZARD)) for z in seen[1::2]]

def badge():
    """the unused police car gets the make of its civilian version (samson_wizard) instead of UNDEFINED; its name is in the text tables, names.py"""
    for t, v, fh, size, rd in (A := sds20.Archive(CLEAN / 'tables.sds')).resources():
        if fh != 0x8770f46353b375b: continue
        st = A.pos; d = rd(size); i = d.index(b'samson_wizard_p\0'); f = lambda o, x, y: (st + i + o, x.ljust(32, b'\0'), y.ljust(32, b'\0'))
        return [f(0x54, b'UNDEFINED_BRAND', b'veh_brand_samson'), f(0x94, b'UNDEFINED_LOGO', b'samson')]

def nodes(n):
    yield n
    for k in n.kids: yield from nodes(k)

def disarm(D, keys=('MoveStyle', 'CoverBehaviour', 'OpenSpaceBehaviour', 'CarBehaviour')):
    """fight roles take movement, open space, cover and car actions from the file's own unarmed roles"""
    tac = {D.text(k.attrs[0][1]): k for k in nodes(D.root) if D.text(k.name) == 'TacticType'}; part = lambda t: {D.text(k.name): k for k in tac[t].kids}
    src = part('NoWeapon'); src['CoverBehaviour'] = part('CalmSearch')['CoverBehaviour']; assert D.text(src['CoverBehaviour'].attrs[0][1]) == 'dt_coveraction_search_position'; n = 0
    for r in ROLES:
        if r not in tac: continue
        p = part(r); assert D.text(p['Behaviour'].attrs[0][1]) == 'Attack'
        for key in keys:   # only values the game itself uses together with Behaviour=Attack
            assert len(p[key].attrs) == 1 == len(src[key].attrs); p[key].attrs = [(p[key].attrs[0][0], src[key].attrs[0][1])]; n += 1
    return n

OBSERVER = 'battletactic_policeman_arrest_observer'      # Mafia III's own, used by nobody: stand around him, 3 to 5 m away
def close_in(D):
    """the unarmed officers (levels 1 and 2; from level 3 on they fight with other types) go to him instead of into positions; out of sight they search instead of lurking. Every value is one the game itself uses together with Behaviour=Attack, except the observer file"""
    n = 0
    for k in nodes(D.root):
        if D.text(k.name) != 'TacticType' or D.text(k.attrs[0][1]) not in ROLES: continue
        p = {D.text(x.name): x for x in k.kids}; assert D.text(p['Behaviour'].attrs[0][1]) == 'Attack'
        for key, val in (('MoveTactic', OBSERVER), ('MoveTactic_BattleSearch', 'battletactic_search_for_position'), ('LostEnemyEvalChain', 'expectedenemy_searcher')):
            if key in p: a, b = p[key].attrs[0]; assert D.text(a) == 'xml' and len(p[key].attrs) == 1; p[key].attrs = [(a, D.add(val, D.typ(b)))]; n += 1
    return n

ARREST = 'archetype_tony_base'      # used by nobody: tools/lab/unused_archetypes.py, 3,447 archives with every DLC, long and short name. NOT archetype_enforcer_merc: spawnprofiles.sds gives it to the mercenaries of Stones Unturned under the short name
def arrest_type(D):
    """the file of a type nobody uses gets a copy of the policeman with Mafia III's own unused arrest parts, put together as in archetype_tony_base, role "Guard" (Behaviour Attack)"""
    P = next(m2xml.Doc(d) for d in (rd(size) for t, v, fh, size, rd in sds20.Archive(CLEAN / 'ingame.sds').resources() if t == 'XML') if b'/archetypes/police/archetype_policeman\0' in d[:160]); n = close_in(P)
    for k in nodes(P.root):
        if P.text(k.name) == 'Archetype' and k.attrs:
            i = next(i for i, (a, b) in enumerate(k.attrs) if P.text(a) == 'name'); assert P.text(k.attrs[i][1]) == 'archetype_policeman'; k.attrs[i] = (k.attrs[i][0], P.add('archetype_tony_base', P.typ(k.attrs[i][1]))); n += 1
        if P.text(k.name) != 'TacticType' or P.text(k.attrs[0][1]) not in ROLES: continue
        p = {P.text(x.name): x for x in k.kids}
        for key, val in (('MoveStyle', 'dt_movestyle_type_arrest'), ('OpenSpaceBehaviour', 'dt_openspace_type_arrest'), ('CoverBehaviour', 'dt_coveraction_search_position'), ('BattleConfiguration', 'battle_config_policeman_arrest')):
            a, b = p[key].attrs[0]; assert P.text(a) == 'xml' and len(p[key].attrs) == 1; p[key].attrs = [(a, P.add(val, P.typ(b)))]; n += 1
    D.pool, D.root, D.tail = P.pool, P.root, P.tail; return n

def set_attr(D, n, key, old, new):
    i = next(i for i, (a, b) in enumerate(n.attrs) if D.text(a) == key); a, b = n.attrs[i]; assert old is None or D.text(b) == old, (key, D.text(b)); n.attrs[i] = (a, D.add(new, D.typ(b))); return 1

def chase_style(D):
    """level 2. The remake's officer who comes over runs within 10 m and sprints beyond (dt_movestyle_type_arrest there), its colleagues aim while near. Here both in one: within 5 m he walks and aims, to 12 m he runs and aims, beyond he sprints"""
    n = 0; C = [k for k in nodes(D.root) if D.text(k.name) == 'Case' and any(D.text(a) == 'max' for a, _ in k.attrs)]; far = [k for k in C if any(D.text(a) == 'min' and D.text(b) in ('0', '15', '30') for a, b in k.attrs) and not any(D.text(b) == '50' for _, b in k.attrs)]; assert len(far) == 3 and len(C) == 6
    for k, (a, b, c, d) in zip(far, (('0', '15', '0', '5'), ('15', '30', '5', '12'), ('30', '1000', '12', '1000'))): n += set_attr(D, k, 'min', a, c) + set_attr(D, k, 'max', b, d)
    for k in C:
        if k not in far: n += set_attr(D, k, 'max', '50', '1000')      # danger around him: the original gives no answer above 50
    return n

def fine_style(D):
    """level 1: Mafia III's unused dt_movestyle_type_arrest_safe without aiming IS the remake's dt_movestyle_type_police_fine (run within 30 m, sprint beyond)"""
    n = 0
    for k in nodes(D.root):
        t = {D.text(a): D.text(b) for a, b in k.attrs}
        if 'move_style' in t: n += set_attr(D, k, 'aim', None, 'false')
        if t.get('max') == '50': n += set_attr(D, k, 'max', '50', '1000')
    return n

def quick(D):
    """battle_config_policeman_arrest, used by nobody else: a new place every 0.5 to 0.9 s (the original: at every look), and walking / running may change every 0.5 s after 1 m instead of every 2 to 3 s after 5 m"""
    at = {D.text(k.name): k for k in nodes(D.root)}; n = 0
    for name, key, old, new in (('MoveEvaluationInterval', 'min', '0', '500'), ('MoveEvaluationInterval', 'max', '0', '900'), ('MinDistanceFromLastChange', 'value', '5.0', '1.0'), ('MinDistanceToEnd', 'value', '5.0', '1.0'), ('MoveStyleEvaluationInterval', 'min', '2000', '400'), ('MoveStyleEvaluationInterval', 'max', '3000', '600')): n += set_attr(D, at[name], key, old, new)
    return n

def ticket_pace(D):
    n = 0
    for k in nodes(D.root):
        if D.text(k.name) != 'TacticType' or D.text(k.attrs[0][1]) not in ROLES: continue
        p = {D.text(x.name): x for x in k.kids}
        for key, val in (('MoveStyle', 'dt_movestyle_type_arrest_safe'), ('BattleConfiguration', 'battle_config_policeman_arrest')): a, b = p[key].attrs[0]; p[key].attrs = [(a, D.add(val, D.typ(b)))]; n += 1
    return n

def observer(D):
    """a little nearer, more places to choose from, and a new choice also while he is still running after somebody who moves"""
    n = 0; S = next(k for k in nodes(D.root) if D.text(k.name) == 'Settings'); at = {D.text(k.attrs[0][1]): k for k in S.kids}
    for key, old, new in (('EnumOpenSpaceCount', '15', '60'), ('TacticScopeDistMin', '3.0', '2.5'), ('TacticScopeDistMax', '5.0', '7.0')): assert D.text(at[key].val).strip() == old, (key, D.text(at[key].val)); at[key].val = D.add(new, D.typ(at[key].val)); n += 1
    q = at['EnumOpenSpaceCount']; S.kids.append(m2xml.Node(q.name, D.add('1', D.typ(q.val)), [(q.attrs[0][0], D.add('EnableFullEvalDuringMovement', D.typ(q.attrs[0][1])))], [])); n += 1      # as in battletactic_policeman_arrest
    e = next(k for k in nodes(D.root) if any(D.text(b) == 'C_BattleEvaluator_DistToEnemy' for _, b in k.attrs)); g = e.kids[0]; R = [k for k in g.kids if D.text(k.name) == 'Record']; assert [D.text(k.attrs[0][1]) for k in R] == ['0', '4', '5', '6', '7']
    for k, x in zip(R, ('0', '3', '4', '6', '9')): a, b = k.attrs[0]; assert D.text(a) == 'x'; k.attrs[0] = (a, D.add(x, D.typ(b))); n += 1
    return n

def no_melee(D):
    """nobody gets the melee role (1 -> 0; the remake's shootout file uses 0 as well)"""
    by = {D.text(k.name): k for k in nodes(D.root)}; m = by['MaxMeleeRoleCnt']; assert D.text(m.val) in ('1', '30')
    zero = next(k.val for k in by.values() if k.val and D.text(k.val) == '0' and D.typ(k.val) == D.typ(m.val)); m.val = zero; return 1

def close_fight(D):
    """The armed officers have the types of the DLC's deputies, made for tacticswitching_default: 7 / 10 m for the role CloseCombat, 3 m kept in an attack. police_aggressive has no distances for that role and 1 m."""
    n = no_melee(D); P = {D.text(k.name): (p, k) for p in nodes(D.root) for k in p.kids}; p, m = P['MeleeDropDistance']; near = P['AssaultRoleMinPlayerDistanceToEnemy'][1]; assert D.text(near.val) == '1' and 'CloseCombatEnterDistance' not in P
    near.val = D.add('3', D.typ(near.val)); i = p.kids.index(m)
    for k, (name, v) in enumerate((('CloseCombatEnterDistance', '7'), ('CloseCombatLeaveDistance', '10'))): p.kids.insert(i + 1 + k, m2xml.Node(D.add(name, D.typ(m.name)), D.add(v, D.typ(m.val)), [], []))
    return n + 3

def few_searchers(D):
    """police_aggressive always wants 15 searchers. The city policeman's searcher shoots (dt_openspace_type_support), that of the deputies' types, which our armed officers have, only walks and looks (dt_openspace_type_searcher)."""
    n = no_melee(D); by = {D.text(k.name): k for k in nodes(D.root)}
    for k, (old, new) in {'AssaultRoleMinPlayerDistanceToEnemy': ('1', '3'), 'InitSearcherRoleCnt': ('15', '1'), 'MinSearcherRoleCnt': ('15', '0'), 'MaxSearcherRoleCnt': ('15', '50')}.items(): assert D.text(by[k].val) == old, (k, D.text(by[k].val)); by[k].val = D.add(new, D.typ(by[k].val)); n += 1
    return n

def no_close_combat(D):
    """the program takes 5 m in and 7 m out when the file does not say (0x31bfca0, squared)"""
    n = few_searchers(D); P = {D.text(k.name): (p, k) for p in nodes(D.root) for k in p.kids}; p, m = P['MeleeDropDistance']; assert 'CloseCombatEnterDistance' not in P; i = p.kids.index(m)
    for k, name in enumerate(('CloseCombatEnterDistance', 'CloseCombatLeaveDistance')): p.kids.insert(i + 1 + k, m2xml.Node(D.add(name, D.typ(m.name)), D.add('0', D.typ(m.val)), [], []))
    return n + 2

# values of the remake's tacticswitching_police_fine, where they differ from Mafia III's police_default (used by level 1, 2 and 3 there)
CALM = {'BaseTacticMinTime': ('4', '1'), 'BaseTacticMaxTime': ('6', '3'), 'MaxAssaultRoleCnt': ('3', '0'), 'MaxAssaultApproachRoleCnt': ('3', '0'), 'MaxFlankingRoleCnt': ('1', '0'), 'ActiveCombatantSlotsCount': ('8', '4')}
def stand_by(D):
    n = no_melee(D); by = {D.text(k.name): k for k in nodes(D.root)}
    for k, (old, new) in CALM.items(): assert D.text(by[k].val) == old, (k, D.text(by[k].val)); by[k].val = D.add(new, D.typ(by[k].val)); n += 1
    return n

def put(D, o, old, new):
    """overwrite a word in the string pool; every word there is used by exactly one place"""
    uses = sum((n.name == o) + (n.val == o) + sum((a == o) + (b == o) for a, b in n.attrs) for n in nodes(D.root)); assert uses == 1 and D.text(o) == old and len(new) <= len(old), (uses, D.text(o), old, new)
    D.pool[o + 8:o + 8 + len(old)] = new.encode() + b'\0' * (len(old) - len(new))

def approach_unarmed(D):
    T = D.text; n = disarm(D, ('MoveStyle', 'CoverBehaviour', 'OpenSpaceBehaviour')); done = 0
    for r in [x for x in nodes(D.root) if T(x.name) == 'Reaction']:
        sub = list(nodes(r)); att = lambda k: next((b for x in sub if T(x.name) == k for a, b in x.attrs if T(a) in ('value', 'type')), None)
        dist = next(x.val for x in sub if T(x.name) == 'Float' and any(T(b) == 'distance_max' for a, b in x.attrs)); tac = next((x.val for x in sub if T(x.name) == 'HashName' and any(T(b) == 'tactic_name' for a, b in x.attrs)), None)
        en, cond = att('EnabledIn'), T(att('Condition'))
        if en and T(en) == 'BattleSearch' and cond == 'C_ReactionConditionAlways': put(D, en, 'BattleSearch', 'Known'); put(D, tac, 'Searcher', 'NoWeapon'); done += 1
        elif en and T(en) == 'Known' and T(tac) == 'Assault': put(D, dist, '7.0', '0.0')
        elif cond == 'C_ReactionConditionTimeDelay': put(D, dist, '10.0', '0.00')
    assert done == 1; return n + 1

def approach_and_leave_car(D):
    n = approach_unarmed(D); T = D.text; tac = {T(k.attrs[0][1]): {T(x.name): x for x in k.kids} for k in nodes(D.root) if T(k.name) == 'TacticType'}
    a, b = tac['NoWeapon']['CarBehaviour'], tac['Base']['CarBehaviour']; assert T(a.attrs[0][1]) == 'dt_caraction_idle' and T(b.attrs[0][1]) == 'dt_caraction_police_force'
    a.attrs = [(a.attrs[0][0], b.attrs[0][1])]; far = 0
    for r in [x for x in nodes(D.root) if T(x.name) == 'Reaction']:
        sub = list(nodes(r))
        if any(x.val and T(x.val) == 'NoWeapon' for x in sub):
            d = next(x.val for x in sub if T(x.name) == 'Float' and any(T(v) == 'distance_max' for u, v in x.attrs)); put(D, d, T(d), '60.0'); far += 1
    assert far == 1; return n + 2

def approach_calm(D):
    n = approach_at_8m(D, '4.0'); T = D.text; tac = {T(k.attrs[0][1]) for k in nodes(D.root) if T(k.name) == 'TacticType'}; assert 'CalmRecognition' in tac; hit = 0
    for x in nodes(D.root):
        if T(x.name) == 'HashName' and any(T(b) == 'tactic_name' for a, b in x.attrs) and T(x.val) == 'NoWeapon': x.val = D.add('CalmRecognition', 1); hit += 1
    assert hit == 1; return n

def approach_at_4m(D): return approach_at_8m(D, '4.0')

def approach_at_8m(D, metres='8.0'):
    n = approach_unarmed(D); T = D.text; hit = 0
    for r in [x for x in nodes(D.root) if T(x.name) == 'Reaction']:
        sub = list(nodes(r))
        if not any(x.val and T(x.val) == 'NoWeapon' for x in sub): continue
        imp = next(x for x in sub if T(x.name) == 'Impulse'); d = imp.kids[0]; assert len(imp.kids) == 1 and T(d.val) in ('16.0', '12.0'); put(D, d.val, T(d.val), metres)
        for name, value in (('test_always', 'true'), ('check_obstacles', 'false')):
            imp.kids.append(m2xml.Node(D.add('Bool'), D.add(value, 1), [(D.add('name'), D.add(name))], []))
        hit += 1
    assert hit == 1; return n + 3

POLICE = ['characters/ai/police/ai_police_lvl1'] + ['characters/ai/police/ai_police_%s_lvl%d' % (k, n) for k in ('triggerman', 'shotgunner', 'machinegunner', 'sniper') for n in (1, 2, 3)]
def no_punch_tag(D): return no_punch(D, [('bp_ai_type', 'police')])   # the game's own action_states and config use this tag the same way

def no_punch(D, tags=None):
    tags = tags or [('spawn_profile_source', v) for v in POLICE]
    T = D.text; at = lambda n: {T(a): T(b) for a, b in n.attrs}; hit = [n for n in nodes(D.root) if T(n.name) == 'attack' and at(n).get('name') == 'get_off_me_attack']; assert len(hit) == 1
    who = next(k for k in hit[0].kids if T(k.name) == 'character_tags'); assert any(at(k) == {'key': 'melee', 'value': 'disable', 'exists': 'false'} for k in who.kids)
    for tag, v in tags: who.kids.append(m2xml.Node(D.add('tag'), 0, [(D.add('key'), D.add(tag)), (D.add('value'), D.add(v)), (D.add('exists'), D.add('false'))], []))   # same form as general_action_13
    return len(tags)

# street patrols: Champions to Protectors by district; men on foot weigh as much as all cars together, as in default_template (1 to 1), so the number of cars stays. The slower the police of a district by the game's own table (policeDelayTime 0 / 5 / 10 to 15), the older its cars
MIX = {'new': (4, 1, ('french_ward', 'frisco_fields', 'magnolia')), 'mixed': (1, 1, ('downtown', 'industry_row', 'shipyard')), 'old': (1, 3, ('wharf', 'irish_point', 'west_marais'))}
SETS = '/config/game/persistent_police/%s_district_sets'
def patrols():
    new = lambda D, tag, kids=(), **a: m2xml.Node(D.add(tag), 0, [(D.add(k), D.add(v)) for k, v in a.items()], list(kids))
    def templates(D):
        top = one(D, [D.root] if D.text(D.root.name) == 'PersistentPolice' else D.root.kids, 'PersistentPolice'); T = one(D, top.kids, 'SectorTemplates'); P = one(D, top.kids, 'SectorPatrols')
        c = clone(D, one(D, P.kids, 'Patrol', name='vehicle_2pistol'), {'vehicle_2pistol': 'vehicle_2pistol_protector', 'smith_mainline_p': 'samson_wizard_p'}); P.kids.append(c)
        for k, (smith, wizard, _) in MIX.items():
            T.kids.append(new(D, 'Template', [new(D, 'TemplateData', patrolName=n, **({'ratio': str(x)} if x > 1 else {})) for n, x in (('onfoot_1pistol', smith + wizard), ('vehicle_2pistol', smith), ('vehicle_2pistol_protector', wizard))], name='po_' + k))
        return 4
    def district(k):
        def f(D):
            n = 0
            for x in nodes(D.root):
                if D.text(x.name) == 'SetData': assert at(D, x)['templateName'] == '_generic_police_template_sets/default_template'; i = next(i for i, (a, b) in enumerate(x.attrs) if D.text(a) == 'templateName'); x.attrs[i] = (x.attrs[i][0], D.add('_generic_police_template_sets/po_' + k)); n += 1
            return n
        return f
    return {'/config/game/persistent_police/_generic_police_template_sets': templates, **{SETS % d: district(k) for k, (_, _, ds) in MIX.items() for d in ds}}

def car_idle(D):
    """police passengers: shoot -> idle (the game's own car files also use idle without a duration)"""
    a = lambda n: {D.text(x): (i, y) for i, (x, y) in enumerate(n.attrs)}; hit = [n for n in nodes(D.root) if 'carAction' in a(n) and D.text(a(n)['carAction'][1]) == 'shoot']; assert len(hit) == 1
    idle = next(a(n)['carAction'][1] for n in nodes(D.root) if 'carAction' in a(n) and D.text(a(n)['carAction'][1]) == 'idle'); i = a(hit[0])['carAction'][0]; hit[0].attrs[i] = (hit[0].attrs[i][0], idle); return 1

def car_mark(D):
    """police passengers: "shoot" stays, its probability becomes 100.25, the mark the plugin looks for (dice 0 to 100, one entry only: nothing else changes)"""
    a = lambda n: {D.text(x): (i, y) for i, (x, y) in enumerate(n.attrs)}; hit = [n for n in nodes(D.root) if 'carAction' in a(n) and D.text(a(n)['carAction'][1]) == 'shoot']; assert len(hit) == 1
    i, y = a(hit[0])['probability']; assert D.text(y) == '100'; hit[0].attrs[i] = (hit[0].attrs[i][0], D.add('100.25', D.typ(y))); return 1

def melee_rank(D):
    """police brain: close combat 24000/24001 -> 12000, below PoliceForceAttack (18000), above patrol"""
    v = [n for n in nodes(D.root) if D.text(n.name).strip() == 'BaseDesirability' and n.val]; low = next(n.val for n in v if D.text(n.val).strip() == '12000'); hit = [n for n in v if D.text(n.val).strip() in ('24000', '24001')]; assert len(hit) == 2
    for n in hit: assert D.typ(n.val) == D.typ(low); n.val = low
    return 2

# The arrest as a melee move. The remake made its Police_Arrest by copying the paired knife attack; here the same copies, under the names of the joint states that carry the scenes (tools/index_swap.py, mods/police-anim).
CUFF, FREE = 'SC_Kill_Tommy_Bouncer_Frisk_Walk_Up', 'SC_Vitos_Safehouse_Drag_Body_Drop'
def clone(D, n, new):
    t = lambda o: D.add(new.get(D.text(o), D.text(o)), D.typ(o))
    return m2xml.Node(t(n.name), t(n.val) if n.val else 0, [(t(a), t(b)) for a, b in n.attrs], [clone(D, k, new) for k in n.kids])
def at(D, n): return {D.text(a): D.text(b) for a, b in n.attrs}
def one(D, kids, tag_, **want):
    r = [k for k in kids if D.text(k.name) == tag_ and all(at(D, k).get(a) == b for a, b in want.items())]; assert len(r) == 1, (tag_, want, len(r)); return r[0]
def copy_state(D, old, new):
    """copies an action_state and puts the copy right behind the original"""
    top = next(n for n in nodes(D.root) if any(D.text(k.name) == 'action_state' for k in n.kids)); o = one(D, top.kids, 'action_state', name=old); c = clone(D, o, new); top.kids.insert(top.kids.index(o) + 1, c); return top, c
def copy_transition(D, top, group, **cond):
    """copies the transition of a group that has this condition"""
    g = one(D, top.kids, 'transition_group', name=group); r = [k for k in g.kids if any(all(at(D, c).get(a) == b for a, b in cond.items()) for c in k.kids)]; assert len(r) == 1, (group, cond, len(r)); return g, r[0]
def arrest_ai(D):
    top, _ = copy_state(D, 'Melee_Blade_Paired', {'Melee_Blade_Paired': CUFF})
    st = one(D, top.kids, 'action_state', name=CUFF); next(iter(k for k in st.attrs if D.text(k[0]) == 'damage_table')); st.attrs = [(a, D.add('Melee_Blade_Paired') if D.text(a) == 'damage_table' else b) for a, b in st.attrs]
    g, t = copy_transition(D, top, 'enemy_attacks', key='ai_melee', value='blade_paired'); g.kids.append(clone(D, t, {'Melee_Blade_Paired': CUFF, 'blade_paired': 'police_arrest'}))
    g, t = copy_transition(D, top, 'sync_anim_hit_reacts', type='on_hit', hit_react='Melee_Blade_Paired_Counter_Attack'); g.kids.insert(g.kids.index(t) + 1, clone(D, t, {'Melee_Blade_Paired_Counter_Attack': FREE})); return 3
def arrest_hero(D):
    top, _ = copy_state(D, 'Melee_Blade_Paired_Counter_Attack', {'Melee_Blade_Paired_Counter_Attack': FREE})
    copy_state(D, 'melee_blade_paired_def', {'melee_blade_paired_def': 'police_arrest_def', 'Paired_Counter_Attack': 'Arrest_Counter_Attack'})
    g = one(D, top.kids, 'transition_group', name='Paired_Counter_Attack'); top.kids.insert(top.kids.index(g) + 1, clone(D, g, {'Paired_Counter_Attack': 'Arrest_Counter_Attack', 'Melee_Blade_Paired_Counter_Attack': FREE}))
    g, t = copy_transition(D, top, 'hero_hit_reacts', type='on_hit', hit_react='Melee_Blade_Paired'); g.kids.insert(g.kids.index(t) + 1, clone(D, t, {'Melee_Blade_Paired': CUFF, 'melee_blade_paired_def': 'police_arrest_def'})); return 4

def lethal_hero(D):
    """arrest_hero, and the four ways into Takedown_Brutal_Police no longer ask for policemen: they fall through to Takedown_Brutal like everybody else"""
    n = arrest_hero(D); hit = 0
    for t in nodes(D.root):
        if D.text(t.name) != 'transition' or at(D, t).get('state') != 'Takedown_Brutal_Police': continue
        o = one(D, t.kids, 'condition', type='or'); c = one(D, o.kids, 'condition', key='bp_ai_type', value='police'); one(D, o.kids, 'condition', key='bounty_target', value='true'); o.kids.remove(c); hit += 1
    for t in nodes(D.root):      # the finisher against a wall on a stunned man (bare hands or pistol) leaves policemen out; NoKnife still protects bounty targets and pedestrians
        if D.text(t.name) != 'transition' or at(D, t).get('state') != 'Takedown_Stun_Melee_Env': continue
        one(D, t.kids, 'condition', type='descriptor', value='NoKnife', exists='false'); t.kids.remove(one(D, t.kids, 'condition', key='bp_ai_type', value='police', exists='false')); hit += 1
    assert hit == 6, hit; return n + hit

def xml_edits(mode, f='ingame.sds'):
    if f == 'temp_tables.sds': return apply(f, {'/config/ai/brains/ai_brain_police_force': melee_rank, **({'/config/game/melee/attacks': no_punch} if mode == 'ticket8' else {'/config/game/melee/attacks': no_punch_tag} if mode == 'ticket9' or mode in LATE else {}), **({'/config/game/melee/action_states_ai': arrest_ai, '/config/game/melee/action_states': lethal_hero if mode in ('ticket13', 'ticket14', 'ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26') else arrest_hero} if mode in ('ticket11', 'ticket12', 'ticket13', 'ticket14', 'ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26') else {}), **(patrols() if mode in ('ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26') else {})})
    want = {'archetypes/police/archetype_policeman': disarm}
    if mode != 'holdfire': want.update({'archetypes/police/archetype_policeman_' + x: disarm for x in ('shotgunner', 'mg', 'sniper')}); want['tactics_switching/tacticswitching_police_default'] = no_melee
    if mode in ALL[3:]:
        foot = lambda D: disarm(D, ('MoveStyle', 'CoverBehaviour', 'OpenSpaceBehaviour')); want = {k: foot if v is disarm else v for k, v in want.items()}; want['tactics_switching/tacticswitching_police_aggressive'] = no_melee
    if mode == 'ticket3': want = {k: approach_unarmed if k.startswith('archetypes/') else v for k, v in want.items()}
    if mode == 'ticket4': want = {k: approach_and_leave_car if k.startswith('archetypes/') else v for k, v in want.items()}
    if mode in ('ticket5', 'ticket6', 'ticket7'): want = {k: (approach_at_8m if mode == 'ticket5' else approach_at_4m) if k.startswith('archetypes/') else v for k, v in want.items()}
    if mode == 'ticket7': want = {k: approach_calm if k.startswith('archetypes/') else v for k, v in want.items()}
    if mode in ('ticket12', 'ticket13', 'ticket14', 'ticket15', 'ticket16', 'ticket17', 'ticket18', 'ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26'): want['tactics_switching/tacticswitching_police_default'] = stand_by
    if mode == 'ticket2': want['tactics_switching/tacticswitching_default'] = no_melee
    if mode == 'ticket26': want['tactics_switching/tacticswitching_police_aggressive'] = no_close_combat
    if mode == 'ticket25': want['tactics_switching/tacticswitching_police_aggressive'] = few_searchers
    if mode == 'ticket24': want['tactics_switching/tacticswitching_police_aggressive'] = close_fight
    if mode.startswith('ticket'): want.update({k: (lambda D, v=v: v(D) + close_in(D)) for k, v in want.items() if k.startswith('archetypes/')} if mode in ('ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26') else {}); want.update({'eval_movetarget/' + OBSERVER: observer} if mode in ('ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26') else {}); want.update({'archetypes/' + ARREST: arrest_type} if mode in ('ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26') else {}); want.update({**{k: (lambda D, v=v: v(D) + ticket_pace(D)) for k, v in want.items() if k.startswith('archetypes/police/')}, 'decision_trees/movestyle/dt_movestyle_type_arrest': chase_style, 'decision_trees/movestyle/dt_movestyle_type_arrest_safe': fine_style, 'configuration/battle_config_policeman_arrest': quick} if mode in ('ticket23', 'ticket24', 'ticket25', 'ticket26') else {}); want['decision_trees/caraction/dt_caraction_police_force'] = car_mark if mode in ('ticket19', 'ticket20', 'ticket21', 'ticket22', 'ticket23', 'ticket24', 'ticket25', 'ticket26') else car_idle
    return apply(f, {'/config/ai/battle/' + k: v for k, v in want.items()})

def apply(f, want):
    out = []; A = sds20.Archive(CLEAN / f)
    for t, v, fh, size, rd in A.resources():
        if t != 'XML': continue
        st = A.pos; d = rd(size); name = next((w for w in want if (w + '\0').encode() in d[:160]), None)
        if not name: continue
        D = m2xml.Doc(d); order = next(o for o in ('bfs', 'dfs') if D.bytes(o) == d); n = want.pop(name)(D); new = D.bytes(order)
        assert new != d; print('   ', name.split('/')[-1], n, 'settings'); out.append((st, d, new))
    assert not want, want
    return out

def build(only=None):
    for mode in ([only] if only else ALL):
        (OUT / mode).mkdir(parents=True, exist_ok=True)
        for f in FILES:
            e = table_edits(mode) if f == 'tables.sds' else None if mode == 'offences' or (f == 'temp_tables.sds' and not mode.startswith('ticket')) else xml_edits(mode, f)
            if e and any(len(x[1]) != len(x[2]) for x in e): print(' ', mode, f, sds20_patch.replace(CLEAN / f, OUT / mode / f, {x[0]: x[2] for x in e}), 'resources checked, resized')
            elif e: print(' ', mode, f, sds20_patch.patch(CLEAN / f, OUT / mode / f, e), 'resources checked')
            else: shutil.copy2(CLEAN / f, OUT / mode / f)

def remember():
    k = OUT / 'known.txt'; old = set(k.read_text().split()) if k.exists() else set(); new = old | {sha(q) for q in [CLEAN / f for f in FILES] + list(OUT.glob('*/*.sds'))}
    if new != old: k.write_text('\n'.join(sorted(new)) + '\n')
    return new

def main(a):
    if a not in ('status', 'build') and subprocess.run(['pgrep', '-i', '^mafia3defin'], capture_output=True).stdout: sys.exit('Close the game first.')
    known = {}
    for f in FILES:
        if not (CLEAN / f).exists(): shutil.copy2(GAME / f, CLEAN / f); print('clean copy saved:', f)
    if a == 'build' and len(sys.argv) > 2: build(sys.argv[2])
    elif a == 'build' or not (OUT / 'ticket13/temp_tables.sds').exists(): build()
    S = {'off': CLEAN, **{m: OUT / m for m in ALL if all((OUT / m / f).exists() for f in FILES)}}; now = [sha(GAME / f) for f in FILES]
    state = next((m for m, p in S.items() if [sha(p / f) for f in FILES] == now), 'an older build of ours' if set(now) <= remember() else 'unknown')
    if a in S:
        for f, h in zip(FILES, now):
            if h not in remember(): sys.exit(f'{f} in the game is none of our versions; nothing changed.')
        for f in FILES: shutil.copy2(S[a] / f, GAME / f)
        state = a
    elif a not in ('status', 'build'): sys.exit(__doc__)
    print('police mod:', state)
main(sys.argv[1] if len(sys.argv) > 1 else 'status')

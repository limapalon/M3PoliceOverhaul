# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon
"""Four of Hangar 13's deputies that nothing in the game uses become policemen (combinables/spawnprofiles.sds).   usage: deputies.py on | off | status | build
characters/ai/sheriff/ai_enemy_sheriff_hunter_{triggerman,shotgunner,machinegunner,rifleman}_lvl2: named by no mission, table or script (tools/lab/profile_users.py). Their tag sets say bp_ai_type = enemy, twice each; here they say police. They also say hunter = true: a car with a hunter in it gets the red icon on the map instead of the police one (0x2f077d0), so I had red cars with blue men in them. Here it says false.
Who is spawned without the police naming a fighting type (the station, patrols) takes it from the tag bp_archetype, and that decides the side: ..._sheriff = enemy (right profile, still side 2). Here it names the ones the city's officers have (archetype_police_triggerman ..., known to behavior_profiles.sds). Clothes, voice, weapons and everything else stay.
All other deputies, so also those of the missions, are untouched. The plugin sends these four in Sinclair in the place of the city's officers. Same size, 192 bytes changed."""
import sys, shutil, hashlib, pathlib, subprocess, os, struct
W = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / 'tools')); import sds20, sds20_patch
GAME = pathlib.Path(os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III')) / 'sds_retail/combinables/spawnprofiles.sds'; CLEAN = W / 'clean/spawnprofiles.sds'; OUT = W / 'mods/police/build/deputies/spawnprofiles.sds'
SHA = ('5699953ac2af96ad8b911bc569eea20d850d27ba', '4ef09076fb307ca3013752c737248413e37e4d25')      # the originals of GOG and Steam (build 25957813)
sha = lambda p: hashlib.sha1(p.read_bytes()).hexdigest()
def f64(s, h=0xcbf29ce484222325):
    for c in s.encode(): h = ((h * 0x100000001b3) & (1 << 64) - 1) ^ c
    return struct.pack('<Q', h)
ENEMY, POLICE, SIDE, HUNTER, SHERIFF, SECOND, TRUE, FALSE = f64('enemy'), f64('police'), f64('bp_ai_type'), f64('hunter'), f64('sheriff'), struct.pack('<Q', 0x8f048bb1a7849b72), f64('true'), f64('false')      # SECOND = tag of the second strength
FIGHT = {f64(a): f64(b) for a, b in (("triggerman_sheriff", "archetype_police_triggerman"), ("shotgunner_sheriff", "archetype_police_shotgunner"), ("machinegunner_sheriff", "archetype_police_machinegunner"), ("rifleman_sheriff", "archetype_police_sniper"))}; KIND = f64("bp_archetype")
def places(d):
    r, at, all_ = [], d.find(HUNTER), []
    while at >= 0: all_.append(at); at = d.find(HUNTER, at + 8)
    assert len(all_) == 12
    for k, a in enumerate(all_):
        end = min(a + 0x400, all_[k + 1] - 0x60 if k < 11 else a + 0x400)
        if SECOND not in d[a:end]: continue
        e = (a - 0x48, a - 0x2c); assert all(d[x:x + 8] == ENEMY for x in e) and SIDE in d[a - 0x90:a - 0x48] and SHERIFF in d[a:end]
        h = [i for i in range(a + 8, a + 0x60) if d[i:i + 8] == TRUE]; assert len(h) == 2; r += [(x, ENEMY, POLICE) for x in e] + [(x, TRUE, FALSE) for x in h]
        k = d.index(KIND, a); w = [(i, d[i:i + 8]) for i in range(k + 8, k + 0x60) if d[i:i + 8] in FIGHT]; assert len(w) == 2 and w[0][1] == w[1][1]; r += [(i, v, FIGHT[v]) for i, v in w]
    assert len(r) == 24 and len({v for _, v, _ in r}) == 6; return r
def build():
    if not CLEAN.exists():
        assert sha(GAME) in SHA, 'the installed file is not the original'; shutil.copy2(GAME, CLEAN)
    assert sha(CLEAN) in SHA; A = sds20.Archive(CLEAN); (t, v, fh, size, rd), = [r for r in A.resources()][:1]; A = sds20.Archive(CLEAN)
    for t, v, fh, size, rd in A.resources(): st = A.pos; d = rd(size)
    P = places(d); OUT.parent.mkdir(parents=True, exist_ok=True); sds20_patch.patch(CLEAN, OUT, [(st + p, x, y) for p, x, y in P])
    b = next(rd(size) for t, v, fh, size, rd in sds20.Archive(OUT).resources()); w = [i for i in range(0, len(d), 1 << 16) if d[i:i + (1 << 16)] != b[i:i + (1 << 16)]]
    n = sum(x != y for i in w for x, y in zip(d[i:i + (1 << 16)], b[i:i + (1 << 16)])); assert len(b) == len(d) and n <= 192 and b.count(TRUE) == d.count(TRUE) - 8 and b.count(ENEMY) == d.count(ENEMY) - 8 and b.count(POLICE) == d.count(POLICE) + 8
    print('built:', OUT, 'changed at', ['%x' % p for p, x, y in P], n, 'bytes')
def running(): return subprocess.run(['pgrep', '-i', '^mafia3defin'], capture_output=True).returncode == 0
def status(): h = sha(GAME); return 'off' if h in SHA else 'on' if OUT.exists() and h == sha(OUT) else 'UNKNOWN FILE'
def main(c):
    if c == 'build': return build()
    if c in ('on', 'off'):
        if running(): sys.exit('Close the game first.')
        if status() == 'UNKNOWN FILE': sys.exit('The installed file is neither the original nor ours, left alone.')
        if c == 'on' and not OUT.exists(): build()
        src = OUT if c == 'on' else CLEAN; assert src.exists(); shutil.copyfile(src, GAME); assert sha(GAME) == sha(src)
    print('deputies:', status())
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'status')

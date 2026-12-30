# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon
"""The seven deputies of the sheriff's station in Sinclair become policemen (DLC "Faster, Baby!", quest_dlc01_sheriff_ambient_s.sds).   usage: station.py on | off | status | build
Hangar 13's own background quest for the station, too good to leave unused: two floors, walking paths, chairs to sleep and smoke on. The game loads it by itself within 200 m, but its script (f59272b04bf3d5a3) only calls the men while the first parts of the missions jailbreak or sheriffs_trap run;
with no mission it ends without doing anything. Here "jailbreak does not run" leads straight to calling them (node 4, output 4: node 60 instead of 63, one number); the break-in (steal_ledger) is asked first as before and keeps them away. The seven spawners name the
mission deputies (side enemy) of the strengths 1, 2 and 3, 28 places; here they name the policemen made by deputies.py. The zone's note says Police Property. Same size, 233 bytes. Without the DLC there is nothing to do."""
import sys, shutil, hashlib, pathlib, subprocess, os, struct
W = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / 'tools')); import sds20, sds20_patch
GAME = pathlib.Path(os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III')) / 'dlc/598020/content300/sds/script/dlc01/quest_dlc01_sheriff_ambient_s.sds'; CLEAN = W / 'clean' / GAME.name; OUT = W / 'mods/police/build/station' / GAME.name
SHA = ('1bd9db669c22e0610211ad051c02e6a5cebf5a7b', '3988c11292d5c05a5299882f4a0fd88a118b0051')      # the originals of GOG and Steam (build 25957813)
sha = lambda p: hashlib.sha1(p.read_bytes()).hexdigest()
BEFORE = '31330af104000000b10f5b1f0100000004040000009f764bce0800000001000000'      # what stands before the number of the owner (0x2468 in the GOG file, 0x240d in Steam's: another length of the header)
def f64(s, h=0xcbf29ce484222325):
    for c in s.encode(): h = ((h * 0x100000001b3) & (1 << 64) - 1) ^ c
    return struct.pack('<Q', h)
KINDS = {(k, l): (f64('characters/ai/sheriff/ai_enemy_sheriff_%s_lvl%d' % (k, l)), f64('characters/ai/sheriff/ai_enemy_sheriff_hunter_%s_lvl2' % k)) for k in ('triggerman', 'shotgunner', 'machinegunner') for l in (1, 2, 3)}      # every man is listed with three strengths (the story decides) and a default of strength 1. Exchange all of them: with strength 1 alone a save further on still gets the enemies (red, and one hit me with his shotgun)
def build():
    if not CLEAN.exists():
        assert sha(GAME) in SHA, 'the installed file is not the original'; shutil.copy2(GAME, CLEAN)
    assert sha(CLEAN) in SHA; A = sds20.Archive(CLEAN); e = []
    for t, v, fh, size, rd in A.resources():
        if fh != 0x12a316958e4dc31e: continue
        st = A.pos; d = rd(size)
        for k, (a, b) in KINDS.items():
            i = d.find(a); n = 0
            while i >= 0: e.append((st + i, a, b)); n += 1; i = d.find(a, i + 8)
            assert n == {'triggerman': 2, 'shotgunner': 3, 'machinegunner': 2}[k[0]] * (2 if k[1] == 1 else 1), (k, n)
    A = sds20.Archive(CLEAN)
    for t, v, fh, size, rd in A.resources():
        if fh != 0xf59272b04bf3d5a3: continue
        st = A.pos; d = rd(size); a, b = struct.pack('<I', 63 << 8 | 0x82), struct.pack('<I', 60 << 8 | 0x82); i = d.index(a); assert d.count(a) == 1 and d[i - 33:i].hex() == BEFORE, d[i - 33:i].hex(); e.append((st + i, a, b))
    A = sds20.Archive(CLEAN)
    for t, v, fh, size, rd in A.resources():      # the zone names the text of the note that pops up (tag zonetextid): "Enemy Turf" -> "Police Property", as at the stations of the city; the word on the small map comes from the plugin
        if fh != 0xa5e08962cd2e614e: continue
        st = A.pos; d = rd(size); a, b = struct.pack('<Q', 17539850607189807295), struct.pack('<Q', 18048608452819022438); assert d.count(a) == 1; e.append((st + d.index(a), a, b))
    assert len(e) == 30; OUT.parent.mkdir(parents=True, exist_ok=True); n = sds20_patch.patch(CLEAN, OUT, e); print('built:', OUT, len(e), 'places,', n, 'files inside')
def running(): return subprocess.run(['pgrep', '-i', '^mafia3defin'], capture_output=True).returncode == 0
def status():
    if not GAME.exists(): return 'no DLC'
    h = sha(GAME); return 'off' if h in SHA else 'on' if OUT.exists() and h == sha(OUT) else 'UNKNOWN FILE'
def main(c):
    if c == 'build': return build()
    if c in ('on', 'off') and GAME.exists():
        if running(): sys.exit('Close the game first.')
        if status() == 'UNKNOWN FILE': sys.exit('The installed file is neither the original nor ours, left alone.')
        if c == 'on' and not OUT.exists(): build()
        src = OUT if c == 'on' else CLEAN; assert src.exists(); shutil.copyfile(src, GAME); assert sha(GAME) == sha(src)
    print('station:', status())
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'status')

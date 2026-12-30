#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Get Michael Grecco as its cutscene shows it: Vito in his leather jacket, with a Trench 1938 and a Masterson Semi-Auto.   usage: vito.py on | off | status | check | package <sds_retail with the originals> <spawnprofiles.sds to build on> <out folder>
Clothes: the mission's Vito (all four outfits of his spawner) and the Vitos of the cutscenes 0320 and 0340 (0310 shows the mission's own Vito).
Weapons: the label set that only Vito's profiles use: Pasadena AR30 (95 %) or Binya (5 %) -> Trench 1938; sidearm of the third strength (FAF 33) -> Masterson, with one new rule for it in behavior_profiles.sds. This holds for the friendly Vito in the whole game; the hostile one keeps his guns.
spawnprofiles.sds is shared with mods/police/deputies.py: only Vito's bytes are changed and changed back, whatever else is in the file. deputies.py refuses a file it does not know: switch this off first, then deputies.py, then this on again."""
import sys, os, struct, pathlib, shutil, subprocess, tempfile
W = pathlib.Path(__file__).resolve().parents[2]; H = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(W / 'tools')); import sds20, sds20_patch, genr
GAME = pathlib.Path(os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III')); B = GAME / 'sds_retail'; KEEP = H / 'original'
def f64(s, h=0xcbf29ce484222325):
    for c in s.encode(): h = ((h * 0x100000001b3) & (1 << 64) - 1) ^ c
    return struct.pack('<Q', h)
q = lambda x: struct.pack('<Q', x)
POLO, COAT, APRON, LEATHER, LEATHER2 = q(0x2c3d4b2c18c0446c), q(0x6f221bf80baf5a88), q(0x6f2221f80baf6545), q(0x597eef39c5a3037f), q(0x640598d513327518)
SAME = {'script/quest_get_grecco_p.sds': ((POLO, LEATHER, 2), (COAT, LEATHER, 1), (APRON, LEATHER, 1)), 'cutscenes/fmv/act_2/fmv_0320_a2_get_grecco.sds': ((q(0xf754e5077c471a91), LEATHER2, 1),), 'cutscenes/fmv/act_2/fmv_0340_a2_greccos_demise.sds': ((q(0x9b9c7dd45a61a7c7), LEATHER2, 1),)}
RULES, PROFILES = 'combinables/behavior_profiles.sds', 'combinables/spawnprofiles.sds'
AR, BINYA, TRENCH, THIRD, MASTERSON = f64('ar_pasa_ar30'), f64('smg_binya'), f64('smg_trench_1938'), q(0x8f048bb1a7849b73), f64('p_mast_sa')
def items(p):
    A = sds20.Archive(p); o = []
    for t, v, fh, size, rd in A.resources(): at = A.pos; o.append((t, fh, at, rd(size)))
    return o
def find(d, k, a=0, b=None):
    r = []; i = d.find(k, a, b)
    while i >= 0: r.append(i); i = d.find(k, i + 1, b)
    return r
def dress(src, dst, table):
    E = []; n = {a: 0 for a, _, _ in table}
    for t, fh, at, d in items(src):
        if t != 'Generic': continue
        for a, b, _ in table:
            for i in find(d, a): E.append((at + i, a, b)); n[a] += 1
    if any(n[a] != c for a, _, c in table): raise ValueError('%s: outfits not as expected' % src)
    sds20_patch.patch(src, dst, E)
def vito_block(d):
    """the label set with Vito's weapons: primary (two entries, 95 and 5 of 100) right behind his name, the sidearm in front of it"""
    r = []; f = struct.pack('<2f', .95, .05); w = lambda a, b: a + f[:4] + b + f[4:]
    for on, P, S in ((False, (AR, BINYA), THIRD), (True, (TRENCH, TRENCH), MASTERSON)):
        for i in find(d, w(*P)):
            a = i - 400; name = [x for x in find(d, f64('Vito'), max(a, 0), i)]; key = find(d, f64('bp_secondary_weapon'), max(a, 0), i); tags = d.find(P[0] + P[1], i + 24, i + 80)
            if len(name) != 2 or len(key) != 1 or tags < 0: continue
            side = find(d, S, key[0], name[0])
            who = max((d.rfind(f64(x), max(i - 900, 0), i), x) for x in ('friend', 'enemy'))[1]      # the hostile Vito of the betrayal has a set of his own: left alone
            if len(side) == 2 and who == 'friend': r.append((on, i, tags, side))
    if len(r) != 1: raise ValueError("Vito's labels not found (%d places)" % len(r))
    return r[0]
def arm(src, dst, on):
    (at, d), = [(a, d) for t, fh, a, d in items(src) if len(d) > 1000000]; now, i, tags, side = vito_block(d)
    if now == on: raise ValueError('already so')
    P, N = ((AR, BINYA), (TRENCH, TRENCH)) if on else ((TRENCH, TRENCH), (AR, BINYA)); S, M = (THIRD, MASTERSON) if on else (MASTERSON, THIRD)
    sds20_patch.patch(src, dst, [(at + i, P[0], N[0]), (at + i + 12, P[1], N[1]), (at + tags, P[0], N[0]), (at + tags + 8, P[1], N[1])] + [(at + x, S, M) for x in side])
def rule(src, dst):
    (at, d), = [(a, d) for t, fh, a, d in items(src) if t == 'Generic' and b'GENR' in d[:400] and THIRD in d and MASTERSON not in d]; g = genr.Genr(d); toc, ts = g.sections[0][1], g.sections[1][1]; old, new = 0x0d6066348fe6010c, 0x0d6066348fe6010e
    k = next(i for i, x in enumerate(ts) if x[0] == 2 and x[1] == old); s = k - 3
    if ts[s][:1] != (2,) or ts[s][2] != 0xe6e69f8f or ts[k + 1][2] != struct.pack('<I', 42) or THIRD not in ts[k + 2][2] or q(new) in d: raise ValueError('rule not as expected')
    e = next(i for i in range(k, len(ts)) if ts[i][0] == 2 and ts[i][2] == 0xe6e69f8f); r = list(ts[s:e]); r[2] = (4, r[2][1], q(new)); r[3] = (2, new, r[3][2]); r[4] = (4, r[4][1], struct.pack('<I', 2)); r[5] = (4, r[5][1], r[5][2].replace(THIRD, MASTERSON)); ts[e:e] = r
    n = next(i for i in range(s, 0, -1) if ts[i][0] == 4 and ts[i][2] == struct.pack('<I', 4)); ts[n] = (4, ts[n][1], struct.pack('<I', 5)); n = next(i for i, x in enumerate(toc) if x[0] == 4 and x[2] == struct.pack('<I', 6)); toc[n] = (4, toc[n][1], struct.pack('<I', 7)); n = next(i for i, x in enumerate(toc) if x[0] == 4 and x[2] == q(old)); toc[n + 1:n + 1] = [(4, toc[n][1], q(new))]
    out = g.build(); sds20_patch.replace(src, dst, {at: out}, lambda b, o, w: (b[0], b[1], b[2] + len(w) - len(o), b[3]))
def make(work):
    """the four files that belong to this mod alone, from the kept originals"""
    for f, t in SAME.items(): (work / f).parent.mkdir(parents=True, exist_ok=True); dress(KEEP / f, work / f, t)
    (work / RULES).parent.mkdir(parents=True, exist_ok=True); rule(KEEP / RULES, work / RULES)
def package(originals, profiles, out):
    """for a package builder: the five changed archives below out/, from a folder with the originals of one edition (its sds_retail) and the spawnprofiles.sds to build on (the original, or the one with the deputies)"""
    originals, out = pathlib.Path(originals), pathlib.Path(out)
    if str(out.resolve()).startswith((str(GAME), '/mnt/storage/SteamLibrary')): raise ValueError('will not write into a game folder')
    for f, t in SAME.items(): (out / f).parent.mkdir(parents=True, exist_ok=True); dress(originals / f, out / f, t)
    (out / RULES).parent.mkdir(parents=True, exist_ok=True); rule(originals / RULES, out / RULES); arm(profiles, out / PROFILES, True); return [*SAME, RULES, PROFILES]
def running(): return [p for p in subprocess.run(['pgrep', '-i', '^mafia3defin'], capture_output=True, text=True).stdout.split() if str(GAME) in os.readlink('/proc/%s/cwd' % p)]
def armed(): return vito_block(next(d for t, fh, a, d in items(B / PROFILES) if len(d) > 1000000))[0]
def main(c):
    if c == 'package' and len(sys.argv) == 5: return print('\n'.join(package(*sys.argv[2:])))
    if c not in ('on', 'off', 'status', 'check'): sys.exit(__doc__)
    if c in ('on', 'off') and running(): sys.exit('Close the game first.')
    own = [*SAME, RULES]
    for f in own:
        if not (KEEP / f).exists(): (KEEP / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(B / f, KEEP / f)
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t); make(t); same = lambda a, b: a.read_bytes() == b.read_bytes(); st = {f: 'on' if same(B / f, t / f) else 'off' if same(B / f, KEEP / f) else 'UNKNOWN FILE' for f in own}; st[PROFILES] = 'on' if armed() else 'off'
        if c == 'check':
            arm(B / PROFILES, t / 'p1', not armed()); arm(t / 'p1', t / 'p2', armed()); a, b = ([x[3] for x in items(p)] for p in (B / PROFILES, t / 'p2')); print('there and back gives the same data:', a == b)
        if c in ('on', 'off'):
            if 'UNKNOWN FILE' in st.values(): sys.exit('left alone: ' + str(st))
            for f in own: shutil.copyfile(t / f if c == 'on' else KEEP / f, B / f)
            if st[PROFILES] != c: arm(B / PROFILES, t / 'p', c == 'on'); shutil.copyfile(t / 'p', B / PROFILES)
            st = {f: 'on' if same(B / f, t / f) else 'off' if same(B / f, KEEP / f) else 'UNKNOWN FILE' for f in own}; st[PROFILES] = 'on' if armed() else 'off'
    for f, s in st.items(): print('%-12s %s' % (s, f))
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'status')

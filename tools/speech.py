#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Spoken lines of Mafia III (GOG): situation -> voice -> recordings with English text.
usage: speech.py voices                 every voice: number of situations and lines, police or not
       speech.py police [out.md]        all situations of the police voices, with texts
       speech.py find <regex>           lines whose text matches: voice, situation
       speech.py situation <name>...    who has recordings for a situation
Tables (tables/ingame.sds): situations 15113884795757777503, recordings 17638271100578413932; subtitles/subtitles_en.sds; string_tables/stringtable_en.sds. Layout from the XSD files of May 2020."""
import os, sys, struct, re, collections, pickle, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import sds20
W = pathlib.Path(__file__).parents[1]; GAME = os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III'); G = GAME + '/sds_retail/'; CACHE = W / 'index/speech.pickle'; u = struct.unpack_from; M = (1 << 64) - 1
def f64(s, h=0xcbf29ce484222325):
    for c in s.encode(): h = ((h * 0x100000001b3) & M) ^ c
    return h
def names():
    """words that may be names of situations: from the exe, the scripts, all tables, Mafia II and the remake"""
    N = {}
    def take(b):
        for w in re.findall(rb'[A-Za-z_][A-Za-z0-9_]{3,70}', b): N.setdefault(f64(w.decode()), w.decode())
    take(open(GAME + '/Mafia3DefinitiveEdition.exe', 'rb').read()[0x4800000:])
    for p in [W / 'clean/ingame.sds', W / 'clean/temp_tables.sds', W / 'clean/tables.sds', W / 'm1de-tables/ingame.sds', W / 'm1de-tables/temp_tables.sds']:
        if p.exists():
            for t, v, fh, size, rd in sds20.Archive(p).resources():
                if t in ('Generic', 'XML', 'Script', 'SystemObjectDatabase') and size < 9000000: take(rd(size))
    for p in list((W / 'scripts-steam').rglob('*.lua')) + list(pathlib.Path(os.environ.get('M2_SCRIPTS', W.parent / 'mafia2-modding/scripts-readable')).rglob('*.lua')): take(p.read_bytes())
    return N
def load():
    if CACHE.exists(): return pickle.load(open(CACHE, 'rb'))
    for t, v, fh, size, rd in sds20.Archive(G + 'string_tables/stringtable_en.sds').resources():
        if size > 1000000: d = rd(size)
    S = {}
    for k in range(u('<I', d, 40)[0]): o = 48 + 16 * k; h, r = u('<QI', d, o); p = o + 8 + r; S[h] = d[p:d.index(b'\0', p)].decode('utf8', 'replace')
    for t, v, fh, size, rd in sds20.Archive(G + 'subtitles/subtitles_en.sds').resources():
        if size > 1000000: b = rd(size)
    sub = {}
    for k in range(u('<I', b, 40)[0]): o = 48 + 56 * k; sub[u('<I', b, o)[0]] = (u('<I', b, o + 4)[0], S.get(u('<Q', b, o + 16)[0], ''))
    for t, v, fh, size, rd in sds20.Archive(W / 'clean/ingame.sds').resources():
        if fh == 17638271100578413932: d = rd(size)
        if fh == 15113884795757777503: s = rd(size)
    arr = lambda o: (o + u('<I', d, o)[0], u('<I', d, o + 4)[0]); V = {}
    for k in range(u('<I', d, 40)[0]):
        o = 48 + 32 * k; a, c = arr(o); cid = u('<Q', d, o + 16)[0]; Q = {}
        for i in range(c):
            p, n = arr(a + 24 * i); Q[u('<Q', d, a + 24 * i + 16)[0]] = [(u('<I', d, p + 56 * j + 48)[0], *sub.get(u('<I', d, p + 56 * j + 24)[0], (0, '(no subtitle)'))) for j in range(n)]       # (variant number for DoTalkAIVariation, sound, text)
        V[cid] = Q
    sit = [u('<Q', s, 48 + 40 * k)[0] for k in range(u('<I', s, 40)[0])]; N = names(); known = {h: N[h] for h in set(sit) | set(V) | {x for q in V.values() for x in q} if h in N}
    r = dict(voices=V, situations=sit, names=known); pickle.dump(r, open(CACHE, 'wb')); return r
if __name__ == '__main__':
    R = load(); V, N = R['voices'], R['names']; nm = lambda h: N.get(h, '%016x' % h); COP = f64('PlayerStealsSquadCar'); cops = [c for c in V if COP in V[c]]
    a = sys.argv[1]
    if a == 'voices':
        used = {x for q in V.values() for x in q}; print(len(V), 'voices,', len(R['situations']), 'situations,', len(used), 'with recordings,', sum(h in N for h in used), 'of them with a known name;', len(cops), 'police voices')
        for c in sorted(V, key=lambda c: -sum(map(len, V[c].values())))[:int(sys.argv[2]) if len(sys.argv) > 2 else 12] + ['-'] + cops:
            print(c if c == '-' else '%-40s %5d situations %5d lines %s' % (nm(c), len(V[c]), sum(map(len, V[c].values())), 'POLICE' if c in cops else ''))
    elif a == 'find':
        r = re.compile(sys.argv[2], re.I); seen = collections.defaultdict(set)
        for c in V:
            for q, L in V[c].items():
                for _, _, t in L:
                    if r.search(t): seen[(t, nm(q))].add(nm(c))
        for (t, q), c in sorted(seen.items(), key=lambda x: x[0][1]): print('%-44s %3d voices  %s' % (q, len(c), t))
    elif a == 'situation':
        for s in sys.argv[2:]: h = f64(s); print(s, 'exists' if h in set(R['situations']) else 'NOT a situation', '|', sum(h in q for q in V.values()), 'voices', sorted({t for q in V.values() for _, _, t in q.get(h, [])})[:12])
    elif a == 'police':
        A = collections.defaultdict(lambda: collections.defaultdict(set))
        for c in cops:
            for q, L in V[c].items():
                for _, _, t in L: A[q][t].add(c)
        out = ['# What the police of New Bordeaux can say', '', '%d police voices, %d situations, %d different lines. Made by tools/speech.py police.' % (len(cops), len(A), len({t for q in A.values() for t in q})), '']
        for q in sorted(A, key=lambda q: (q not in N, nm(q))):
            n = {c for t in A[q].values() for c in t}; out += ['## %s (%d voices)' % (nm(q), len(n))] + ['- ' + t for t in sorted(A[q])] + ['']
        x = '\n'.join(out); open(sys.argv[2], 'w').write(x) if len(sys.argv) > 2 else print(x)
        print(out[2])

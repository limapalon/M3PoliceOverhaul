#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Learn from an animation index which number each event has (code -> number), entry by entry. usage: event_numbers.py -> index/anim-events.json {m3: {code: number}, de: {...}}"""
import sys, re, json, struct, collections, pathlib, time; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import anim_index as A, genr_tree as G, index_swap as S
def learn(d, codes=None, seconds=25):
    M = collections.defaultdict(collections.Counter); t = time.time(); marks = [m.start() for m in re.finditer(rb'\.hkx\0', d)]; order = marks[::9] + marks[4::9] + marks[2::9]
    if codes:                                    # first the entries that really contain what is wanted
        near = []
        for h in codes:
            i = d.find(G.T['hash'] + struct.pack('<I', 8) + h); c = 0
            while i >= 0 and c < 40:
                j = d.rfind(b'.hkx\0', max(0, i - 200000), i); near += [j] if j > 0 else []; c += 1; i = d.find(G.T['hash'] + struct.pack('<I', 8) + h, i + 3000)
        order = near + order
    for j in order:
        if time.time() - t > seconds or (codes and all(h in M for h in codes) and time.time() - t > 4): break
        q = d.rfind(bytes.fromhex('e79de7f2'), max(0, j - 500), j)
        while q > 0:
            try: o, e = G.tree(d, q - 12)
            except Exception: e = 0
            if e > j: break
            q = d.rfind(bytes.fromhex('e79de7f2'), max(0, j - 500), q)
        if q <= 0: continue
        try: a, b, c = S.lists(o)
        except StopIteration: continue
        x, y = S.sub(a), S.sub(b)
        if len(y) == len(x) + 2 == len(S.sub(c)) + 2:
            for p, r in zip(x, y): M[S.code(r)][G.val(p[2][0])] += 1
    return M
if __name__ == '__main__':
    R = {}
    for g in ('m3', 'de'):
        M = learn(A.data(g)); two = {k.hex(): dict(v) for k, v in M.items() if len(v) > 1}; print(g, len(M), 'events learned, from', sum(sum(v.values()) for v in M.values()), 'places; with more than one number:', two); R[g] = {k.hex(): v.most_common(1)[0][0] for k, v in M.items()}
    both = [(R['de'][k], R['m3'][k]) for k in R['de'] if k in R['m3']]; both.sort(); print('remake number -> Mafia III number, where they differ:', [x for x in both if x[0] != x[1]][:60]); print('same up to', max([a for a, b in both if a == b and all(p == q for p, q in both if p <= a)] or [0]))
    json.dump(R, open(pathlib.Path(__file__).parents[1] / 'index/anim-events.json', 'w'), indent=0)

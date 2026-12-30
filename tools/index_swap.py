#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Give entries of Mafia III's animation index (anim_project.sds) the events of a scene from Mafia: Definitive Edition.
swap(data of m3, data of de, [(m3 clip, de clip)], skip=event numbers) -> new data, report. Name and identity of the Mafia III entry stay; length, the three event lists and the starting frame are replaced.
Event NUMBERS differ between the games (same up to 110, then shifted by 3, 7, 12): they are translated by the event's code with index/anim-events.json (tools/event_numbers.py). What has no number in Mafia III is left out: a wrong number crashes the game at start (exe+90762e). Inside the block there are no lengths; only the section size in front grows."""
import re, struct, sys, json, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import genr_tree as G
def walk(o):
    yield o
    for x in o[2]:
        if isinstance(x, list): yield from walk(x)
sub = lambda q: [x for x in q[2] if isinstance(x, list)]
def first(o, t): return next(q for q in walk(o) if q[1].hex() == t)
def nodes(d, n):
    for m in re.finditer(rb'(?<![\w])' + n.encode() + rb'\.hkx', d):
        B = [x for x in G.begins(d, m.start(), m.start() - 600) if d[x[0]+12:x[0]+16].hex() == 'e79de7f2' and x[1] - x[0] < 400000]; a, e = B[-1]; o, _ = G.tree(d, a); assert G.write(o) == d[a:e]; yield a, e, o
def code(x): return next(next(y[2] for y in q[2] if isinstance(y, tuple) and G.NAME.get(y[1]) == 'hash') for q in walk(x) if q[1].hex() == '303ee902')
def lists(o): return first(o, '51fe5096'), first(o, 'cd80e9ab'), first(o, '768760b9')
def put(q, items):
    """list object: count first, then the items"""
    head = [x for x in q[2] if isinstance(x, tuple)]; assert G.NAME.get(head[0][1]) == 'u32' and len(head) == 1 and G.val(head[0]) == len(sub(q)), 'list not as expected'
    q[2] = [('v', head[0][1], struct.pack('<I', len(items)))] + items
# Names inside the events that Mafia III does not have. Events 33 and 35 name a group of buttons (input_alias_group in config/game/melee/melee_input): melee_reset exists only in the remake, and an unknown one crashes the game (exe+35580e1).
RENAME = {'melee_reset': 'melee_all'}
def rename(o):
    n = 0
    for q in walk(o):
        for i, y in enumerate(q[2]):
            if isinstance(y, tuple) and G.NAME.get(y[1]) == 'text' and G.val(y) in RENAME: q[2][i] = ('v', y[1], RENAME[G.val(y)].encode() + b'\0'); n += 1
    return n
def words(o): return {G.val(y) for q in walk(o) for y in q[2] if isinstance(y, tuple) and G.NAME.get(y[1]) == 'text'}
def again(o, n):
    """the object around the parameter list repeats its length in one byte behind it (true for 14,345 of 14,345 lists looked at); a wrong byte crashes the game at start (exe+84c331)"""
    q = first(o, '6b78b629'); i = next(i for i, y in enumerate(q[2]) if isinstance(y, tuple) and y[1].hex() == 'b10f5b1f'); assert len(q[2][i][2]) == 1 and n < 256; q[2][i] = ('v', q[2][i][1], bytes([n]))
def sound(o):
    for x in walk(o):
        by = [y[2][0] for y in x[2] if isinstance(y, tuple) and y[1].hex() == 'b10f5b1f']
        if by: assert by[0] in [len(sub(z)) & 255 for z in sub(x)], 'second length wrong in ' + x[1].hex()
    a, b, c = (sub(q) for q in lists(o)); assert len(a) == len(c) == len(b) - 2
NUM = json.load(open(pathlib.Path(__file__).parents[1] / 'index/anim-events.json'))['m3']
def swap(m3, de, pairs, skip=(), at={}, start=0, without=(), move={}, more={}):      # move: {(remake clip, number, name): new frame}; more: {remake clip: [(other remake clip, number, name, frame)]} = events borrowed from the other half of a scene; without: events that name one of these things are left out; at: event number -> new frame (3 = the scene is over: in scenes that a car goes on with it comes early)
    tag = b'\x5f\x4e\xdc\x4d\x08\0\0\0'; top = 0; i = m3.find(tag)         # the highest number in use, among references and objects; new ones follow on directly
    while i >= 0:
        r = struct.unpack_from('<Q', m3, i + 8)[0]; top = r if r >> 63 and r < 1 << 63 | 1 << 32 and r > top else top; i = m3.find(tag, i + 16)
    for m in re.finditer(rb'(?s)\x02\0\0\0(.{4}\0\0\0\x80)', m3): top = max(top, struct.unpack('<Q', m[1])[0])
    ids = top; edits = []; rep = ['new numbers from %x' % (top + 1)]
    for a, b in pairs:
        src = next(nodes(de, b))[2]; L = lists(src); when, what, tail = (sub(q) for q in L); k = len(when); assert len(tail) == k and len(what) == k + 2, 'lists do not match'
        import copy as _c
        for clip, n, w, f in more.get(b, ()):
            X = [sub(q) for q in lists(next(nodes(de, clip))[2])]; j = next(j for j in range(len(X[0])) if G.val(X[0][j][2][0]) == n and w in words(X[1][j])); e = _c.deepcopy(X[0][j]); e[2][1] = ('v', G.T['f32'], struct.pack('<f', f)); when.insert(k, e); what.insert(k, _c.deepcopy(X[1][j])); tail.insert(k, _c.deepcopy(X[2][j])); k += 1
        for i in range(k):
            for w in words(what[i]):
                f = move.get((b, G.val(when[i][2][0]), w))
                if f is not None: when[i] = _c.deepcopy(when[i]); when[i][2][1] = ('v', G.T['f32'], struct.pack('<f', f))
        num = {i: NUM[code(what[i]).hex()] for i in range(k) if code(what[i]).hex() in NUM}
        keep = [i for i in range(k) if i in num and G.val(when[i][2][0]) not in skip and not words(what[i]) & set(without)]; moved = sorted({(G.val(when[i][2][0]), num[i]) for i in keep if num[i] != G.val(when[i][2][0])}); lost = sorted({G.val(when[i][2][0]) for i in range(k)} - {G.val(when[i][2][0]) for i in keep})
        frames = G.val(next(x for q in walk(src) if q[1].hex() == '40406f50' for x in q[2] if G.NAME.get(x[1]) == 'i32')); found = 0
        for p, e, o in nodes(m3, a):
            q1, q2, q3 = lists(o); assert [code(x) for x in sub(q2)[-2:]] == [code(x) for x in what[-2:]], 'closing events differ'
            import copy; new = [copy.deepcopy(x) for x in [what[i] for i in keep] + what[-2:]]
            for x in new:                                    # own identity numbers for everything that is brought in
                old = {}
                for q in walk(x):
                    if q[0]: old.setdefault(q[0], None)
                    for y in q[2]:
                        if isinstance(y, tuple) and G.NAME.get(y[1]) == 'ref' and any(y[2]): old.setdefault(struct.unpack('<Q', y[2])[0], None)
                for i in old: ids += 1; old[i] = ids
                for q in walk(x):
                    if q[0]: q[0] = old[q[0]]
                    q[2] = [('v', y[1], struct.pack('<Q', old[struct.unpack('<Q', y[2])[0]])) if isinstance(y, tuple) and G.NAME.get(y[1]) == 'ref' and any(y[2]) else y for y in q[2]]
            new_when, new_tail = ([copy.deepcopy(x[i]) for i in keep] for x in (when, tail))
            for x in (new_when, new_tail):
                for i, y in zip(keep, x): assert G.val(y[2][0]) == G.val(when[i][2][0]); y[2][0] = ('v', G.T['i32'], struct.pack('<i', num[i]))
            for i, x in zip(keep, new_when):
                if G.val(when[i][2][0]) in at: assert G.NAME.get(x[2][1][1]) == 'f32'; x[2][1] = ('v', G.T['f32'], struct.pack('<f', at[G.val(when[i][2][0])]))
            changed = sum(rename(x) for x in new); unknown = {w for i, x in zip(keep, new) if num[i] != 91 for w in words(x)} - {''};      # 91 = BarkAudio: the name of a speech situation (InProgress, Complete, Resist); one Mafia III does not know has done no harm so far
            unknown = {w for w in unknown if G.T['text'] + struct.pack('<I', len(w) + 1) + w.encode() + b'\0' not in m3}; assert not unknown, 'names Mafia III never uses in its index: %s' % unknown
            put(q1, new_when); put(q2, new); put(q3, new_tail)
            again(o, len(new))
            c = [q for q in walk(o) if q[1].hex() == '40406f50']; assert len(c) == 5
            set_ = lambda q, t, v: q[2].__setitem__(next(i for i, y in enumerate(q[2]) if G.NAME.get(y[1]) == t), ('v', G.T[t], v))
            set_(c[0], 'i32', struct.pack('<i', frames)); set_(c[4], 'f32', struct.pack('<f', start)); sound(o); edits.append((p, e, G.write(o))); found += 1
        assert found, a; rep.append('%s <- %s: %d entries, %d frames, %d of %d events%s' % (a, b, found, frames, len(keep), k, (', left out: %s' % lost if lost else '') + (', renumbered: %s' % ' '.join('%d->%d' % x for x in moved) if moved else '') + (', %d names translated' % changed if changed else '')))
    out = bytearray(); at = 0
    for p, e, n in sorted(edits): assert p >= at; out += m3[at:p] + n; at = e
    out += m3[at:]; grow = len(out) - len(m3); g = m3.index(b'GENR'); n = struct.unpack_from('<I', m3, g + 29)[0]; t = g + 33; body = t + 12 * n
    for i in range(n):                                       # the section that holds the entries
        size = struct.unpack_from('<I', m3, t + 12 * i + 8)[0]
        if body <= edits[0][0] < body + size: assert all(body <= p < body + size for p, _, _ in edits); struct.pack_into('<I', out, t + 12 * i + 8, size + grow); break
        body += size
    else: raise ValueError('section not found')
    return bytes(out), rep

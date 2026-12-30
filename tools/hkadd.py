#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Copy named animations from one Havok pack into another (same version). usage: hkadd.py <source.sds> <target pack as file or .sds> <out file> <name>[=new name]..."""
import sys, struct, bisect, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import hkpack
u = struct.unpack_from; al = lambda x, k=16: (x + k - 1) // k * k
def cut(S, name, strict=True):
    """one variant's objects: bytes, fixups relative to the block, class per object, offset of the container"""
    o = next(o for n, c, o in S.variants() if n == name and c == 'hkaAnimationContainer'); V = sorted(S.virt); i = V.index(o); j = i + 1
    while j < len(V) and S.virt[V[j]] != 'hkaAnimationContainer': j += 1
    end = V[j] if j < len(V) else S.sec[2][2] - S.D; inside = lambda x: o <= x < end
    loc = {a - o: b - o for a, b in S.local.items() if inside(a)}; glo = {a - o: b - o for a, b in S.glob.items() if inside(a)}
    assert not strict or all(0 <= b < end - o for b in [*loc.values(), *glo.values()]), 'the block points outside itself'
    return S.d[S.D + o:S.D + end], loc, glo, {a - o: S.virt[a] for a in V[i:j]}
def add(T, blocks):
    """T: target Pack; blocks: [(name, cut())]. Returns the whole resource."""
    D = bytearray(T.d[T.D:T.sec[2][2]]); D += bytes(al(len(D)) - len(D)); loc, glo, vir = dict(T.local), dict(T.glob), dict(T.virt); names = {}
    for k in (0, 1):                                      # class name -> offset in the target's own class name section
        for o, c in T.virt.items(): names[c] = None
    cs = T.d[T.sec[0][1]:T.sec[0][2]]
    for c in {c for _, b in blocks for c in b[3].values()}: i = cs.find(c.encode() + b'\0'); assert i > 4 and cs[i-1] == 9, c; names[c] = i
    for c in names: names[c] = cs.find(c.encode() + b'\0')
    n = u('<i', D, 8)[0]; old = loc[0]; new = len(D); D += D[old:old + 24 * n] + bytes(24 * len(blocks)); D += bytes(al(len(D)) - len(D))
    for i in range(n):
        for k in (0, 8): loc[new + 24 * i + k] = loc.pop(old + 24 * i + k)
        glo[new + 24 * i + 16] = glo.pop(old + 24 * i + 16)
    cname = loc[new + 8]                                   # "hkaAnimationContainer" of the first entry; checked below
    assert T.z(T.D + cname) == 'hkaAnimationContainer'
    loc[0] = new; struct.pack_into('<iI', D, 8, n + len(blocks), (n + len(blocks)) | 0x80000000)
    for i, (name, (b, l, g, v)) in enumerate(blocks):
        s = len(D); D += name.encode() + b'\0'; D += bytes(al(len(D)) - len(D)); c = len(D); D += b; D += bytes(al(len(D)) - len(D)); e = new + 24 * (n + i)
        loc[e] = s; loc[e + 8] = cname; glo[e + 16] = c
        loc.update({c + a: c + x for a, x in l.items()}); glo.update({c + a: c + x for a, x in g.items()}); vir.update({c + a: x for a, x in v.items()})
    pad = lambda x: x + b'\xff' * (al(len(x)) - len(x))
    F = [pad(b''.join(struct.pack('<ii', a, loc[a]) for a in sorted(loc))), pad(b''.join(struct.pack('<iii', a, 2, glo[a]) for a in sorted(glo))), pad(b''.join(struct.pack('<iii', a, 0, names[vir[a]]) for a in sorted(vir)))]
    head = bytearray(T.d[:T.D]); base = T.p + 64 + max(u('<h', head, T.p + 62)[0], 0) + 128; o = [len(D)]
    for f in F: o.append(o[-1] + len(f))
    struct.pack_into('<6I', head, base + 24, o[0], o[1], o[2], o[3], o[3], o[3]); out = head + D + b''.join(F)
    struct.pack_into('<I', out, T.p - 4, len(out) - T.p); return bytes(out)
def same(A, a, B, b):
    x, y = cut(A, a), cut(B, b, False); return y[0].startswith(x[0]) and x[1:] == y[1:]     # bytes, references and classes of the source block
if __name__ == '__main__':
    src, dst, out = sys.argv[1:4]; load = lambda p: hkpack.Pack(max((d for _, d in hkpack.packs(p)), key=len) if p.endswith('.sds') else open(p, 'rb').read()); S, T = load(src), load(dst)
    want = [w.partition('=')[::2] for w in sys.argv[4:]]; want = [(a, b or a) for a, b in want]
    d = add(T, [(b, cut(S, a)) for a, b in want]); open(out, 'wb').write(d); N = hkpack.Pack(d)
    A, B = list(T.variants()), list(N.variants()); assert [x[:2] for x in A] == [x[:2] for x in B[:len(A)]] and [x[0] for x in B[len(A):]] == [b for _, b in want]
    k = T.sec[2][2] - T.D; x, y = T.d[T.D:T.D + k], d[N.D:N.D + k]; assert x[:8] == y[:8] and x[16:] == y[16:], 'old data changed'
    arr = range(T.local[0], T.local[0] + 24 * len(A)); keep = lambda f: {a: b for a, b in f.items() if a and a not in arr}
    assert all(keep(f).items() <= g.items() for f, g in ((T.local, N.local), (T.glob, N.glob), (T.virt, N.virt))) and [x[2] for x in A] == [x[2] for x in B[:len(A)]], 'old references changed'
    assert len(N.virt) == len(T.virt) + sum(len(cut(S, a)[3]) for a, _ in want) and all(same(S, a, N, b) for a, b in want), 'new part differs from its source'; print('%d -> %d parts, %d -> %d bytes, old and new parts identical to their sources' % (len(A), len(B), len(T.d), len(d)))

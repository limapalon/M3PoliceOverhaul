#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Read the Havok animation packs (hk_2014.2.0-r1 packfile, 64-bit) of Mafia III and Mafia: DE.
usage: hkpack.py list <archive.sds> [regex]     name, length in seconds, frames, tracks, bytes of the spline data"""
import sys, re, struct, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import sds20
u = struct.unpack_from
class Pack:
    def __init__(s, d):
        s.d = d; s.p = p = d.index(bytes.fromhex('57e0e05710c0c010')); assert u('<i', d, p + 12)[0] == 11, 'packfile version'
        n = u('<i', d, p + 20)[0]; base = p + 64 + max(u('<h', d, p + 62)[0], 0); s.sec = []
        for i in range(n):
            o = base + 64 * i; name = d[o:o+19].split(b'\0')[0].decode(); a = u('<7I', d, o + 20); s.sec.append((name, p + a[0], *(p + a[0] + x for x in a[1:])))
        c, _, t = (next(x for x in s.sec if x[0] == k) for k in ('__classnames__', '__types__', '__data__')); s.D = t[1]; s.cls0 = c[1]
        s.local = dict(struct.iter_unpack('<ii', s._even(t[2], t[3], 8))); s.glob = {a: b for a, sec, b in struct.iter_unpack('<iii', s._even(t[3], t[4], 12)) if a >= 0}
        s.virt = {a: s.z(s.cls0 + b) for a, sec, b in struct.iter_unpack('<iii', s._even(t[4], t[5], 12)) if a >= 0}
    def _even(s, a, b, k): return s.d[a:a + (b - a) // k * k]
    def z(s, o): return s.d[o:s.d.index(b'\0', o)].decode('latin1')
    def ptr(s, o): return s.glob.get(o, s.local.get(o))
    def variants(s):
        a = s.local[0]; n = u('<i', s.d, s.D + 8)[0]
        for i in range(n):
            o = a + 24 * i; yield s.z(s.D + s.local[o]), s.z(s.D + s.local[o + 8]), s.glob.get(o + 16)
    def anims(s):
        """container: refcounted object (16), skeletons, animations, bindings (arrays of pointers)"""
        for name, c, o in s.variants():
            if c != 'hkaAnimationContainer' or o is None: continue
            arr = o + 32; n = u('<i', s.d, s.D + arr + 8)[0]
            for k in range(n):
                a = s.ptr(s.local[arr] + 8 * k); yield name, o, a, s.virt.get(a), *u('<ifii', s.d, s.D + a + 16)
def packs(path):
    for t, v, fh, size, rd in sds20.Archive(path).resources():
        if t == 'hkAnimation': yield fh, rd(size)
if __name__ == '__main__':
    r = re.compile(sys.argv[3] if len(sys.argv) > 3 else '.')
    for fh, d in packs(sys.argv[2]):
        P = Pack(d); V = list(P.variants()); print('pack %d, %d bytes, %d named parts' % (fh, len(d), len(V)))
        for name, o, a, cls, typ, dur, tr, fl in P.anims():
            if r.search(name): print('%-56s %6.2f s  %3d tracks %2d floats  %s' % (name, dur, tr, fl, cls))

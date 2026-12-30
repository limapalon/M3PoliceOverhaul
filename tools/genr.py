#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Reader/writer for Mafia III "Generic" resources (GENR reflected objects).
usage: genr.py dump <file>            print a resource as a readable tree
       genr.py check <game> [n] [seed] parse + rewrite n random archives' Generic resources and compare bytes
Layout: resource header (extension hash, ..., section type table), 'GENR', then sections made of tags:
0 typedef, 1 end of members, 2 object begin (id u64, type), 3 object end, 4 value (type, size, data), 5 member (name)."""
import sys, struct, pathlib, random, collections, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import sds20
from concurrent.futures import ProcessPoolExecutor
u32 = lambda d, p: struct.unpack_from('<I', d, p)[0]
P = struct.pack
U32T, F32T = 0x0d125062, 0x36e4794b

def tokens(d, p, end):
    out = []
    while p < end:
        t = u32(d, p); q = p; p += 4
        if t == 0: out.append((0, *struct.unpack_from('<IBII', d, p))); p += 13
        elif t in (1, 3): out.append((t,))
        elif t == 2: out.append((2, *struct.unpack_from('<QI', d, p))); p += 12
        elif t == 4:
            ty, n = struct.unpack_from('<II', d, p); p += 8
            if p + n > end: raise ValueError('value overruns section at %#x' % q)
            out.append((4, ty, d[p:p+n])); p += n
        elif t == 5: n = d[p]; out.append((5, d[p+1:p+1+n])); p += 1 + n
        else: raise ValueError('unknown tag %#x at %#x' % (t, q))
    if p != end: raise ValueError('section ends at %#x, expected %#x' % (p, end))
    return out

def untokens(ts):
    o = bytearray()
    for t in ts:
        o += P('<I', t[0])
        if t[0] == 0: o += P('<IBII', *t[1:])
        elif t[0] == 2: o += P('<QI', *t[1:])
        elif t[0] == 4: o += P('<II', t[1], len(t[2])) + t[2]
        elif t[0] == 5: o += P('<B', len(t[1])) + t[1]
    return bytes(o)

class Genr:
    def __init__(s, d):
        g = d.find(b'GENR')
        if g < 0: raise ValueError('no GENR block')
        s.head = d[:g]; s.genr = d[g:g+29]; p = g + 29   # GENR,ver,ver,0,root type,0,6,4,1(u8)
        if s.genr[20:] != P('<IIB', 6, 4, 1): raise ValueError('GENR header ' + s.genr.hex())
        n = u32(d, p); p += 4; s.sections = []; recs = []
        for _ in range(n): recs.append(struct.unpack_from('<QI', d, p)); p += 12
        for h, size in recs: s.sections.append((h, tokens(d, p, p + size))); p += size
        s.tail = d[p:]
    def build(s):
        b = [(h, untokens(t)) for h, t in s.sections]
        return s.head + s.genr + P('<I', len(b)) + b''.join(P('<QI', h, len(x)) for h, x in b) + b''.join(x for _, x in b) + s.tail

def show(ty, v):
    n = len(v)
    if ty == F32T: return '%g' % struct.unpack('<f', v)
    if n > 4 and v[-1:] == b'\0' and all(31 < c < 127 for c in v[:-1]): return repr(v[:-1].decode())
    if n > 3 and all(31 < c < 127 for c in v): return repr(v.decode())
    if n in (1, 2, 4): return str(int.from_bytes(v, 'little'))
    if n == 8: return '%016x' % int.from_bytes(v, 'little')
    return v[:40].hex() + ('... (%d bytes)' % n if n > 40 else '')

def dump(g, w=print):
    types = {}
    for h, ts in g.sections:
        w('section %016x' % h); i, stack = 0, []
        while i < len(ts):
            t = ts[i]; i += 1
            if t[0] == 0:
                m = []
                while ts[i][0] != 1:
                    if ts[i][0] == 5: m.append((ts[i][1].decode('latin1'), u32(ts[i+1][2], 0))); i += 2
                    else: raise ValueError('odd typedef')
                i += 1; types[t[1]] = m; continue
            def name():
                if not stack: return ''
                m, k = stack[-1]; stack[-1][1] += 1; return (m[k][0] + ' = ') if k < len(m) else '[%d] ' % (k - len(m))
            if t[0] == 2:
                nm = name(); w('  ' * (len(stack) + 1) + nm + '<%08x>' % t[2] + (' #%016x' % t[1] if t[1] else '')); stack.append([types.get(t[2], []), 0])
            elif t[0] == 3: stack.pop()
            elif t[0] == 4: w('  ' * (len(stack) + 1) + name() + show(t[1], t[2]))

def job(a):
    r = collections.Counter(); bad = []; t0 = time.time()
    try:
        for ty, ver, fh, size, rd in sds20.Archive(a).resources():
            if ty != 'Generic' or size > 4 << 20 or time.time() - t0 > 6: r['skipped'] += ty == 'Generic'; continue
            d = rd(size); k = d[:4].hex()
            try:
                g = Genr(d); r[(k, 'ok' if g.build() == d else 'DIFF')] += 1; r['tail'] += bool(g.tail)
            except Exception as e: r[(k, 'FAIL')] += 1; bad.append((a.split('/')[-1], fh, '%s: %s' % (type(e).__name__, e)))
    except Exception as e: bad.append((a, repr(e)))
    return r, bad

if __name__ == '__main__':
    if sys.argv[1] == 'dump': dump(Genr(open(sys.argv[2], 'rb').read()))
    else:
        fs = sorted(map(str, pathlib.Path(sys.argv[2]).rglob('*.sds'))); random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 1); fs = random.sample(fs, int(sys.argv[3]) if len(sys.argv) > 3 else 150)
        tot = collections.Counter(); bad = []
        with ProcessPoolExecutor(12) as ex:
            for r, b in ex.map(job, fs): tot.update(r); bad += b
        for k, v in sorted(tot.items(), key=str): print(k, v)
        print('problems', len(bad)); [print(' ', *b) for b in bad[:12]]

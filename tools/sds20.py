#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Read-only reader for SDS version 20 (Mafia III, Mafia: Definitive Edition).
usage: sds20.py index <game folder> <out.tsv>      list every resource of every archive
       sds20.py scripts <game folder> <out folder> extract Script resources
As a library: Archive(path).resources() -> (type name, version, hash, size, read(n))"""
import sys, struct, zlib, pathlib, collections, re
from concurrent.futures import ProcessPoolExecutor

class Oodle(Exception): pass

class Archive:
    def __init__(s, path):
        s.f = open(path, 'rb'); h = s.f.read(72)
        if h[:4] != b'SDS\0' or struct.unpack_from('<I', h, 4)[0] != 20: raise ValueError('not SDS v20')
        tt, bt, s.xml = struct.unpack_from('<III', h, 16); s.count = struct.unpack_from('<I', h, 64)[0]
        s.f.seek(tt); s.types = {}
        for _ in range(struct.unpack('<I', s.f.read(4))[0]):
            i, l = struct.unpack('<II', s.f.read(8)); s.types[i] = s.f.read(l).decode('latin1'); s.f.read(4)
        s.f.seek(bt); magic, s.align, flag = struct.unpack('<IIB', s.f.read(9))
        if magic != 0x6C7A4555: raise ValueError('block magic %08x' % magic)
        s.blocks = []; v = 0
        while True:
            r = s.f.read(5)
            if len(r) < 5: raise ValueError('truncated block list')
            size, comp = struct.unpack('<IB', r)
            if not size: break
            o = s.f.tell()
            if comp:
                us, hs = struct.unpack('<II', s.f.read(8)); s.blocks.append((v, us, o + hs, size - hs, True)); v += us
            else: s.blocks.append((v, size, o, size, False)); v += size
            s.f.seek(o + size)
        s.size, s.pos, s.n, s.cur, s.buf = v, 0, 0, -1, b''
    def read(s, n):
        out = []
        if s.n >= len(s.blocks) or s.pos < s.blocks[s.n][0]: s.n = 0          # going back: search again from the start
        while n > 0:
            while s.n < len(s.blocks) and s.pos >= s.blocks[s.n][0] + s.blocks[s.n][1]: s.n += 1
            if s.n >= len(s.blocks): raise EOFError
            v, us, o, cs, comp = s.blocks[s.n]
            if s.cur != s.n:
                s.f.seek(o); d = s.f.read(cs)
                if comp:
                    if d[:1] != b'\x78': raise Oodle('block is not zlib: ' + d[:4].hex())
                    d = zlib.decompress(d)
                    if len(d) != us: raise ValueError('block size mismatch')
                s.buf, s.cur = d, s.n
            p = s.buf[s.pos - v:s.pos - v + n]; out.append(p); s.pos += len(p); n -= len(p)
        return b''.join(out)
    def resources(s):
        p = 0
        for i in range(s.count):
            s.pos = p; h = s.read(38); t, size, ver, fh = struct.unpack_from('<IIHQ', h)
            if size < 38: raise ValueError('bad resource size at #%d' % i)
            yield s.types.get(t, '?%d' % t), ver, fh, size - 38, s.read
            p += size
        if p != s.size: raise ValueError('resources end at %d, blocks at %d' % (p, s.size))

def index_one(p):
    rows = []
    try:
        for t, ver, fh, size, rd in Archive(p).resources(): rows.append((t, ver, fh, size, rd(min(size, 24)).hex()))
        return p, rows, None
    except Exception as e: return p, rows, '%s: %s' % (type(e).__name__, e)

def scripts_one(p):
    out = []
    try:
        for t, ver, fh, size, rd in Archive(p).resources():
            if t != 'Script': continue
            d = rd(size); q = 0
            def s16():
                nonlocal q
                l = struct.unpack_from('<H', d, q)[0]; r = d[q+2:q+2+l].decode('cp1250', 'replace'); q += 2 + l; return r
            s16(); n = struct.unpack_from('<I', d, q)[0]; q += 4
            for _ in range(n):
                if ver >= 2: q += 16
                nm = s16(); l = struct.unpack_from('<I', d, q)[0]; q += 4; out.append((nm, d[q:q+l])); q += l
            if q != len(d): return p, out, 'script resource: %d of %d bytes used' % (q, len(d))
        return p, out, None
    except Exception as e: return p, out, '%s: %s' % (type(e).__name__, e)

def main():
    mode, root, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    files = sorted(map(str, root.rglob('*.sds'))); errs = []; tot = collections.Counter(); size = collections.Counter()
    with ProcessPoolExecutor(12) as ex:
        if mode == 'index':
            with open(out, 'w') as w:
                for p, rows, e in ex.map(index_one, files, chunksize=8):
                    if e: errs.append((p, e))
                    for r in rows: tot[r[0]] += 1; size[r[0]] += r[3]; w.write('\t'.join(map(str, (pathlib.Path(p).relative_to(root), *r))) + '\n')
            for t, n in tot.most_common(): print('%8d %9.1f MB  %s' % (n, size[t] / 1e6, t))
        else:
            magic = collections.Counter(); seen = 0; out = out.resolve()
            for p, scr, e in ex.map(scripts_one, files, chunksize=8):
                if e: errs.append((p, e))
                for nm, d in scr:
                    seen += 1; magic[d[:6].hex()] += 1
                    t = (out / pathlib.Path(p).relative_to(root) / pathlib.Path(*[x for x in re.split(r'[\\/:]+', nm) if x not in ('', '.', '..')])).resolve()
                    if not t.is_relative_to(out): errs.append((p, 'unsafe name ' + nm)); continue
                    t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(d)
            print('scripts', seen, magic.most_common(6))
    print('archives', len(files), 'errors', len(errs)); [print(' ', *e) for e in errs[:15]]
if __name__ == '__main__': main()

# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Read and write single objects inside a big GENR block (anim_project.sds) without parsing all of it.
An object is [id, type, items]; items are ('v', type, bytes) or objects. tree(data, offset of the begin mark) -> (object, end offset); write(object) -> bytes."""
import struct
u = struct.unpack_from; T = {n: bytes.fromhex(h) for n, h in dict(i32='92421169', u32='6250120d', f32='4b79e436', text='b2263e15', hash='7f393c0e', ref='5f4edc4d', bool='3618f048').items()}; NAME = {v: k for k, v in T.items()}
def tree(d, p):
    assert u('<I', d, p)[0] == 2, hex(p); root = [u('<Q', d, p + 4)[0], d[p+12:p+16], []]; st = [root]; p += 16
    while st:
        k = u('<I', d, p)[0]
        if k == 4: n = u('<I', d, p + 8)[0]; st[-1][2].append(('v', d[p+4:p+8], d[p+12:p+12+n])); p += 12 + n
        elif k == 2: o = [u('<Q', d, p + 4)[0], d[p+12:p+16], []]; st[-1][2].append(o); st.append(o); p += 16
        elif k == 3: st.pop(); p += 4
        else: raise ValueError('mark %d at %#x' % (k, p))
    return root, p
def write(o):
    b = bytearray(struct.pack('<IQ', 2, o[0]) + o[1])
    for x in o[2]: b += struct.pack('<I', 4) + x[1] + struct.pack('<I', len(x[2])) + x[2] if x[0] == 'v' and isinstance(x, tuple) else write(x)
    return bytes(b + struct.pack('<I', 3))
def val(x):
    t = NAME.get(x[1]); b = x[2]
    return u('<i', b)[0] if t == 'i32' else u('<I', b)[0] if t == 'u32' else u('<f', b)[0] if t == 'f32' else b.split(b'\0')[0].decode('latin1') if t == 'text' else b.hex() if t in ('hash', 'ref') else b.hex()
def show(o, dep=0, out=print, name={}):
    out('  ' * dep + '{ %x %s' % (o[0], o[1].hex()))
    for x in o[2]:
        if isinstance(x, tuple): v = val(x); out('  ' * (dep + 1) + '%s %s' % (NAME.get(x[1], x[1].hex()), name.get(v, v)))
        else: show(x, dep + 1, out, name)
    out('  ' * dep + '}')
def begins(d, p, lo):
    """offsets of all begin marks between lo and p whose object really contains p, innermost first"""
    q = d.rfind(b'\x02\0\0\0', lo, p); r = []
    while q >= 0:
        try: o, e = tree(d, q)
        except Exception: e = 0
        if e > p: r.append((q, e))
        q = d.rfind(b'\x02\0\0\0', lo, q)
    return r

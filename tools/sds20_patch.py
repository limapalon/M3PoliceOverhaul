# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Same-size edits inside an SDS v20 archive. patch(src, dst, edits): edits = [(position in the unpacked data, old bytes, new bytes)]
Only the touched blocks are packed again; everything else is copied unchanged. The result is read back and compared."""
import struct, zlib, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import sds20
def fnv(b, h=0x811c9dc5):
    for c in b: h = ((h * 0x1000193) & 0xffffffff) ^ c
    return h
def patch(src, dst, edits):
    A = sds20.Archive(src); raw = open(src, 'rb').read(); data = bytearray(); A.pos = 0; data += A.read(A.size); want = bytearray(data)
    for p, old, new in edits:
        if len(old) != len(new): raise ValueError('size must stay the same')
        if want[p:p+len(old)] != old: raise ValueError('unexpected bytes at %#x: %s' % (p, bytes(want[p:p+len(old)]).hex()))
        want[p:p+len(new)] = new
    out = bytearray(); at = 0
    for v, us, o, cs, comp in A.blocks:
        if want[v:v+us] == data[v:v+us]: continue
        hs = 32 if comp else 0; start = o - hs - 5; out += raw[at:start]; d = bytes(want[v:v+us])
        if comp:
            z = zlib.compress(d, 9); h = bytearray(raw[o-32:o])
            if struct.unpack_from('<I', h, 4)[0] != 32 or struct.unpack_from('<I', h, 16)[0] != cs: raise ValueError('block header not as expected')
            struct.pack_into('<I', h, 16, len(z)); out += struct.pack('<IB', len(z) + 32, 1) + h + z
        else: out += struct.pack('<IB', us, 0) + d
        at = o + cs
    out += raw[at:]; pathlib.Path(dst).write_bytes(out)
    B = sds20.Archive(dst); B.pos = 0
    if B.read(B.size) != want: raise ValueError('read-back differs')
    n = 0
    for r in B.resources(): n += 1
    p = 0
    for _ in range(n):   # resource header checksums
        h = bytes(want[p:p+38])
        if fnv(h[:34]) != struct.unpack_from('<I', h, 34)[0]: raise ValueError('resource header checksum')
        p += struct.unpack_from('<I', h, 4)[0]
    return n

def replace(src, dst, new, budget=None):
    """new = {position of a resource's data in the unpacked stream: new data of any size}. Rebuilds every block; for resources without memory budgets (XML).
    budget(old budgets, old data, new data) -> new budgets, for the types where the rule is known (hkAnimation: third value = bytes of the pack); SystemObjectDatabase: first value = length field of the data); the archive's sums at 28 and 36 follow."""
    A = sds20.Archive(src); raw = open(src, 'rb').read(); A.pos = 0; data = A.read(A.size); out = bytearray(); p = 0; left = dict(new); grow = [0] * 4
    for _ in range(A.count):
        h = bytearray(data[p:p+38]); size = struct.unpack_from('<I', h, 4)[0]; body = data[p+38:p+size]
        if p + 38 in left:
            b0 = struct.unpack_from('<4I', h, 18); b1 = b0
            if any(b0) and not budget: raise ValueError('resource has memory budgets')
            if any(b0): b1 = budget(b0, body, left[p + 38]); struct.pack_into('<4I', h, 18, *b1); grow = [g + y - x for g, x, y in zip(grow, b0, b1)]
            body = left.pop(p + 38); struct.pack_into('<I', h, 4, len(body) + 38); struct.pack_into('<I', h, 34, fnv(h[:34]))
        out += h + body; p += size
    if left or p != len(data): raise ValueError('position not at a resource')
    bt = struct.unpack_from('<I', raw, 20)[0]; f = bytearray(raw[:bt + 9])
    if any(grow):
        if fnv(raw[16:68]) != struct.unpack_from('<I', raw, 68)[0] or grow[1] or grow[3]: raise ValueError('archive header not as expected')
        [struct.pack_into('<I', f, 28 + 4 * i, struct.unpack_from('<I', f, 28 + 4 * i)[0] + grow[i]) for i in (0, 2)]; struct.pack_into('<I', f, 68, fnv(f[16:68]))
    for i in range(0, len(out), 65536):
        d = bytes(out[i:i+65536]); z = zlib.compress(d, 9); f += struct.pack('<IB', len(z) + 32, 1) + struct.pack('<II', len(d), 32) + bytes.fromhex('0000010001000f08') + struct.pack('<I', len(z)) + bytes(12) + z
    f += bytes(5); last = max(b[2] + b[3] for b in A.blocks) + 5
    if raw[last:]: raise ValueError('data after the blocks')
    pathlib.Path(dst).write_bytes(f); B = sds20.Archive(dst); B.pos = 0
    if B.read(B.size) != out: raise ValueError('read-back differs')
    return sum(1 for _ in B.resources())

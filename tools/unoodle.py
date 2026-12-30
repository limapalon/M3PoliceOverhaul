#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Copy Oodle-compressed SDS v20 archives (Mafia: DE) as uncompressed ones that sds20.py can read.
usage: unoodle.py <game folder with oo2core_8_win64.dll> <out folder> <archive>...   (the game is only read)"""
import sys, struct, pathlib, subprocess, os
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import sds20
W = pathlib.Path(__file__).resolve().parent.parent; game, out = map(pathlib.Path, sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True)
tmp = out / '.blocks.in'; res = out / '.blocks.out'; plan = []
with open(tmp, 'wb') as w:
    for a in sys.argv[3:]:
        A = sds20.Archive(a)
        for v, us, o, cs, comp in A.blocks:
            A.f.seek(o); d = A.f.read(cs)
            if comp and d[:1] != b'\x78': w.write(struct.pack('<II', cs, us) + d)
        plan.append((a, A))
def unpack():
    """Windows: calls the game's own DLL. Linux: tools/unoodle/unoodle.exe does (made from unoodle.c when it is not there), with wine"""
    if os.name == 'nt':
        import ctypes as c
        f = c.CDLL(str((game / 'oo2core_8_win64.dll').resolve())).OodleLZ_Decompress; f.restype = c.c_longlong; L, I, P = c.c_longlong, c.c_int, c.c_void_p; f.argtypes = [P, L, P, L, I, I, I, P, L, P, P, P, L, I]; n = 0
        with open(tmp, 'rb') as i, open(res, 'wb') as o:
            while h := i.read(8):
                cs, us = struct.unpack('<II', h); d = i.read(cs); b = c.create_string_buffer(us + 64)
                if f(d, cs, b, us, 1, 0, 0, None, 0, None, None, None, 0, 3) != us: sys.exit('a block could not be unpacked')
                o.write(b.raw[:us]); n += 1
        return print(n, 'blocks')
    exe = W / 'tools/unoodle/unoodle.exe'; z = lambda p: 'Z:' + str(pathlib.Path(p).resolve()).replace('/', '\\')
    if not exe.exists(): subprocess.run(['x86_64-w64-mingw32-gcc', '-O2', '-o', str(exe), str(exe.with_suffix('.c'))], check=True)
    r = subprocess.run(['wine', str(exe), z(game / 'oo2core_8_win64.dll'), z(tmp), z(res)], env=dict(os.environ, WINEPREFIX=str(W / 'wine-prefix'), WINEDEBUG='-all', WINEDLLOVERRIDES='mscoree,mshtml='), capture_output=True, text=True); print(r.stdout[-300:], r.stderr[-400:] if r.returncode else '')
    if r.returncode: sys.exit(r.returncode)
unpack()
import zlib
with open(res, 'rb') as f:
    for a, A in plan:
        raw = open(a, 'rb').read(); tt, bt = struct.unpack_from('<II', raw, 16); o_ = bytearray(raw[:bt + 9])
        for v, us, o, cs, comp in A.blocks:
            d = raw[o:o + cs]; d = (zlib.decompress(d) if d[:1] == b'\x78' else f.read(us)) if comp else d; o_ += struct.pack('<IB', len(d), 0) + d
        (out / pathlib.Path(a).name).write_bytes(bytes(o_) + b'\0' * 5)
tmp.unlink(); res.unlink(); print(len(plan), 'archives written to', out)

#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Print the police offence table(s) of a tables.sds (Mafia III or Mafia: DE). usage: offences.py <tables.sds>..."""
import sys, re, struct, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent)); import sds20
E = pathlib.Path.home() / 'Games/mafia2-modding/research/mafia-toolkit-src/MafiaToolkit-master/Mafia2Libs/ResourceTypes/FileTypes/M3/XBin/Types/Enumerators/PoliceEnums.cs'
N = {int(b): a for a, b in re.findall(r'E_OT_(\w+) = (\d+)', E.read_text('utf-8-sig'))}
def tables(p):
    for t, v, fh, size, rd in sds20.Archive(p).resources():
        if t != 'SystemObjectDatabase': continue
        d = rd(size)
        if b'/xbin/tables_group.xbin' not in d: continue
        for m in re.finditer(rb'(?s)(?=(.{4})\1[A-Z][a-z])', d):
            o = m.start(); a, b = struct.unpack_from('<II', d, o)
            if a != b or not 20 <= a <= 70 or not 32 < d[o+8] < 127: continue
            for w in (92, 88, 96, 100, 104):
                if o + 40 + w * a > len(d): continue
                r = [struct.unpack_from('<III', d, o + 40 + w * i) for i in range(a)]
                if sum(x[1] < 60 and x[2] in (0, 1) for x in r) == a and len({x[1] for x in r}) > 15:
                    yield d[o+8:o+40].split(b'\0')[0].decode(), w, [(x[1], x[2], struct.unpack_from('<10f', d, o+40+w*i+12), struct.unpack_from('<i', d, o+40+w*i+52)[0]) for i, x in enumerate(r)]
if __name__ == '__main__':
    for p in sys.argv[1:]:
        for c, w, r in tables(p):
            print('##', p, c, len(r), 'rows of', w)
            for t, on, f, lv in r: print('%2d %-38s %d  %-34s %-16s %d' % (t, N.get(t, '?'), on, ' '.join('%g' % x for x in f[:4]), ' '.join('%g' % x for x in f[4:7]), lv))

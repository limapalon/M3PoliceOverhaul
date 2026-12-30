# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon
"""The label over the health bar reads its text anew every time it appears (gui/ingame_gui.sds, minimap).   usage: label.py on | off | status | build
The text field ignores a label it already shows, so "New Bordeaux Police" stayed on the screen in Sinclair. Setting textUpperCase always reads the text again. radar.SetSheriffSearchIndicator, case "attacking": the jump behind the label and the unused case behind it
(9 bytes, never reached by the two states 0 and 1 the game sends) become  this.sheriff_notification_text.textUpperCase = false;  the unused case moves 4 bytes on. The size stays the same, nothing else in the archive changes."""
import sys, shutil, hashlib, pathlib, subprocess, os
W = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / 'tools')); import sds20, sds20_patch
GAME = pathlib.Path(os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III')) / 'sds_retail/gui/ingame_gui.sds'; CLEAN = W / 'clean/ingame_gui.sds'; OUT = W / 'mods/police/build/label/ingame_gui.sds'
SHA = ('f0c7ef2b9bd6f860351faf52c1aa3e4ce05484db', '585782bc3ee4fdfe67b7366bb03cf3d2e4ae036a')      # the originals of GOG and Steam (build 25957813)
sha = lambda p: hashlib.sha1(p.read_bytes()).hexdigest()
CODE = bytes.fromhex('d030103800000 9d066ec04276 1f205107700 0009d066ec04266 1f205d066ef042cf20a4ff50301d066ed042cf30a61c205105500000910500000104c0000d1d6608d0366fc0966c50a66c60ad21a06000024001023000060'.replace(' ', ''))
OLD, NEW = bytes.fromhex('105500000910500000'), bytes.fromhex('d066ed042761bf0509'); SW_OLD, SW_NEW = bytes.fromhex('1bb9ffff028affff97ffffb9ffff47'), bytes.fromhex('1bbdffff028affff97ffffbdffff47')
def build():
    if not CLEAN.exists():
        assert sha(GAME) in SHA, 'the installed interface file is not the original'; shutil.copy2(GAME, CLEAN)
    assert sha(CLEAN) in SHA; A = sds20.Archive(CLEAN); hit = []
    for t, v, fh, size, rd in A.resources():
        if t == 'Flash' and size == 122448:
            st = A.pos; d = rd(size); assert d.count(CODE) == 1; hit.append((st, d, d.index(CODE)))
    assert len(hit) == 1; st, d, i = hit[0]; assert d[i + 49:i + 58] == OLD and d[i + 124:i + 139] == SW_OLD
    OUT.parent.mkdir(parents=True, exist_ok=True); sds20_patch.patch(CLEAN, OUT, [(st + i + 49, OLD, NEW), (st + i + 124, SW_OLD, SW_NEW)])
    a = [(t, v, fh, size, rd(size)) for t, v, fh, size, rd in sds20.Archive(CLEAN).resources()]; b = [(t, v, fh, size, rd(size)) for t, v, fh, size, rd in sds20.Archive(OUT).resources()]
    n = [k for k, (x, y) in enumerate(zip(a, b)) if x != y]; assert len(a) == len(b) and len(n) == 1 and sum(x != y for x, y in zip(a[n[0]][4], b[n[0]][4])) <= 17
    print('built:', OUT, len(a), 'files inside, 1 changed,', sum(x != y for x, y in zip(a[n[0]][4], b[n[0]][4])), 'bytes')
def running(): return subprocess.run(['pgrep', '-i', '^mafia3defin'], capture_output=True).returncode == 0
def status(): h = sha(GAME); return 'off' if h in SHA else 'on' if OUT.exists() and h == sha(OUT) else 'UNKNOWN FILE'
def main(c):
    if c == 'build': return build()
    if c in ('on', 'off'):
        if running(): sys.exit('Close the game first.')
        if status() == 'UNKNOWN FILE': sys.exit('The installed interface file is neither the original nor ours, left alone.')
        if c == 'on' and not OUT.exists(): build()
        src = OUT if c == 'on' else CLEAN; assert src.exists(); shutil.copyfile(src, GAME); assert sha(GAME) == sha(src)
    print('label:', status())
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'status')

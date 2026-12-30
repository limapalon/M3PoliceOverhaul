# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon
"""Three things in all 14 languages.   usage: names.py on | off | status | build
1. The name of the unused police car (samson_wizard_p): "Protector" instead of "xxx" (entry 60000013).
2. The word on the HUD while somebody sees Lincoln: "Spotted" instead of "Combat" (entry enemy_state_combat), because at levels 1 and 2 nobody fights any more. The game uses it for all enemies.
Both old texts are shared with other entries, so each gets a text of its own at the end of the table; every other entry stays as it is."""
import sys, struct, shutil, hashlib, pathlib, subprocess, os
from concurrent.futures import ProcessPoolExecutor
W = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(W / 'tools')); import sds20, sds20_patch
GAME = pathlib.Path(os.environ.get('M3_GAME', '/mnt/storage/GOG/Mafia III')) / 'sds_retail/string_tables'; CLEAN = W / 'clean/string_tables'; OUT = W / 'mods/police/build/names'
NAME = {**dict.fromkeys('en cz de es es-la fr it pl pt ru'.split(), 'Protector'), 'ja': 'プロテクター', 'ko': '프로텍터', 'zh-s': '守护者', 'zh-t': '守護者'}
SPOTTED = {'en': 'Spotted', 'de': 'Entdeckt', 'fr': 'Repéré', 'it': 'Avvistato', 'es': 'Detectado', 'es-la': 'Detectado', 'pt': 'Avistado', 'pl': 'Zauważony', 'cz': 'Spatřen', 'ru': 'Замечен', 'ja': '発見', 'ko': '발각됨', 'zh-s': '被发现', 'zh-t': '被發現'}      # ja, ko, zh not checked by a speaker
WAS = {'en': 'Combat', 'de': 'Kampf', 'fr': 'Combat', 'it': 'Combattimento', 'es': 'Combate', 'es-la': 'Combate', 'pt': 'Combate', 'pl': 'Walka', 'cz': 'Boj', 'ru': 'Бой', 'ja': '交戦中', 'ko': '전투', 'zh-s': '战斗', 'zh-t': '戰鬥'}
# 3. Jean-Baptiste's ammo perks: the plugin gives whole magazines, one more for every level, so the texts no longer say 20 / 40 / 60 percent. Four kinds of weapon, three levels. pl, cz, ru, ja, ko, zh not checked by a speaker
AMMO = {'en': ['Carry 1 Extra Magazine', 'Carry 2 Extra Magazines', 'Carry 3 Extra Magazines'], 'de': ['1 zusätzliches Magazin', '2 zusätzliche Magazine', '3 zusätzliche Magazine'], 'fr': ['1 chargeur supplémentaire', '2 chargeurs supplémentaires', '3 chargeurs supplémentaires'],
    'it': ['+1 caricatore', '+2 caricatori', '+3 caricatori'], 'es': ['1 cargador adicional', '2 cargadores adicionales', '3 cargadores adicionales'], 'es-la': ['1 cargador adicional.', '2 cargadores adicionales.', '3 cargadores adicionales.'], 'pt': ['1 carregador extra', '2 carregadores extras', '3 carregadores extras'],
    'pl': ['1 dodatkowy magazynek', '2 dodatkowe magazynki', '3 dodatkowe magazynki'], 'cz': ['1 zásobník navíc', '2 zásobníky navíc', '3 zásobníky navíc'], 'ru': ['1 дополнительный магазин.', '2 дополнительных магазина.', '3 дополнительных магазина.'],
    'ja': ['予備マガジン +%d' % n for n in (1, 2, 3)], 'ko': ['예비 탄창 +%d' % n for n in (1, 2, 3)], 'zh-s': ['备用弹匣 +%d' % n for n in (1, 2, 3)], 'zh-t': ['備用彈匣 +%d' % n for n in (1, 2, 3)]}
KINDS = ('pistol', 'smg', 'shotgun', 'rifle')
u = struct.unpack_from; sha = lambda p: hashlib.sha1(p.read_bytes()).hexdigest(); file = lambda l: 'stringtable_%s.sds' % l
def fnv64(t):
    h = 0xcbf29ce484222325
    for c in t.encode(): h = ((h * 0x100000001b3) & (1 << 64) - 1) ^ c
    return h
KEY, STATE = fnv64('60000013'), fnv64('enemy_state_combat')
def texts(d):
    """number -> (place of the entry, text)"""
    r = {}
    for k in range(u('<I', d, 40)[0]):
        o = 48 + 16 * k; h, off = u('<QI', d, o); q = o + 8 + off; r[h] = (o, d[q:d.index(b'\0', q)])
    return r
def main_table(p):
    A = sds20.Archive(p)
    for t, v, fh, size, rd in A.resources():
        if size > 100000: return A.pos, rd(size)
def edit(d, key, before, name):
    n = u('<I', d, 8)[0]; o, old = texts(d)[key]; assert old == before.encode(), old; new = name.encode() + b'\0'; e = bytearray(d[:12 + n] + new + d[12 + n:])
    struct.pack_into('<I', e, 8, n + len(new)); struct.pack_into('<I', e, o + 8, 12 + n - o - 8); return bytes(e)
def make(l):
    st, d = main_table(CLEAN / file(l)); want = {KEY: ('xxx', NAME[l]), STATE: (WAS[l], SPOTTED[l])}; a = texts(d)
    for k in KINDS:
        for n in (1, 2, 3):
            h = fnv64('skills_auxammo_%s_desc_%d' % (k, n)); old = a[h][1].decode('utf8'); assert '%d0' % (2 * n) in old, (l, old); want[h] = (old, AMMO[l][n - 1])
    new = d
    for h, (old, t) in want.items(): new = edit(new, h, old, t)
    b = texts(new); assert a.keys() == b.keys(); assert {h for h in a if a[h][1] != b[h][1]} == set(want) and all(b[h][1].decode('utf8') == t for h, (_, t) in want.items())
    rest = b''.join(x[1] for h, x in a.items()).decode('utf8', 'replace'); missing = set(''.join(t for _, t in want.values())) - set(rest); assert not missing, (l, missing)      # only letters the game's own texts use, so its fonts have them
    n = sds20_patch.replace(CLEAN / file(l), OUT / file(l), {st: new}, budget=lambda b0, x, y: (b0[0] + len(y) - len(x), *b0[1:])); return '%s %s, %s, %s: %d of %d texts changed, %d resources' % (l, NAME[l], SPOTTED[l], AMMO[l][0], len(want), len(a), n)
def main(a):
    if a not in ('status', 'build') and subprocess.run(['pgrep', '-i', '^mafia3defin'], capture_output=True).stdout: sys.exit('Close the game first.')
    CLEAN.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    for l in NAME:
        if not (CLEAN / file(l)).exists(): assert texts(main_table(GAME / file(l))[1])[KEY][1] == b'xxx'; shutil.copy2(GAME / file(l), CLEAN / file(l))
    if a == 'build' or not all((OUT / file(l)).exists() for l in NAME):
        with ProcessPoolExecutor(6) as X: print('\n'.join(X.map(make, NAME)))
    if a in ('on', 'off'):
        for l in NAME:
            if sha(GAME / file(l)) not in (sha(CLEAN / file(l)), sha(OUT / file(l))): sys.exit(file(l) + ' in the game is none of our versions; nothing changed.')
        for l in NAME: shutil.copy2((OUT if a == 'on' else CLEAN) / file(l), GAME / file(l))
    now = [sha(GAME / file(l)) for l in NAME]; print('names:', 'on' if now == [sha(OUT / file(l)) for l in NAME] else 'off' if now == [sha(CLEAN / file(l)) for l in NAME] else 'mixed or unknown')
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else 'status')

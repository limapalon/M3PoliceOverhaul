#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Makes the 26 changed game files of Police Overhaul out of YOUR copies of the two games. Nothing of the games is in this repository.

  python tools/build_assets.py <folder of Mafia III: Definitive Edition> <folder of Mafia: Definitive Edition> [result folder] [--anyway]

Mafia III must be UNMODIFIED (verify the files in Steam or GOG Galaxy first) and have its three story DLCs. Mafia: Definitive Edition gives eight animations; it needs the game's own oo2core_8_win64.dll.
Both folders are only read. The result (default: dist/) has the same subfolders as the game. --anyway: also with files this program does not know, for example of another version of the game."""
import sys,os,json,shutil,hashlib,pathlib,subprocess,time
from concurrent.futures import ThreadPoolExecutor
R=pathlib.Path(__file__).resolve().parents[1]; X=R/'work'; POLICE='ticket25'
LANG='cz de en es es-la fr it ja ko pl pt ru zh-s zh-t'.split(); A2='sds_retail/cutscenes/fmv/act_2/'
VITO=['sds_retail/script/quest_get_grecco_p.sds',A2+'fmv_0320_a2_get_grecco.sds',A2+'fmv_0340_a2_greccos_demise.sds','sds_retail/combinables/behavior_profiles.sds']
STATION='dlc/598020/content300/sds/script/dlc01/quest_dlc01_sheriff_ambient_s.sds'
CHANGED=['sds_retail/tables/%s.sds'%x for x in('tables','ingame','temp_tables')]+['sds_retail/basic_anim/%s.sds'%x for x in('script_prop_grips','anim_project')]+['sds_retail/gui/ingame_gui.sds','sds_retail/combinables/spawnprofiles.sds',STATION]+['sds_retail/string_tables/stringtable_%s.sds'%l for l in LANG]
READ=['sds_retail/basic_anim/basic_anim.sds','sds_retail/script/owa_vito_assa_shared.sds','dlc/598022/content500/sds/script/dlc03/quest_dlc03_sanatorium_s.sds']      # only read: carjacking, banknote, pen
def find(root,rel):
    """the file whatever the case of its folders is, or None"""
    p=pathlib.Path(root)
    for part in rel.split('/'):
        p=next((x for x in p.iterdir() if x.name.lower()==part.lower()),None) if p.is_dir() else None
        if p is None: return None
    return p
def sha(p):
    h=hashlib.sha1()
    with open(p,'rb') as f:
        for b in iter(lambda: f.read(1<<20),b''): h.update(b)
    return h.hexdigest()
def run(name,*cmd,env=None):
    t=time.time(); r=subprocess.run([sys.executable,*map(str,cmd)],cwd=X,env=dict(os.environ,**(env or {})),capture_output=True,text=True,stdin=subprocess.DEVNULL); (X/(name+'.log')).write_text(r.stdout+r.stderr,encoding='utf-8')
    if r.returncode: raise SystemExit('%s failed, see %s:\n%s'%(name,X/(name+'.log'),(r.stderr or r.stdout)[-600:]))
    print('  %-10s %.0f s'%(name,time.time()-t),flush=True)
def main(a):
    anyway='--anyway' in a; a=[x for x in a if not x.startswith('--')]
    if len(a) not in(2,3): sys.exit(__doc__)
    m3,m1=map(pathlib.Path,a[:2]); out=pathlib.Path(a[2]) if len(a)>2 else R/'dist'
    if any(str(out.resolve()).lower().startswith(str(g.resolve()).lower()) for g in(m3,m1)): sys.exit('The result folder must not be inside a game folder.')
    if out.exists() and any(out.iterdir()): sys.exit('The result folder is not empty: %s'%out)
    src={f: find(m3,f) for f in CHANGED+VITO+READ}; gone=[f for f,p in src.items() if not p]
    if gone: sys.exit('Not found in %s:\n  %s'%(m3,'\n  '.join(gone)))
    oodle=find(m1,'oo2core_8_win64.dll'); arch=[find(m1,'sds_retail/basic_anim/'+n) for n in('basic_anim.sds','anim_project.sds')]
    if not oodle or None in arch: sys.exit('This is not the folder of Mafia: Definitive Edition: %s'%m1)
    known=json.loads((R/'tools/originals.json').read_text()); odd=[f for f in CHANGED+VITO if sha(src[f]) not in known[f].values()]
    if odd and not anyway: sys.exit('These files are not the originals this program knows (GOG; Steam June 2020 and October 2026). Another mod, or another version?\n  %s\nVerify the game files, or use --anyway.'%'\n  '.join(odd))
    if X.exists():
        if not (X/'made-by-build_assets').exists(): sys.exit('There is a folder "work" that is not mine: %s'%X)
        shutil.rmtree(X)
    X.mkdir(); (X/'made-by-build_assets').touch(); G=X/'game'; skip=shutil.ignore_patterns('*.sds','*.hk','__pycache__','build','known.txt','original','unoodle.exe')
    for d in('mods','tools','index'): shutil.copytree(R/d,X/d,ignore=skip)
    for f,p in src.items(): (G/f).parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(p,G/f)
    (X/'clean/string_tables').mkdir(parents=True)
    for f in CHANGED: shutil.copyfile(src[f],X/('clean/string_tables' if 'string_tables' in f else 'clean')/pathlib.Path(f).name)
    env={'M3_GAME':str(G),'PYTHONUTF8':'1'}; P=X/'mods/police'; B=P/'build'; print('building',flush=True)
    def tables(): run('police',P/'police.py','build',POLICE,env=env); run('money',X/'mods/police-money/build.py',B/POLICE/'ingame.sds',X/'ingame.sds',env=env)
    def people(): run('deputies',P/'deputies.py','build',env=env); run('vito',X/'mods/vito-grecco/vito.py','package',G/'sds_retail',B/'deputies/spawnprofiles.sds',X/'vito',env=env)
    def moves(): run('unpack',X/'tools/unoodle.py',m1.resolve(),X/'m1de-anim',*[p.resolve() for p in arch],env=env); run('animation',X/'mods/police-anim/build.py','build',env=env)
    jobs=[tables,people,moves,lambda: run('names',P/'names.py','build',env=env),lambda: run('label',P/'label.py','build',env=env),lambda: run('station',P/'station.py','build',env=env)]
    with ThreadPoolExecutor(3) as pool: [j.result() for j in [pool.submit(j) for j in jobs]]
    made={}
    for f in CHANGED: n=pathlib.Path(f).name; made[f]=X/'ingame.sds' if n=='ingame.sds' else B/POLICE/n if '/tables/' in f else X/'mods/police-anim'/n if '/basic_anim/' in f else B/'names'/n if 'string_tables' in f else B/'label'/n if '/gui/' in f else B/'station'/n if f==STATION else X/'vito'/f[len('sds_retail/'):]
    for f in VITO: made[f]=X/'vito'/f[len('sds_retail/'):]
    for f,p in made.items(): t=out/src[f].relative_to(m3); t.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(p,t)
    print(len(made),'files are in',out,'- keep your originals, then copy them into the game folder together with the plugin and the script')
if __name__=='__main__': main(sys.argv[1:])

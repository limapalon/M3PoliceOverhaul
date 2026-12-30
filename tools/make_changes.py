#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Every single change of Police Overhaul in the game's files, read out of the finished package: before -> after. usage: make_changes.py <folder of the package> <folder with the originals, several with : between> <result.txt>"""
import sys,pathlib,struct,difflib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent)); import merge
def line(l): return '%s%s%s'%(l[1],''.join(' %s="%s"'%a for a in l[2]),' = '+l[3][0].strip() if l[3] and l[3][0].strip() else '')
def where(L,i):
    q=L[min(i,len(L)-1)][0]; o=[]
    for k in range(min(i,len(L)-1)-1,-1,-1):
        if L[k][0]<q: q=L[k][0]; o.append(line(L[k])[:70])
        if q<=1: break
    return ' > '.join(reversed(o))
def num(b): f=struct.unpack('<f',b)[0]; i=struct.unpack('<i',b)[0]; return '%.6g'%f if i and 1e-4<abs(f)<1e7 else str(i)
def main(pkg,orig,out):
    pkg,orig=pathlib.Path(pkg),[pathlib.Path(x) for x in orig.split(':')]; o=['Every change of Police Overhaul in the files of the game, for merging by hand.','Made from the finished files. "-" is the original, "+" is ours. Numbers in tables: place in the entry (hexadecimal), original -> ours.','']; n=0
    for p in sorted(pkg.rglob('*.sds')):
        A,B=merge.load(next(q for r in orig for q in r.rglob(p.name))),merge.load(p); o+=['='*100,str(p.relative_to(pkg)).replace('/','\\'),'='*100]
        for k in B:
            if k not in A: n+=1; o+=['','--- '+merge.label(k),'  new, %d bytes (banknote and pen of the ticket scene). Cannot be merged by hand'%len(B[k][1])]; continue
            a,b=A[k][1],B[k][1]
            if a==b: continue
            n+=1; o+=['','--- '+merge.label(k)]
            if k[0]=='XML':
                x,y=merge.tree(a)[1],merge.tree(b)[1]
                for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
                    if op!='equal': o+=['  in '+where(x,i1)]+['    - '+line(l) for l in x[i1:i2]]+['    + '+line(l) for l in y[j1:j2]]
            elif len(a)==len(b):
                if k[0]=='Flash': o+=['  %x: %02x -> %02x'%(i,u,v) for i,(u,v) in enumerate(zip(a,b)) if u!=v]
                elif any(x in p.name for x in('sheriff','spawnprofiles','grecco')):
                    i=0
                    while i<len(a):
                        if a[i]!=b[i]: o.append('  %x: %s -> %s'%(i,a[i:i+8].hex(),b[i:i+8].hex())); i+=8
                        else: i+=1
                else: o+=['  %x: %s -> %s'%(i,num(a[i:i+4]),num(b[i:i+4])) for i in range(0,len(a)-3,4) if a[i:i+4]!=b[i:i+4]]
            elif 'stringtable' in p.name: o+=['  text "60000013" (in the original "xxx") -> the name Protector, for the police car Samson Protector','  text "enemy_state_combat" (in English "Combat") -> "Spotted"','  the texts of Jean-Baptiste\'s ammunition perks: one more magazine instead of 20, 40 and 60 percent','  all in the language of the file']
            elif 'behavior_profiles' in p.name: o.append('  %d -> %d bytes: one more rule, a sidearm for Vito'%(len(a),len(b)))
            else: o.append('  %d -> %d bytes: eight animations for ticket and arrest, and their names in the list. Cannot be merged by hand'%(len(a),len(b)))
        o.append('')
    pathlib.Path(out).write_text('\r\n'.join(o)); print(n,'entries,',len(o),'lines')
if __name__=='__main__': main(*sys.argv[1:4])

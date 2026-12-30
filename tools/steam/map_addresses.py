#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Where are the plugin's places in the Steam program? Reads both programs, changes nothing. Code: the instructions round a place, addresses blanked, must be found exactly once; then both are compared instruction by instruction.
Data: what the same instruction of matched functions points to, all witnesses must agree. usage: map_addresses.py <policeoverhaul.c>   writes tools/steam/map.json (or map-<EDITION>.json, environment variable EDITION)"""
import re,struct,subprocess,sys,bisect,json,pathlib,collections,concurrent.futures as cf
import os
W=pathlib.Path(__file__).resolve().parents[2]; GOG='/mnt/storage/GOG/Mafia III/Mafia3DefinitiveEdition.exe'; B=0x140000000
EDITIONS={'steam-2026-10':'/mnt/storage/SteamLibrary/steamapps/common/Mafia III/mafia3definitiveedition.exe','steam-2020-06':'/mnt/storage/mafia3-2020-june/Mafia3DefinitiveEdition.exe','steam-2020-05':'/mnt/storage/mafia3-2020/Mafia3DefinitiveEdition.exe'}
ED=os.environ.get('EDITION','steam-2026-10'); ST=EDITIONS[ED]; MAP='tools/steam/map.json' if ED=='steam-2026-10' else 'tools/steam/map-%s.json'%ED; MAP=os.environ.get('MAPOUT',MAP)      # which program is compared with GOG's; MAPOUT=<file> writes elsewhere, for a source with only a few new places
class X:
    def __init__(s,p):
        s.p=p; f=open(p,'rb'); d=f.read(0x1000); pe=struct.unpack_from('<I',d,60)[0]; n=struct.unpack_from('<H',d,pe+6)[0]; so=pe+24+struct.unpack_from('<H',d,pe+20)[0]; s.sec=[]
        for i in range(n): q=d[so+40*i:so+40*i+40]; s.sec.append((q[:8].rstrip(b'\0').decode('latin1'),)+struct.unpack_from('<4I',q,8))
        t=next(x for x in s.sec if x[0]=='.text'); s.tv=t[2]; f.seek(t[4]); s.tx=f.read(t[3]); pd=next(x for x in s.sec if x[0]=='.pdata'); f.seek(pd[4]); r=f.read(pd[1]//12*12); s.pd=sorted(struct.unpack_from('<2I',r,i) for i in range(0,len(r),12)); s.st=[x[0] for x in s.pd]; s.c={}
    def dis(s,a,b):
        if (a,b) in s.c: return s.c[(a,b)]
        o=subprocess.run(['objdump','-d','-M','intel','--insn-width=16','--start-address=%d'%(B+a),'--stop-address=%d'%(B+b),s.p],capture_output=True,text=True).stdout.splitlines()[7:]; r=[]
        for l in o:
            q=l.split('\t')
            if len(q)>=3 and ':' in q[0]: r.append((int(q[0].strip()[:-1],16)-B,bytes.fromhex(q[1].replace(' ','')),q[2].strip()))
        s.c[(a,b)]=r; return r
    def fn(s,a):
        i=bisect.bisect_right(s.st,a)-1; return s.pd[i] if i>=0 and s.pd[i][0]<=a<s.pd[i][1] else None
g,t=X(GOG),X(ST)
def target(i):
    m=re.search(r'# 0x([0-9a-f]+)',i[2]) or re.match(r'(?:call|jmp|j\w+|bnd jmp)\s+0x([0-9a-f]+)$',i[2]); return int(m[1],16)-B if m else None
def pat(ins,f0,f1):
    r=b''; n=0
    for i in ins:
        x=target(i)
        if x is not None and not f0<=x<f1 and len(i[1])>=5:
            w=struct.pack('<i',x-(i[0]+len(i[1]))); k=i[1].rfind(w)
            if k>=0: r+=re.escape(i[1][:k])+b'.{4}'+re.escape(i[1][k+4:]); n+=k+len(i[1])-k-4; continue
        w=re.search(r'\*[1248]\+0x([0-9a-f]+)\]',i[2])      # a jump table inside the program: its place is an address as well
        if w and 0x1000<int(w[1],16)<0x4a00000:
            k=i[1].rfind(struct.pack('<I',int(w[1],16)))
            if k>=0: r+=re.escape(i[1][:k])+b'.{4}'+re.escape(i[1][k+4:]); n+=len(i[1])-4; continue
        r+=re.escape(i[1]); n+=len(i[1])
    return r,n
def compare(a0,a1,b0):
    x,y=g.dis(a0,a1),t.dis(b0,b0+a1-a0); same=0; diff=[]; V=[]
    for p,q in zip(x,y):
        if p[0]-a0!=q[0]-b0 or len(p[1])!=len(q[1]): return same,diff+['lengths part at %x'%p[0]],V
        i,j=target(p),target(q)
        if i is not None and j is not None and p[2].split()[0]==q[2].split()[0]: V.append((i,j)); same+=1
        elif p[1]!=q[1] and re.sub(r'(\*[1248]\+)0x[0-9a-f]{6,7}\]',r'\1]',p[2])==re.sub(r'(\*[1248]\+)0x[0-9a-f]{6,7}\]',r'\1]',q[2]): same+=1
        elif p[1]!=q[1]: diff.append('%x: %s | %s'%(p[0],p[2],q[2]))
        else: same+=1
    return same,diff,V
def code(a):
    f=g.fn(a); tries=[]
    if f: tries+=[(f[0],min(f[1],max(a+60,f[0]+160))),(f[0],min(f[1],max(a+160,f[0]+420))),(f[0],f[1])]
    else: tries+=[(a,a+24),(a,a+48)]
    seen=0
    for a0,a1 in tries:
        if a1-a0>3000: a0=max(f[0],a-0); 
        ins=[i for i in g.dis(a0,a1)]
        if not ins: continue
        p,n=pat(ins,a0,a1); h=[m.start()+t.tv for m in re.finditer(b'(?s)(?='+p+b')',t.tx)][:5]; seen=len(h)
        if len(h)==1 and n>=12:
            b0=h[0]; e=min(f[1] if f else a1,a0+2400); s_,d,V=compare(a0,e,b0); on=any(i[0]==a for i in ins) or a0==a; return a,b0+a-a0,s_,d,V,on
    if f:      # the function itself differs somewhere: only what stands round the place, from a start of an instruction
        L=g.dis(*f); k=next((i for i,x in enumerate(L) if x[0]>=a),None)
        for w in((6,10),(10,16),(16,28),(28,40)):
            ins=L[max(0,k-w[0]):k+w[1]]; p,n=pat(ins,ins[0][0],ins[-1][0]+len(ins[-1][1])); h=[m.start()+t.tv for m in re.finditer(b'(?s)(?='+p+b')',t.tx)][:5]; seen=len(h)
            if len(h)==1 and n>=16: s_,d,V=compare(ins[0][0],ins[-1][0]+len(ins[-1][1]),h[0]); return a,h[0]+a-ins[0][0],s_,d+['only the surroundings, the function differs'],V,L[k][0]==a
    return a,None,0,['found %d times'%seen],[],False
def numbers(src):
    s='\n'.join(re.sub(r'//.*','',l) for l in open(src).read().split('\n')); s=re.sub(r'\bP\(([0-9a-f]{5,7})\)',r'0x\1',s); return sorted({int(m[1],16) for m in re.finditer(r'(?<![0-9a-zA-Z_])0x([0-9a-f]{5,8})u?(?:ll)?(?![0-9a-zA-Z])',s) if 0x40000<int(m[1],16)<0x7400000}-{0x6000000,0x7000000,0x6922000,0x4900000})
def refs(x,a):
    """every place in the code whose four bytes point to a (behind them: nothing, one or four more bytes of the instruction)"""
    import numpy as np
    r=[]
    for sh in range(4):
        v=np.frombuffer(x.tx,'<i4',(len(x.tx)-sh)//4,sh); pos=np.arange(len(v),dtype=np.int64)*4+sh+x.tv
        for more in(0,1,4): r+=[int(p) for p in pos[(pos+4+more+v)==a]]
    return sorted(r)
def witness(a,limit=14):
    """where do matched functions of the Steam program point that point to a here?"""
    V=collections.Counter(); seen=set()
    for p in refs(g,a):
        f=g.fn(p)
        if not f or f[0] in seen or f[1]-f[0]>6000: continue
        seen.add(f[0]); r=code(f[0])
        if r[1] is None: continue
        for i,j in r[4]:
            if i==a: V[j]+=1
        if sum(V.values())>=limit or len(seen)>60: break
    return a,V
def by_neighbours(a,M):
    """the code is there several times: the copy whose shift is that of the places before or after it"""
    A=sorted(M); k=bisect.bisect(A,a); D={M[x]-x for x in A[max(0,k-2):k+2]}; f=g.fn(a); a0,a1=(f[0],f[1]) if f else (a,a+48); a1=min(a1,a0+900); p,n=pat(g.dis(a0,a1),a0,a1); h=[m.start()+t.tv for m in re.finditer(b'(?s)(?='+p+b')',t.tx)]; c=[x for x in h if x-a0 in D]
    return (c[0]+a-a0,len(h)) if len(c)==1 else (None,len(h))
if __name__=='__main__':
    N=numbers(sys.argv[1]); C=[a for a in N if a<g.tv+len(g.tx)]; D=[a for a in N if a not in C]; R={}; votes=collections.defaultdict(collections.Counter)
    with cf.ProcessPoolExecutor(10) as ex:
        for a,b,s_,d,V,on in ex.map(code,C,chunksize=2):
            R[a]=b
            for i,j in V: votes[i][j]+=1
            if b is None or d or not on: print('%7x -> %s same %d %s %s'%(a,'%x'%b if b else 'NOT FOUND',s_,'' if on else 'NOT AT AN INSTRUCTION',d[:3]))
    M={a:b for a,b in R.items() if b}; W2={}
    with cf.ProcessPoolExecutor(10) as ex:
        Q=[a for a in C if not R[a]]+D+[0x5049f38]
        for a,V in ex.map(witness,Q): W2[a]=V; votes[a]+=V
    for a in [a for a in C if not R[a]]:
        b,n=by_neighbours(a,M); v=W2[a]; R[a]=b if b and (not v or set(v)=={b}) else next(iter(v)) if len(v)==1 and not b else None; print('%7x: copies on Steam %d, by neighbours %s, witnesses %s -> %s'%(a,n,'%x'%b if b else '-',{'%x'%j:k for j,k in v.items()},'%x'%R[a] if R[a] else 'OPEN'))
    print('code: %d of %d found'%(sum(b is not None for b in R.values()),len(C))); cross=[(a,R[a],votes[a]) for a in C if R[a] and votes.get(a)]; print('cross-checked by calls from other places: %d, disagree: %s'%(len(cross),[('%x'%a,'%x'%b,v) for a,b,v in cross if set(v)!={b}]))
    old=json.load(open(W/MAP)) if (W/MAP).exists() else {'code':{},'data':{}}; miss=[k for t in('code','data') for k in old[t] if k not in {'%x'%x for x in [*R,*D,0x5049f38]}]
    if len(miss)>5: sys.exit('NOT WRITTEN: %d places of the old table are not in this source (%s ...)'%(len(miss),miss[:4]))      # a source written another way once emptied all three tables
    json.dump({'code':{'%x'%a:'%x'%b if b else None for a,b in R.items()},'votes':{'%x'%i:{'%x'%j:n for j,n in v.items()} for i,v in votes.items()},'data':{'%x'%a:('%x'%next(iter(votes[a])) if len(votes[a])==1 else None) for a in D+[0x5049f38]}},open(W/MAP,'w'),indent=0)
    for a in D+[0x5049f38]: print('data %x: %s'%(a,{'%x'%j:n for j,n in votes.get(a,{}).items()} or 'NO WITNESS'))
    print('OPEN:',['%x'%a for a in C if not R[a]])

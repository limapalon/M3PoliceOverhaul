#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Do the structures have the same layout in the Steam program? Every function in the areas the plugin works in is laid beside its copy (the shift is known in stretches) and every offset [register+X] that differs is counted. usage: compare_fields.py"""
import sys,json,collections; sys.argv=[sys.argv[0],'x']
from map_addresses import *
M={int(k,16):int(v,16) for k,v in json.load(open(W/MAP))['code'].items() if v}; A=sorted(M); DEL=sorted({M[a]-a for a in A})
def part(r):
    a0,a1=r; C=collections.Counter(); ex={}; ok=bad=lost=0
    F=[f for f in g.pd if a0<=f[0]<a1 and 24<=f[1]-f[0]<=4000]
    if not F: return C,ex,0,0,0
    G=g.dis(F[0][0],F[-1][1]); gi={i[0]:k for k,i in enumerate(G)}; T={}
    def steam(b):
        k=b>>16
        if k not in T: L=t.dis(k<<16,(k<<16)+0x11000); T[k]=({i[0]:n for n,i in enumerate(L)},L)
        return T[k]
    for f0,f1 in F:
        if f0 not in gi: lost+=1; continue
        ins=[]; k=gi[f0]
        while k<len(G) and G[k][0]<f1 and len(ins)<260: ins.append(G[k]); k+=1
        k=bisect.bisect(A,f0); first=[M[x]-x for x in A[max(0,k-1):k+1]]; best=None
        for d in dict.fromkeys(first+DEL):
            b=t.tx[f0+d-t.tv:f0+d-t.tv+12]
            if b[:3]!=ins[0][1][:3] and b[:len(ins[0][1])]!=ins[0][1]: continue
            L=t.dis(f0+d,f0+d+min(f1-f0,1100)) if False else None
            idx,S=steam(f0+d); n=idx.get(f0+d)
            if n is None: continue
            S=S[n:n+len(ins)]; same=sum(p[2].split()[0]==q[2].split()[0] and len(p[1])==len(q[1]) for p,q in zip(ins,S))
            if best is None or same>best[0]: best=(same,d,S)
            if same>=.98*len(ins): break
        if not best or best[0]<.9*len(ins): lost+=1; continue
        ok+=1; hit=False
        for p,q in zip(ins,best[2]):
            if p[2]==q[2] or p[2].split()[0]!=q[2].split()[0]: continue
            x=re.findall(r'\[(r\w+)\+0x([0-9a-f]+)\]',p[2]); y=re.findall(r'\[(r\w+)\+0x([0-9a-f]+)\]',q[2])
            for u,v in zip(x,y):
                if u!=v and u[0]==v[0] and u[0] not in('rip','rsp','rbp') and int(u[1],16)<0x20000: C[(int(u[1],16),int(v[1],16))]+=1; ex.setdefault((int(u[1],16),int(v[1],16)),[]).append('%x'%p[0]); hit=True
        bad+=hit
    return C,ex,ok,bad,lost
if __name__=='__main__':
    R=[]; 
    for a,b in((0x3180000,0x32c0000),(0x3400000,0x3520000),(0x3560000,0x3780000)): R+=[(x,min(x+0x18000,b)) for x in range(a,b,0x18000)]
    C=collections.Counter(); E=collections.defaultdict(list); o=[0,0,0]
    with cf.ProcessPoolExecutor(12) as ex:
        for c,e,a,b,l in ex.map(part,R): C+=c; o[0]+=a; o[1]+=b; o[2]+=l; [E[k].extend(v) for k,v in e.items()]
    print('functions laid beside each other %d, with a different offset %d, no clear copy %d'%tuple(o))
    for (u,v),n in sorted(C.items(),key=lambda x:-x[1])[:60]: print('+%x -> +%x  %+d  %d times, e.g. %s'%(u,v,v-u,n,E[(u,v)][:4]))

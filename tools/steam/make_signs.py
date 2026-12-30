#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""For programs the plugin does not know: a piece of code for every place by which it finds the place itself -> mods/police-plugin/src/signs.h. A sign is only taken when it is there exactly once in ALL FOUR programs and leads to the place known there.
Either the place lies in the piece, or the piece mentions it (a call, or the address of data). usage: make_signs.py"""
import sys,multiprocessing as mp; sys.argv=['x','y']; from map_addresses import *
SRC=W/'mods/police-plugin/src/policeoverhaul.c'
def table(f): J=json.load(open(W/'tools/steam'/f)); return {int(k,16):int(v,16) for d in(J['code'],J['data']) for k,v in d.items()}
def programs():
    global PR; PR=[(g,None)]+[(X(EDITIONS[e]),table(f)) for e,f in(('steam-2020-05','map-steam-2020-05.json'),('steam-2020-06','map-steam-2020-06.json'),('steam-2026-10','map.json'))]; PR[0]=(g,{k:k for k in PR[3][1]})
def masked(ins,a,b):
    """bytes and which of them must be the same: distances to places outside the piece and addresses of jump tables may differ"""
    d=b''.join(i[1] for i in ins); m=bytearray(b'\\1'*0+bytes([1])*len(d)); p=0
    for i in ins:
        x=target(i)
        if x is not None and len(i[1])>=5:
            k=i[1].rfind(struct.pack('<i',x-(i[0]+len(i[1]))))
            if k>=0: m[p+k:p+k+4]=bytes(4)
        w=re.search(r'\*[1248]\+0x([0-9a-f]+)\]',i[2])
        if w and 0x1000<int(w[1],16)<0x4a00000:
            k=i[1].rfind(struct.pack('<I',int(w[1],16)))
            if k>=0: m[p+k:p+k+4]=bytes(4)
        p+=len(i[1])
    return d,bytes(m)
def hits(x,d,m):
    r=re.compile(b'(?s)(?='+b''.join(re.escape(d[i:i+1]) if m[i] else b'.' for i in range(len(d)))+b')'); o=[]
    for h in r.finditer(x.tx):
        o.append(h.start()+x.tv)
        if len(o)>1: break
    return o
def around(a,back,fwd):
    f=g.fn(a) or (a-0x40 if False else a,a+0x100); L=g.dis(max(f[0],a-0x120),min(f[1],a+0x140)) if a-0x120<=f[0] else g.dis(f[0],min(f[1],a+0x140)); k=next((i for i,x in enumerate(L) if x[0]<=a<x[0]+len(x[1])),None)
    if k is None: return None
    s=k
    while s>0 and a-L[s-1][0]<=back: s-=1
    e=k
    while e+1<len(L) and L[e+1][0]+len(L[e+1][1])-a<=fwd: e+=1
    return L[s:e+1]
# data that only one small function hands out (mov rax,[place]; ret): the piece mentions that function, its first instruction holds the place
THROUGH={0x6925748:(0x366efd0,0x366efd0,0x366ed10,0x3674410)}
SIZES=((0,28),(0,40),(0,60),(0,90),(24,40),(40,60),(70,90),(120,140),(0,140))
def sign(k):
    for back,fwd in SIZES:      # the place itself
        if k>=g.tv+len(g.tx): break
        ins=around(k,back,fwd)
        if not ins or sum(len(i[1]) for i in ins)<16: continue
        d,m=masked(ins,0,0); off=k-ins[0][0]
        if sum(m)>=14 and all(hits(x,d,m)==[T[k]-off] for x,T in PR): return k,-1,off,0,d,m
    way=THROUGH.get(k); base=way[0] if way else 0x5049f38 if k==0x5049f50 else k; plus=0 if way else k-base; R=refs(g,base)[:60]      # somebody who mentions it
    for back,fwd in((12,24),(24,24),(24,48),(48,48),(80,80)):
        for p in R:
            ins=around(p,back,fwd)
            if not ins or sum(len(i[1]) for i in ins)<16: continue
            i=next(i for i in ins if i[0]<=p<i[0]+len(i[1])); more=i[0]+len(i[1])-p; d,m=masked(ins,0,0); at=p-ins[0][0]
            if more not in(4,5,8) or m[at] or sum(m)<14: continue
            def leads(x,h): v=struct.unpack_from('<i',x.tx,h+at-x.tv)[0]; return h+at+more+v+plus
            H=[(x,T,hits(x,d,m)) for x,T in PR]
            if way and not all(re.match(b'(?s)\x48\x8b\x05....\xc3',x.tx[f-x.tv:f-x.tv+8]) and f+7+struct.unpack_from('<i',x.tx,f-x.tv+3)[0]==T[k] for (x,T),f in zip(PR,way)): return k,None,0,0,b'',b''
            if all(len(h)==1 and leads(x,h[0])==(way[j] if way else T[k]) for j,(x,T,h) in enumerate(H)): return k,at,more,plus,d,m
    return k,None,0,0,b'',b''
def main():
    programs(); K=sorted(PR[0][1]); n=PR[0][0].tx
    with mp.get_context('fork').Pool(12) as pool: S=pool.map(sign,K,chunksize=2)
    miss=['%x'%s[0] for s in S if s[1] is None]; print(len(K),'places,',sum(s[1]==-1 for s in S),'found by their own code,',sum((s[1] or 0)>=0 and s[1] is not None for s in S),'by a mention, without a sign:',miss)
    need=set('3617c20 4561f50 4563640 456e440 4568dd0 67ceb20 6921b70 6817268'.split())      # the police tick, the script machine, the police module, Lincoln: every other place belongs to one part, which asks for it itself (HAVE in start())
    def anchor(d,m):      # four fixed bytes in a row that are rare: the search looks for these first
        c=[(n.count(d[i:i+4]) if len(set(d[i:i+4]))>1 else 1<<30,i) for i in range(len(d)-3) if all(m[i:i+4])]; return min(c)[1]
    o=['// SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt','// Made by tools/steam/make_signs.py, do not edit. How the plugin finds its places in a program it does not know. Every sign is there exactly once in GOG and Steam May 2020, June 2020 and October 2026 and leads to the place known there.',
       '// at -1: the place lies `off` bytes behind the beginning of the piece. Otherwise the piece mentions it: at `at` stands the distance to it, counted from `off` bytes further on, plus `plus`. must & 1: nothing works without it. must & 2: the piece leads to a small function whose first instruction holds the place. key: four rare bytes. Bytes with a 0 in `fixed` may differ.',
       'typedef struct{u8 place,must,key;short at,off,plus,n;const char*code,*fixed;}Sign;','static const Sign signs[]={']
    for k,at,off,plus,d,m in S:
        if at is None: continue
        o.append('    {P_%x,%d,%d,%d,%d,%d,%d,"%s","%s"},'%(k,('%x'%k in need)+2*(k in THROUGH),anchor(d,m),at,off,plus,len(d),''.join('\\x%02x'%c for c in d),''.join('01'[c] for c in m)))
    o.append('};'); (W/'mods/police-plugin/src/signs.h').write_text('\n'.join(o)+'\n'); print('must:',len(need),'signs.h',sum(map(len,o)),'characters, longest piece',max(len(s[4]) for s in S))
if __name__=='__main__': main()

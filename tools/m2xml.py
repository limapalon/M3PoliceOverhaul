# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Read and write the binary XML resources in Mafia II v19 SDS archives (GUI screens and layouts).
Node: name, val (pool offset or 0), attrs [(name,val)], kids. Unknown pool bytes are kept as they are."""
import struct,re
class Node:
    __slots__=('name','val','attrs','kids')
    def __init__(s,name,val,attrs,kids): s.name,s.val,s.attrs,s.kids=name,val,attrs,kids
class Doc:
    def __init__(s,d):
        p=0; l=struct.unpack_from('<I',d,p)[0]; p+=4+l+1; l=struct.unpack_from('<I',d,p)[0]; s.name=d[p+4:p+4+l].decode(); p+=4+l
        assert d[p]==0 and d[p+1]==4,(s.name,d[p:p+2]); s.head=d[:p+2]; n,z=struct.unpack_from('<II',d,p+2); p+=10
        s.pool=bytearray(d[p:p+z]); p+=z; R=[]
        def u():
            nonlocal p; v=struct.unpack_from('<I',d,p)[0]; p+=4; return v
        for i in range(n):
            a,b,k=u(),u(),u(); assert k==i; c=[u() for _ in range(u())]; t=[(u(),u()) for _ in range(u())]; R.append((a,b,c,t))
        s.tail=d[p:]; s.order=[]
        def mk(i): a,b,c,t=R[i]; return Node(a,b,t,[mk(x) for x in c])
        s.root=mk(0); s.count=n
    def text(s,o): return s.pool[o+8:s.pool.index(0,o+8)].decode('cp1250','replace')
    def typ(s,o): return struct.unpack_from('<I',s.pool,o)[0]
    def add(s,t,typ=4):
        if typ!=4 and len(s.pool)%4: k=4-len(s.pool)%4; s.pool+=bytes([k]+[0]*(k-1))
        o=len(s.pool); s.pool+=struct.pack('<II',typ,0)+t.encode('cp1250')+b'\0'; return o
    def pack(s):
        L=[]
        def walk(n): i=len(L); L.append(n); ids=[walk(k) for k in n.kids]; idx[id(n)]=(i,ids); return i
        # ids are handed out breadth first below, as the game's own files do
        idx={}; q=[s.root]; L=[]; 
        def num(n):
            for k in n.kids: idx[id(k)]=len(L); L.append(k)
            for k in n.kids: num(k)
        L.append(s.root); idx[id(s.root)]=0; num(s.root); out=bytearray(s.head+struct.pack('<II',len(L),len(s.pool))+s.pool)
        return L,idx,out,s
    def bytes(s,order='bfs'):
        L=[]; idx={}
        if order=='dfs':
            def go(n): idx[id(n)]=len(L); L.append(n); [go(k) for k in n.kids]
            go(s.root)
        else: L,idx,_,_=s.pack()
        out=bytearray(s.head+struct.pack('<II',len(L),len(s.pool))+s.pool)
        for i,n in enumerate(L):
            out+=struct.pack('<IIII',n.name,n.val,i,len(n.kids))+b''.join(struct.pack('<I',idx[id(k)]) for k in n.kids)+struct.pack('<I',len(n.attrs))+b''.join(struct.pack('<II',*a) for a in n.attrs)
        return bytes(out+s.tail)
    def dump(s,n=None,d=0,maxd=99):
        n=n or s.root; v=s.text(n.val) if n.val else ''; print('  '*d+s.text(n.name)+''.join(f' {s.text(a)}={s.text(b)}' for a,b in n.attrs)+(f' = {v!r}(t{s.typ(n.val)})' if v else ''))
        if d<maxd: [s.dump(k,d+1,maxd) for k in n.kids]

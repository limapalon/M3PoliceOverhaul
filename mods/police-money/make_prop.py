#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""The folded banknote as a thing that can be held anywhere (Mafia III has it only inside a few mission archives). Takes Hangar 13's blueprint sc_anim_banknote_folded_bv01, gives its objects numbers of their own and adds the "prop" component of the notebook, renamed to money_folded, without a grip pose.
make(blueprint bytes, notebook attachment bytes) -> (file name hash, bytes)"""
import sys,struct,pathlib; W=pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0,str(W/'tools')); import genr,speech
MONEY=('sc_anim_banknote_folded','money_folded',0x1475bc75a2508122); PEN=('sc_anim_pen','pen',0x1475bc75a2510144)      # model, name of the thing, own number of its component
SHIFT=0x0000700000000000; PROP=0xf3a23825
q=lambda x:struct.pack('<Q',x); hx=lambda s:int(s,16)
def defs(ts):
    """tokens -> {type: tokens of its definition}, tokens without definitions"""
    D,rest,i={},[],0
    while i<len(ts):
        if ts[i][0]==0:
            j=i
            while ts[j][0]!=1: j+=1
            D[ts[i][1]]=ts[i:j+1]; i=j+1
        else: rest.append(ts[i]); i+=1
    return D,rest
def used(t): return t[2] if t[0]==2 else t[1] if t[0]==4 else None
def members(d): return [struct.unpack('<I',t[2])[0] for t in d if t[0]==4]
def groups(ts):
    """{type: its definition and the ones right behind it that nobody uses (every class brings a second one along)}: they stand together in front of the first use"""
    D,_=defs(ts); use={used(t) for t in ts}|{m for k,d in D.items() if any(t[0]==2 and t[2]==k for t in ts) for m in members(d)}; G={}; last=None; i=0; run=False
    while i<len(ts):
        if ts[i][0]==0:
            k=ts[i][1]; j=i
            while ts[j][0]!=1: j+=1
            if k in use or not run: last=k; G[k]=list(ts[i:j+1])
            else: G[last]+=ts[i:j+1]
            i=j+1; run=True
        else: i+=1; run=False
    return G
def write_defs(rest,G):
    """as the game writes it: a definition comes before the first member DECLARED with that type, or the first object of it; the count of a list (kind 960) and the number of a reference (kind 173) need none"""
    out,done,st=[],set(),[]
    def need(k):
        if k in G and k not in done: done.add(k); out.extend(G[k])
    for t in rest:
        if t[0]==3: st.pop(); out.append(t); continue
        if st:
            top=st[-1]; kind,mem,i=top; top[2]+=1
            if kind==714 and i<len(mem): need(mem[i])
            elif i==0 and kind in(960,173) and t[0]==4: pass
            else: need(used(t))
        else: need(used(t))
        if t[0]==2:
            need(t[2]); g=G.get(t[2]); j=next(n for n,x in enumerate(g) if x[0]==1) if g else 0; st.append([g[0][3] if g else 0,members(g[:j]) if g else [],0])
        out.append(t)
    return out
def slice_of(ts,ty):
    """the list item around the component of this type: from the wrapper's begin to its end"""
    st=[]
    for i,t in enumerate(ts):
        if t[0]==2: st.append(i)
        if t[0]==2 and t[2]==ty and len(st)>=3: a=st[-3]; break
    d=0
    for j in range(a,len(ts)):
        d+=(ts[j][0]==2)-(ts[j][0]==3)
        if d==0: return a,j+1
def make(blue,note,what=MONEY):
    MODEL,THING,own=what; NAME='prop_%s_00'%MODEL; PATH='/blueprints/attachments/persistent/%s.ires'%NAME
    B,N=genr.Genr(blue),genr.Genr(note); assert B.build()==blue and N.build()==note
    toc=[struct.unpack('<Q',t[2])[0] for t in B.sections[0][1] if t[0]==4 and len(t[2])==8 and struct.unpack('<Q',t[2])[0]>>32]
    B2=blue
    for x in toc:
        assert B2.count(q(x+SHIFT))==0; B2=B2.replace(q(x),q(x+SHIFT))
    B=genr.Genr(B2); mine=own+SHIFT; assert q(mine) not in B2
    Db,tb=defs(B.sections[1][1]); Dn,tn=defs(N.sections[1][1]); a,e=slice_of(tn,PROP); comp=list(tn[a:e])
    old=next(t[1] for t in comp if t[0]==2 and t[2]==PROP); new=[]
    for t in comp:
        if t[0]==2 and t[1]==old: t=(2,mine,t[2])
        elif t[0]==4:
            v=t[2].replace(q(old),q(mine))
            for was,now in((q(speech.f64('notepad')),q(speech.f64(THING))),(q(speech.f64('SC_Notepad_O')),bytes(8)),(q(hx('a2f5e0b6ab6e00d5')),q(speech.f64(PATH)))): v=now if v==was else v
            t=(4,t[1],v)
        new.append(t)
    changed=sum(x!=y for x,y in zip(comp,new)); assert changed==6,changed
    # handedness 2 (left) of the notebook -> 0 (either), as Hangar 13's own banknote has it
    k=[i for i,t in enumerate(new) if t[0]==2 and t[2]==PROP][0]; hand=k+10; assert new[hand][2]==struct.pack('<I',2),new[k:k+16]; new[hand]=(4,new[hand][1],struct.pack('<I',0))
    # into the list of components: behind the last one, count + 1
    st=[];lst=None
    for i,t in enumerate(tb):
        if t[0]==2:
            st.append(i)
            if t[2]==0xcce516a9 and lst is None: lst=i
        elif t[0]==3:
            if st.pop()==lst: end=i; break
    n=struct.unpack('<I',tb[lst+1][2])[0]; assert 3<=n<=6,n; tb=tb[:lst+1]+[(4,tb[lst+1][1],struct.pack('<I',n+1))]+tb[lst+2:end]+new+tb[end:]
    # name
    names=[i for i,t in enumerate(tb) if t[0]==4 and t[2]==MODEL.encode()+b'\0']; assert len(names)==2,len(names); i=names[0]; tb[i]=(4,tb[i][1],NAME.encode()+b'\0'); assert tb[i+1][2]==q(speech.f64(MODEL)); tb[i+1]=(4,tb[i+1][1],q(speech.f64(NAME)))
    # the outermost object: every attachment is 50ef9801 { d040b1d8 }, a blueprint 9c5454df { 70de3df8 }
    assert tb[0]==(2,0,0x9c5454df) and tb[1][:1]==(2,) and tb[1][2]==0x70de3df8; tb[0]=(2,0,0x50ef9801); tb[1]=(2,tb[1][1],0xd040b1d8); D={**Dn,**Db}
    # definitions again, each group before its first use: the rule gives all 82 originals back byte for byte (check.py)
    Gd={**groups(N.sections[1][1]),**groups(B.sections[1][1])}; out=write_defs(tb,Gd)
    miss={used(t) for t in tb if used(t) is not None}-set(D); assert not miss,[hex(x) for x in miss]
    # table of contents: sorted numbers, one more
    s0=B.sections[0][1]; k=next(i for i,t in enumerate(s0) if t[0]==4 and t[2]==q(toc[0]+SHIFT)); ids=sorted([x+SHIFT for x in toc]+[mine]); c=max(i for i in range(k) if s0[i][0]==4 and s0[i][1]==0x0d125062 and len(s0[i][2])==4 and s0[i][2]==struct.pack('<I',len(toc))); assert all(s0[k+i][2]==q(x+SHIFT) for i,x in enumerate(toc))
    B.sections[0]=(B.sections[0][0],s0[:c]+[(4,s0[c][1],struct.pack('<I',len(ids)))]+s0[c+1:k]+[(4,s0[k][1],q(x)) for x in ids]+s0[k+len(toc):]); B.sections[1]=(B.sections[1][0],out); B.genr=N.genr
    # header: list of classes, their versions
    h=B.head; n=struct.unpack_from('<I',h,24)[0]; ty=[h[28+4*i:32+4*i] for i in range(n)]; ve=[h[28+4*n+2*i:30+4*n+2*i] for i in range(n)]; ty[ty.index(bytes.fromhex('df54549c'))]=bytes.fromhex('0198ef50'); ty.insert(n-1,struct.pack('<I',PROP)); ve.insert(n-1,b'\1\0'); mem=struct.unpack_from('<I',h,12)[0]+160
    B.head=h[:12]+struct.pack('<I',mem)+h[16:24]+struct.pack('<I',n+1)+b''.join(ty)+b''.join(ve); return speech.f64(PATH),B.build()

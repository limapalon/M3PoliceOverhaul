#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Puts two mods that replace the same .sds file into one file.

  python merge.py ORIGINAL.sds OTHER-MOD.sds POLICE-OVERHAUL.sds RESULT.sds [--ours | --theirs]
  python merge.py --list ORIGINAL.sds MOD.sds          shows what a mod changes in a file

ORIGINAL is the file of the unmodded game, of the same edition (GOG or Steam) that both mods were made for.
An .sds file is a box of entries. An entry that only one mod changes is taken from that mod. If both change the same entry, the two are laid beside the original: changes in different places of it are both kept.
What both change in the same place is a conflict: it is named and NO file is written, unless --ours (Police Overhaul wins there) or --theirs (the other mod wins there) says who is right. The three files are only read."""
import sys,re,struct,pathlib,difflib
H=pathlib.Path(__file__).resolve().parent; sys.path.insert(0,str(H)); import sds20,sds20_patch,sds20_add,m2xml
def load(p):
    """every entry with a name that is the same in all versions of the file"""
    A=sds20.Archive(pathlib.Path(p)); o={}; n={}; A.pos=0; whole=A.read(A.size); A=sds20.Archive(pathlib.Path(p))
    for t,v,fh,size,rd in A.resources():
        pos=A.pos; d=rd(size); m=re.search(rb'/config/[A-Za-z0-9_/.]+',d[:200]) if t=='XML' else None; k=(t,'%016x'%fh,m[0].decode() if m else ''); n[k]=n.get(k,0)+1; o[k+(n[k],)]=(pos,d,struct.unpack_from('<4I',whole,pos-20),v,fh)      # where, what, the memory it asks for (head of the entry), version, name
    return o
label=lambda k: '%s %s'%(k[0],k[2].replace('/config/','') or 'entry '+k[1])+(' no. %d'%k[3] if k[3]>1 else '')
def tree(d):
    D=m2xml.Doc(d); o=[]
    def w(x,q): o.append((q,D.text(x.name),tuple((D.text(i),D.text(j)) for i,j in x.attrs),(D.text(x.val),D.typ(x.val)) if x.val else None)); [w(c,q+1) for c in x.kids]
    w(D.root,0); return D,o
def build(D,L):
    """a list of lines back into the document (new texts are added to its pool)"""
    P={}
    def a(t,ty=4):
        if (t,ty) not in P: P[(t,ty)]=D.add(t,ty)
        return P[(t,ty)]
    st=[]; root=None
    for q,n,at,v in L:
        x=m2xml.Node(a(n),a(*v) if v else 0,[(a(i),a(j)) for i,j in at],[])
        if q==0: root=x
        else: st[q-1].kids.append(x)
        st[q:]=[x]
    D.root=root
def three(o,x,y,win):
    """original, theirs, ours -> merged list and the conflicts (diff3 on lines or numbers)"""
    def ch(b): return [(i1,i2,b[j1:j2]) for op,i1,i2,j1,j2 in difflib.SequenceMatcher(None,o,b,autojunk=False).get_opcodes() if op!='equal']
    X,Y=ch(x),ch(y); bad=[]; keep=list(X)
    for c in Y:
        hit=[t for t in keep if t in X and (c[0]<t[1] and t[0]<c[1] or c[0]==t[0] and (c[0]==c[1] or t[0]==t[1]))]
        if not hit: keep.append(c); continue
        if len(hit)==1 and hit[0]==c: continue      # both did the same
        bad.append((o[c[0]:c[1]],[t[2] for t in hit],c[2]))
        if win=='ours': keep=[t for t in keep if t not in hit]+[c]
    r=list(o)
    for i1,i2,new in sorted(keep,key=lambda c:(c[0],c[1]),reverse=True): r[i1:i2]=new
    return r,bad
def merge(t,o,x,y,win):
    if t=='XML':
        try: (_,O),(DX,A),(_,B)=tree(o),tree(x),tree(y); L,bad=three(O,A,B,win); build(DX,L); D2=DX.bytes(next(k for k in('bfs','dfs') if m2xml.Doc(x).bytes(k)==x)); assert tree(D2)[1]==L; return D2,bad
        except (AssertionError,StopIteration,ValueError): return None,['this entry cannot be taken apart']
    if len(o)==len(x)==len(y):
        r=bytearray(x); bad=[]; i=0
        while i<len(o):      # numbers of four bytes
            a,b,c=o[i:i+4],x[i:i+4],y[i:i+4]
            if c!=a and b!=c:
                if b==a or win=='ours': r[i:i+4]=c
                if b!=a: bad.append('at %x: original %s, theirs %s, ours %s'%(i,a.hex(),b.hex(),c.hex()))
            i+=4
        return bytes(r),bad
    return None,['both changed the size of this entry']
def main(a):
    win='ours' if '--ours' in a else 'theirs' if '--theirs' in a else None; f=[x for x in a if not x.startswith('--')]
    if '--list' in a and len(f)==2:
        O,X=load(f[0]),load(f[1]); [print(label(k),'new' if k not in O else 'changed') for k in X if k not in O or O[k][1]!=X[k][1]]; [print(label(k),'taken out') for k in O if k not in X]; return 0
    if len(f)!=4: print(__doc__); return 2
    if pathlib.Path(f[3]).exists(): print('The result file is there already, nothing was written:',f[3]); return 1
    O,X,Y=(load(p) for p in f[:3]); new={}; stop=0; n=[0,0,0]; odd=[k for k in Y if k in X and k in O and X[k][1]==Y[k][1]!=O[k][1]]
    if odd and not win: print('In %d entries both mods are the same but the original is not, for example %s. ORIGINAL is probably from another edition of the game (GOG and Steam differ). Nothing was written.'%(len(odd),label(odd[0]))); return 1
    far=sum(1 for k in O if k in X and X[k][1]!=O[k][1])
    if not set(O)<=set(Y) or far>len(O)*.6: print('These files do not belong together: is ORIGINAL from the same edition of the game?'); return 1
    fresh=[]; behind=None      # entries that only ours has (the banknote and the pen): added at the same place in the row
    for k in Y:
        o,x,y=O.get(k),X.get(k),Y[k]
        if not o and not x: fresh.append((k[0],y[3],y[4],y[1],y[2],behind)); n[1]+=1; continue
        if x: behind=y[4]
        if o and y[1]==o[1]: n[0]+=bool(x and x[1]!=o[1]); continue
        if not x: print('CONFLICT',label(k),': the other mod has taken this entry out'); stop+=1; continue
        if not o or x[1]==o[1]: new[x[0]]=y[1]; n[1]+=1; continue
        if x[1]==y[1]: continue
        d,bad=merge(k[0],o[1],x[1],y[1],win)
        if d is None:
            d=y[1] if win=='ours' else x[1]
        if bad: print('CONFLICT' if not win else 'both changed, %s taken:'%win,label(k)); [print('    ',str(b)[:300]) for b in bad[:12]]; stop+=not win
        if d!=x[1]: new[x[0]]=d
        n[2]+=1
    print('entries: %d only in the other mod, %d only in ours, %d in both'%tuple(n))
    if stop: print('%d conflicts, nothing was written. Decide with --ours or --theirs, or merge these entries by hand (MERGING.txt).'%stop); return 1
    need={y[1]:y[2] for y in Y.values()}; need.update({x[1]:x[2] for x in X.values()})
    def memory(b0,old,d):      # an entry taken as it is brings its own numbers; one put together keeps its size, so the old ones hold
        if d in need: return need[d]
        if len(d)==len(old): return b0
        raise ValueError('memory of a merged entry is not known')
    T=pathlib.Path(f[3]); half=T.with_name(T.name+'.half') if fresh else T; sds20_patch.replace(pathlib.Path(f[1]),half,new,memory)
    if fresh: sds20_add.add(half,T,fresh); half.unlink()
    R=load(T); assert len(R)==len(X)+len(fresh) and all(R[k][1]==new.get(X[k][0],X[k][1]) for k in X) and all(R[k][1]==Y[k][1] for k in Y if k not in O and k not in X); print('written and checked:',f[3]); return 0
if __name__=='__main__': sys.exit(main(sys.argv[1:]))

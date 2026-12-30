#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Put NEW resources into an SDS v20 archive. add(src, dst, [(type name, version, name hash, data, budgets of 4, hash of the resource it goes behind)]).
Everything old stays byte for byte; count at 64, the sums of the budgets at 28..40 and the header's own check number at 68 follow. The result is read back."""
import struct,zlib,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent)); import sds20
from sds20_patch import fnv
def add(src,dst,new):
    A=sds20.Archive(src); raw=open(src,'rb').read(); A.pos=0; data=A.read(A.size); num={v:k for k,v in A.types.items()}; out=bytearray(); p=0; have=set(); at={}; n=0; grow=[0]*4
    if fnv(raw[16:68])!=struct.unpack_from('<I',raw,68)[0]: raise ValueError('archive header not as expected')
    for t,v,fh,d,b,behind in new: at.setdefault(behind,[]).append((t,v,fh,d,b))
    for _ in range(A.count):
        t,size,ver,fh=struct.unpack_from('<IIHQ',data,p); have.add((t,fh)); out+=data[p:p+size]; p+=size
        for t2,v2,f2,d2,b2 in at.pop(fh,[]):
            h=struct.pack('<IIHQ4I',num[t2],len(d2)+38,v2,f2,*b2); out+=h+struct.pack('<I',fnv(h))+d2; n+=1; grow=[x+y for x,y in zip(grow,b2)]
    if at or p!=len(data): raise ValueError('place not found: %s'%list(at))
    if any((num[t],f) in have for t,v,f,*_ in new): raise ValueError('already in the archive')
    bt=struct.unpack_from('<I',raw,20)[0]; f=bytearray(raw[:bt+9]); struct.pack_into('<I',f,64,A.count+n)
    for i in range(4): struct.pack_into('<I',f,28+4*i,struct.unpack_from('<I',f,28+4*i)[0]+grow[i])
    struct.pack_into('<I',f,68,fnv(f[16:68]))
    for i in range(0,len(out),65536): d=bytes(out[i:i+65536]); z=zlib.compress(d,9); f+=struct.pack('<IB',len(z)+32,1)+struct.pack('<II',len(d),32)+bytes.fromhex('0000010001000f08')+struct.pack('<I',len(z))+bytes(12)+z
    f+=bytes(5); last=max(b[2]+b[3] for b in A.blocks)+5
    if raw[last:]: raise ValueError('data after the blocks')
    pathlib.Path(dst).write_bytes(f); B=sds20.Archive(dst); B.pos=0
    if B.read(B.size)!=out: raise ValueError('read-back differs')
    return A.count,sum(1 for _ in B.resources())

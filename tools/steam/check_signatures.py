#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""The plugin only touches a place whose bytes it knows. Which of these signatures read differently in the Steam program? usage: check_signatures.py <policeoverhaul.c>"""
import sys; from map_addresses import *
def raw(x,a,n):
    fh=open(x.p,'rb')
    for nm,vs,va,rs,ro in x.sec:
        if va<=a<va+rs: fh.seek(ro+a-va); return fh.read(n)
    return b'\0'*n
q=lambda x,a: struct.unpack('<Q',raw(x,a,8))[0]
def load():
    J=json.load(open(W/MAP)); M={int(a,16):int(b,16) for a,b in {**J['code'],**{k:v for k,v in J['data'].items() if v}}.items() if b}; M[0x5049f50]=int(J['data']['5049f38'],16)+0x18; M.setdefault(0x5049f38,0x5049f38); return M
if __name__=='__main__':
    M=load(); print('slot 5049f50: GOG holds %x, Steam %x holds %x (expected %x)'%(q(g,0x5049f50)-B,M[0x5049f50],q(t,M[0x5049f50])-B,M[0x322ca10]))
    src=open(sys.argv[1]).read(); code_='\n'.join(re.sub(r'//.*','',l) for l in src.split('\n')); D={'TICK':0x3617c20,'PCALL':0x4561f50,'PCALL2':0x4563640,'SETTEXT':0x71ca40}; n=0; U=set()
    for fn in re.split(r'\n(?=static |void |int |u64 |BOOL )',code_):
        arr={}
        for a in re.finditer(r'(\w+)\[\d*\]=\{([^{}]*)\}',fn):
            try: arr[a[1]]=bytes(int(x.strip(),0)&255 for x in a[2].split(',') if x.strip())
            except ValueError: pass
        for m in re.finditer(r'same\((?:m|\(const u8\*\)BASE)\+(0x[0-9a-f]+|[A-Z0-9]+)u?,(\w+),|patch\(m,(0x[0-9a-f]+)u?,(\w+),',fn):
            ad=m[1] or m[3]; nm=m[2] or m[4]; ad=int(ad,16) if ad.startswith('0x') else D.get(ad)
            if ad is None or nm not in arr: print('??',m[0][:70]); continue
            b=arr[nm]; n+=1; U.add(ad); A1=raw(g,ad,len(b)); B1=raw(t,M[ad],len(b)) if ad in M else b''
            if A1!=b: print('GOG itself differs',m[0],A1.hex(),b.hex())
            if B1!=b: print('%x %s: %d of %d bytes differ: ours %s | Steam %s'%(ad,nm,sum(x!=y for x,y in zip(B1,b)),len(b),b.hex(),B1.hex()))
    print(n,'signatures compared')

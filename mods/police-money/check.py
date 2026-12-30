#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Does the rule for the type definitions give the game's own files back? All attachments and blueprints of ingame.sds."""
import sys,pathlib; W=pathlib.Path(__file__).resolve().parents[2]; sys.path[:0]=[str(W/'tools'),str(pathlib.Path(__file__).parent)]; import sds20,genr,make_prop as M
ok=n=0; bad=[]
for t,v,fh,size,rd in sds20.Archive(W/'clean/ingame.sds').resources():
    if t!='Generic' or size>60000: continue
    d=rd(size)
    if d[:4].hex()!='5ce7d064': continue
    for h,ts in genr.Genr(d).sections:
        n+=1; r=M.write_defs(M.defs(ts)[1],M.groups(ts)); ok+=r==ts
        if r!=ts: bad.append((fh,next((i for i,(x,y) in enumerate(zip(r,ts)) if x!=y),-1),len(ts),len(r)))
print('sections given back exactly: %d of %d'%(ok,n),bad[:5])

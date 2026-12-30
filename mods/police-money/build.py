#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""Makes the folded banknote always available: and the officer's pen: ten new files in tables/ingame.sds (pictures, shapes, the holdable things "money_folded" and "pen"). usage: build.py <ingame.sds to start from> <out>
Picture and shape are Mafia III's own, out of script/owa_vito_assa_shared.sds; see make_prop.py for the third."""
import sys,os,pathlib; W=pathlib.Path(__file__).resolve().parents[2]; sys.path[:0]=[str(W/'tools'),str(pathlib.Path(__file__).parent)]; import sds20,sds20_add,make_prop,struct
def main(src,dst):
    GAME=pathlib.Path(os.environ.get('M3_GAME','/mnt/storage/GOG/Mafia III')); want={15211248089682179283:'Texture',14917386943137797227:'Generic',5557771349512603479:'Generic'}; got={}
    A=sds20.Archive(GAME/'sds_retail/script/owa_vito_assa_shared.sds'); p=0
    for i in range(A.count):
        A.pos=p; h=A.read(38); t,size,ver,fh=struct.unpack_from('<IIHQ',h)
        if fh in want and A.types[t]==want[fh]: got[fh]=(A.types[t],ver,fh,A.read(size-38),struct.unpack_from('<4I',h,18))
        p+=size
    assert len(got)==3; NOTE=6323021825268406084; note=next(rd(size) for t,v,fh,size,rd in sds20.Archive(src).resources() if fh==NOTE)
    tex,mod,blue=(got[k] for k in want); money=None; h,prop=make_prop.make(blue[3],note); b=blue[4]; new=[(*tex,8231067679357493514),(*mod,NOTE),('Generic',blue[1],h,prop,(b[0],b[1],b[2]+300,b[3]),NOTE)]
    # the officer's pen, from the DLC archive with the plain version of it: five pictures, shape, holdable thing "pen"
    P='/models/env_script_items/sc_anim_pen.ires',*('sc_anim_pen---%s.dds'%k for k in('d','n','e','g','dm')),'/blueprints/env_script_items/sc_anim_pen_bv01.ires'; import speech; h={speech.f64(x):x for x in P}; got={}; A=sds20.Archive(GAME/'dlc/598022/content500/sds/script/dlc03/quest_dlc03_sanatorium_s.sds'); p=0
    for i in range(A.count):
        A.pos=p; H=A.read(38); t,size,ver,fh=struct.unpack_from('<IIHQ',H)
        if fh in h: got[h[fh]]=(A.types[t],ver,fh,A.read(size-38),struct.unpack_from('<4I',H,18))
        p+=size
    assert len(got)==7; new+=[(*got[x],8231067679357493514) for x in P[1:6]]; new.append((*got[P[0]],NOTE)); y=got[P[6]]; k,pen=make_prop.make(y[3],note,make_prop.PEN); b=y[4]; new.append(('Generic',y[1],k,pen,(b[0],b[1],b[2]+300,b[3]),NOTE))
    print('resources before and after: %d %d'%sds20_add.add(src,dst,new))
if __name__=='__main__': main(*sys.argv[1:3])

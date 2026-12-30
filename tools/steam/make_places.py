#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
"""tools/steam/map*.json -> mods/police-plugin/src/places.h: every place of the plugin in the programs it knows."""
import json,pathlib
W=pathlib.Path(__file__).resolve().parents[2]; load=lambda f: (lambda J: {**J['code'],**J['data']})(json.load(open(W/'tools/steam'/f)))
NEW,JUNE,MAY=load('map.json'),load('map-steam-2020-06.json'),load('map-steam-2020-05.json'); K=sorted(NEW,key=lambda x:int(x,16)); assert set(NEW)==set(JUNE)==set(MAY) and all(NEW.values()) and all(JUNE.values()) and all(MAY[k]==k for k in K)
o=['// SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt',
'// Made by tools/steam/make_places.py, do not edit. The places in the programs of Mafia III: Definitive Edition, named by their GOG number: P(x).',
'// Found by tools/steam/map_addresses.py: the same instructions round it, or the same instruction of several matched functions pointing to it.',
'enum{GOG_OR_FIRST,STEAM_JUNE_2020,STEAM_2026,FOUND,EDITIONS};      // GOG and the Steam program of release day (May 2020) have everything in the same places; FOUND = any other program, filled by search()','static int edition;      // set by start()',
'static const char*const editionName[EDITIONS]={"GOG or Steam May 2020","Steam June 2020","Steam October 2026","a version that is not in the list, places found by search"};','#define P(x) (places_[P_##x][edition])',
'enum{'+','.join('P_'+k for k in K)+'};','static u32 places_[][EDITIONS]={'+','.join('{0x%s,0x%s,0x%s,0}'%(k,JUNE[k],NEW[k]) for k in K)+'};']
(W/'mods/police-plugin/src/places.h').write_text('\n'.join(o)+'\n'); print(len(K),'places in',3,'layouts')

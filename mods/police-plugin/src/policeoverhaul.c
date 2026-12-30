// SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
// Police Overhaul for Mafia III: Definitive Edition (64-bit ASI plugin, GOG and Steam). Version 1.0.
// It hangs on C_PoliceForceModule::Tick, writes down the wanted zone, and runs a script file in the game's own main script machine, in the game's own thread.
// The location of the script state (machine + 0xd0) agrees with MartinJK's Mafia3-ScriptHook (MIT licence). No code was taken from it.
#include <windows.h>
typedef unsigned char u8; typedef unsigned u32; typedef unsigned long long u64;
#include "water.h"
#include "places.h"
#include "signs.h"
static u64 gameBase=0x140000000ull;      // where the program lies: fixed in the GOG version, on Windows somewhere else at every start in the Steam version (DYNAMIC_BASE); set by start()
#define BASE gameBase
#ifdef DEV
#define VERSION "1.0 (development)"
#define LOGS 1
#else
#define VERSION "1.0"
#define LOGS 0
#endif
#define TICK P(3617c20)       // C_PoliceForceModule::Tick(this)
#define PCALL P(4561f50)      // lua_pcall: only "jmp 0x4563640"
#define PCALL2 P(4563640)
#define LOADBUF P(456e440)    // luaL_loadbuffer(L, text, length, name)
#define TOSTR P(4568dd0)      // (L, value*, 0) -> char*
#define TAG_ARMED 0x3c2cd215d902165aull   // BrandishingFirearm
#define TAG_HOMICIDE 0xa20da8d5493c2c69ull   // Homicide
#define TAG_ASSAULT 0x1beea7c7394d9df6ull   // Assault
#define TAG_LOITER 0x21952490aa5fcf1cull   // Loitering
#define MACHINE P(67ceb20)    // C_ScriptGameMachine*, state at +0xd0
void* memcpy(void* d,const void* s,size_t n){u8*p=d;const u8*q=s;while(n--)*p++=*q++;return d;}
void* memset(void* d,int c,size_t n){u8*p=d;while(n--)*p++=(u8)c;return d;}
int _fltused=0;
static WCHAR logPath[MAX_PATH+32],luaPath[MAX_PATH],dir[MAX_PATH+32]; static u32 tickThread; static volatile LONG threads[8]; static volatile LONG inScript; static int warned,pressed;
static int logAll=1;      // Log=1 in the ini; without it only the start, crashes and errors of the script are written down
static int must(const char*s,const char*w){while(*w)if(*s++!=*w++)return 0;return 1;}
static void say(const char*s){if(!logAll&&!must(s,"FAULT")&&!must(s,"SCRIPT ERROR"))return;HANDLE f=CreateFileW(logPath,FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,0,OPEN_ALWAYS,0,0);DWORD w;int n=0;if(f==INVALID_HANDLE_VALUE)return;while(s[n])++n;
    SYSTEMTIME t;GetLocalTime(&t);char h[12]={'0'+t.wHour/10,'0'+t.wHour%10,':','0'+t.wMinute/10,'0'+t.wMinute%10,':','0'+t.wSecond/10,'0'+t.wSecond%10,' '};
    WriteFile(f,h,9,&w,0);WriteFile(f,s,n,&w,0);WriteFile(f,"\r\n",2,&w,0);CloseHandle(f);}
static char*txt(char*p,const char*s){while(*s)*p++=*s++;*p=0;return p;}
static char*num(char*p,long long v){char b[24];int i=0;u64 x=v<0?-v:v;if(v<0)*p++='-';do b[i++]='0'+x%10;while(x/=10);while(i)*p++=b[--i];*p=0;return p;}
static char*hexa(char*p,u64 v){char b[17];int i=0;do b[i++]="0123456789abcdef"[v&15];while(v>>=4);while(i)*p++=b[--i];*p=0;return p;}
static int rd(u64 a,void*d,u32 n){SIZE_T g=0;return a>0x10000&&ReadProcessMemory(GetCurrentProcess(),(void*)a,d,n,&g)&&g==n;}   // never faults
static u64 q(u64 a){u64 v=0;rd(a,&v,8);return v;}
// Every thread that runs scripts through lua_pcall is noted. The plugin only runs scripts if the police tick is on the one and only such thread.
void sawPcall(void){LONG t=GetCurrentThreadId();for(int i=0;i<8;++i){LONG o=threads[i];if(o==t)return;if(!o&&!InterlockedCompareExchange(&threads[i],t,0))return;if(threads[i]==t)return;}}
static int sameThread(void){return threads[0]==(LONG)tickThread&&!threads[1];}
static int same(const u8*p,const u8*w,int n){while(n--)if(*p++!=*w++)return 0;return 1;}
// In a version of the game that is not in the list a place may be missing (0). Every part of the mod asks for its own places before it is switched on; only the few in core() are needed by all.
static int have(const u32*p){for(;*p!=1;++p)if(!*p)return 0;return 1;}
#define HAVE(...) have((const u32[]){__VA_ARGS__,1})
static int footOk;static int canDress,canLabel,canCall,canSweep,canEars,canFoes;
static int hole=-1;      // for the next patch(): see sameBut
static int sameBut(const u8*p,const u8*w,int n,int k){return same(p,w,k)&&same(p+k+4,w+k+4,n-k-4);}      // four bytes from k on are an address, different in the GOG and the Steam program
// The rules' own clock stands still while the game is paused: no police tick for more than a second = a pause (or a loading screen). Otherwise a pause of 11 s lets the script's requests run out, and the
// boats turn away.
static ULONGLONG paused,lastTick;
static ULONGLONG ticks(void){return GetTickCount64()-paused;}
static void clockStep(void){ULONGLONG t=GetTickCount64();if(lastTick&&t-lastTick>1000)paused+=t-lastTick;lastTick=t;}
static ULONGLONG deskUntil;      // the script has manned the sheriff's station in Sinclair
static ULONGLONG lullUntil,foesUntil,earsUntil,heardUntil,shoreUntil,gunsUntil;static u64 lullHeld;      // all end by themselves (10 s, 15 s, 15 s) unless the script asks again
static int throwFits;static volatile LONG throwTold;static volatile ULONGLONG throwUntil;      // ends by itself after 9 s, whatever becomes of the script
// A crash at exe+457ec44 is in the game's script compiler: it puts a table on the script stack, looks again and finds something else. So PO_tick is not compiled as text five times a second: the function is
// fetched once per loading of the script and called with numbers. The global PO_tick keeps it alive.
static u64 tickFn[2];static int haveTick;
// THE CAUSE OF THOSE CRASHES: when a script needs room the game moves the whole script stack (0x4572e40: new memory, then top +0x48, base +0x50, end +0x58, start +0x60). Writing back the ADDRESS of the top
// from before the call means that after a move the engine works on freed memory. So the plugin keeps the distance from the start instead.
static u64 topAgain(u64 L,u64 rel){return q(L+0x60)+rel;}
static u64 stackOf(u64*top){u64 L=q(q(BASE+MACHINE)+0xd0);if(!L)return 0;u64 t=q(L+0x48),base=q(L+0x50),end=q(L+0x58);if(!t||t+0x400>end||t<base){if(!warned++)say(t<base?"script stack: top below base, script not run":"script stack is short, script not run");return 0;}*top=t;return L;}
static void answer(u64 L,u64 rel,int e);
static void fetchTick(void){u64 top,L=stackOf(&top);haveTick=0;if(!L)return;inScript=1;u64 rel=top-q(L+0x60);
    int e=((int(*)(u64,const char*,u64,const char*))(BASE+LOADBUF))(L,"return PO_tick",14,"PO_tick");if(!e)e=((int(*)(u64,int,int,int))(BASE+PCALL2))(L,0,1,0);top=topAgain(L,rel);
    u64 now=*(volatile u64*)(L+0x48);int type=!e&&now>top?*(volatile int*)(now-16)&15:0;
    if(type>5&&type!=7&&type!=8){tickFn[0]=*(volatile u64*)(now-16);tickFn[1]=*(volatile u64*)(now-8);haveTick=1;}
    *(volatile u64*)(L+0x48)=top;inScript=0;char m[90],*p=txt(m,haveTick?"PO_tick fetched, called without compiling, type ":"PO_tick NOT found, type ");num(p,type);say(m);}
static void callTick(const int*v,int n){u64 top,L;if(!haveTick||!(L=stackOf(&top)))return;inScript=1;
    volatile u64*at=(volatile u64*)top;at[0]=tickFn[0];at[1]=tickFn[1];for(int i=0;i<n;++i){at+=2;at[0]=3;at[1]=0;*(volatile float*)(at+1)=(float)v[i];}
    u64 rel=top-q(L+0x60);*(volatile u64*)(L+0x48)=top+16*(n+1);int e=((int(*)(u64,int,int,int))(BASE+PCALL2))(L,n,1,0);answer(L,rel,e);}
static void run(const char*code,u32 len,const char*name){
    u64 top,L=stackOf(&top);if(!L)return;
    inScript=1;u64 rel=top-q(L+0x60);
    int e=((int(*)(u64,const char*,u64,const char*))(BASE+LOADBUF))(L,code,len,name);
    if(!e)e=((int(*)(u64,int,int,int))(BASE+PCALL2))(L,0,1,0);
    answer(L,rel,e);}
static void answer(u64 L,u64 rel,int e){u64 top=topAgain(L,rel);
    u64 now=*(volatile u64*)(L+0x48);int type=now>top?*(volatile int*)(now-16)&15:0;
    if(type==4||e){const char*s=type==4?((const char*(*)(u64,u64,u64))(BASE+TOSTR))(L,now-16,0):"(no text)";
        while(!e&&s&&*s=='['){const u8*u=(const u8*)s;ULONGLONG t=ticks();      // lines for the plugin come first: [throw 1], [lull 1], [foes 1], [ears 1], [shore 1], [guns 1]; 0 = off
            if(same(u,(const u8*)"[throw ",7)){throwUntil=throwFits&&s[7]=='1'?t+9000:0;if(throwUntil)throwTold=0;}else if(same(u,(const u8*)"[lull ",6))lullUntil=s[6]=='1'?t+10000:0;else if(same(u,(const u8*)"[foes ",6))foesUntil=s[6]=='1'?t+15000:0;else if(same(u,(const u8*)"[ears ",6))earsUntil=s[6]=='1'?t+15000:0;else if(same(u,(const u8*)"[shore ",7))shoreUntil=s[7]=='1'?t+15000:0;else if(same(u,(const u8*)"[guns ",6))gunsUntil=s[6]=='1'?t+15000:0;else if(same(u,(const u8*)"[desk ",6))deskUntil=s[6]=='1'?t+15000:0;
            else break;
            while(*s&&*s!='\n')++s;if(*s)++s;}
        static char line[4096];char*p=line;if(e)p=txt(p,"SCRIPT ERROR ");int n=0;while(s&&s[n]&&n<4000)*p++=s[n++];*p=0;if(n)say(line);}
    *(volatile u64*)(L+0x48)=topAgain(L,rel);inScript=0;}      // anew: reading the text above is a call as well (hint of the mirrors session)
static char code[262144];static u32 codeLen;static FILETIME stamp;static int loaded;
static int reload(void){       // 1 if the script file is new or changed
    WIN32_FILE_ATTRIBUTE_DATA a;if(!GetFileAttributesExW(luaPath,GetFileExInfoStandard,&a)||(a.ftLastWriteTime.dwLowDateTime==stamp.dwLowDateTime&&a.ftLastWriteTime.dwHighDateTime==stamp.dwHighDateTime))return 0;
    HANDLE f=CreateFileW(luaPath,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,0,OPEN_EXISTING,0,0);if(f==INVALID_HANDLE_VALUE)return 0;
    DWORD n=0;BOOL ok=ReadFile(f,code,sizeof code-1,&n,0);CloseHandle(f);if(!ok||!n||n>=sizeof code-1)return 0;code[n]=0;codeLen=n;stamp=a.ftLastWriteTime;return 1;}
#ifdef DEV
// DEVELOPMENT ONLY: once.lua in the script's folder is run a single time and deleted. For commands from outside (mods/mirrors/teleport.sh) without exchanging the whole script in the running game, which
// crashed it twice.
static int once(char*into,u32 room){static WCHAR at[MAX_PATH+40];int k=0;for(;dir[k];++k)at[k]=dir[k];const WCHAR*a=L"\\once.lua";while((at[k++]=*a++)){}
    HANDLE f=CreateFileW(at,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,0,OPEN_EXISTING,0,0);if(f==INVALID_HANDLE_VALUE)return 0;DWORD n=0;BOOL ok=ReadFile(f,into,room-1,&n,0);CloseHandle(f);
    if(!DeleteFileW(at)||!ok||!n||n>=room-1)return 0;into[n]=0;return (int)n;}
#endif
// Keys for the escape from an arrest: Y on a controller, as Mafia III's own counterattack (melee_defense = E_CTRL_HIT_3); on the keyboard Q, E, F or space, until the player's binding is read. Only the moment of pressing counts. user32 and XInput are looked up at run time.
static int keysNow(void){
    static SHORT(WINAPI*key)(int);static DWORD(WINAPI*pad)(DWORD,void*);static int tried;
    if(!tried){tried=1;HMODULE u=LoadLibraryA("user32.dll"),x=LoadLibraryA("xinput1_4.dll");if(!x)x=LoadLibraryA("xinput1_3.dll");if(!x)x=LoadLibraryA("xinput9_1_0.dll");if(u)key=(void*)GetProcAddress(u,"GetAsyncKeyState");if(x)pad=(void*)GetProcAddress(x,"XInputGetState");}
    int k=0;if(key&&((key('E')|key('F')|key('Q')|key(0x20))&0x8000))k=1;
    if(!k&&pad){static u32 miss;u8 st[16];if(!miss||!(--miss)){if(pad(0,st)==0){if((st[4+1]&0x80))k=1;}else miss=600;}}      // buttons at +4: Y 0x8000
    return k;}
volatile u32 zoneCount,zoneType,zoneLevel;      // filled by zoneEntry
// RAMPAGES WITH AN END. The game replaces every dead officer without limit while he sees Lincoln. Functions the game itself uses when it goes from chase to search (0x3609160, 0x3617180): what is asked for is emptied, the groups are retired
// (living officers fight on, nobody is replaced), and the game's own extra delay before the next group (+0x1a4) is kept 10 s ahead of its timers. M = zone+0x60; it belongs to the zone and is never kept for use, only compared.
static int lullFits;
static void lull(u64 b,u64 e){
#define held lullHeld
    int on=lullFits&&lullUntil&&ticks()<lullUntil;if(!on&&!held)return;int found=0;
    for(u64 p=b;p&&p<e&&p<b+64*8;p+=8){u64 z=q(p),m=0;u8 act=0;if(!z||!rd(z+0x75,&act,1)||!act||!(m=q(z+0x60)))continue;
        if(!on){if(m==held)*(float*)(m+0x1a4)=0;continue;}
        if(!held){((void(*)(u64))(BASE+P(3607110)))(m);((void(*)(u64))(BASE+P(3616950)))(m+0x50);((void(*)(u64))(BASE+P(3616ac0)))(m+8);*(u32*)(m+8)=*(u32*)(m+0xc)=*(u32*)(m+0x50)=*(u32*)(m+0x54)=0;held=m;say("no new police for now");}
        if(m==held){float a=*(float*)(m+0x54),c=*(float*)(m+0xc),t=a>c?a:c;if(!(t>=0&&t<100000))t=0;*(float*)(m+0x1a4)=t+10;found=1;}}      // a new zone (new crime elsewhere) gets its police as usual
    if(!on||!found){if(!on)say("police may send new officers again");held=on?held:0;if(on&&!found)held=0,lullUntil=0;}}
#undef held
// POLICE BOATS. The game sends them only while Lincoln sits in a boat: 0x3618fb0(boat manager = zone+0x60 -> +0x138, seconds, what Lincoln does; 2 = in a boat), called from one place, a jump at 0x361a174. That jump leads here first.
// 1. From level 3, when the script allows it ("[shore 1]"), water within SHORE metres counts like a boat, on foot, swimming or in a car, and for 15 s after he has left it. Cars get the same number separately and stay as they are.
// 2. During a lull no boat is sent or replaced: the timer of the next group (+0x10) is held, orders that wait (state 0) or are being cleared away (state 4, +0x60 = "again") are ended. Boats already there fight on. Afterwards the groups (+0x0c) begin anew, as when he boards a boat.
#define SHORE 40
static int waterNear(float x,float y,float z){       // the water lies at height 0; distance to the nearest edge of a cell with water
    float fx=x-WATER_X,fy=y-WATER_Y;int n=SHORE/WATER_CELL+1;if(!(fx>-1000&&fx<20000&&fy>-1000&&fy<20000&&z>-100&&z<1000))return 0;int cx=(int)(fx/WATER_CELL+100)-100,cy=(int)(fy/WATER_CELL+100)-100;
    for(int j=cy-n;j<=cy+n;++j)for(int i=cx-n;i<=cx+n;++i){if(i<0||j<0||i>=WATER_W||j>=WATER_H||!(water[j*WATER_ROW+(i>>3)]>>(i&7)&1))continue;
        float a=(float)(i*WATER_CELL)-fx,b=(float)(j*WATER_CELL)-fy,dx=a>0?a:a+WATER_CELL<0?a+WATER_CELL:0,dy=b>0?b:b+WATER_CELL<0?b+WATER_CELL:0;if(dx*dx+dy*dy+z*z<=(float)(SHORE*SHORE))return 1;}
    return 0;}
static int lincolnAt(float*at){u64 g=q(q(BASE+P(6817268))+8),f=g?q(q(g)+0x70):0;if(!f)return 0;u64 p=((u64(*)(u64))f)(g);if(!p||!(p=q(p+0x318))||!(p=q(p+0x298)))return 0;return rd(p,at,12);}      // as in the game's own function 0x33caaf0
// 3. At the shore two boats at a time are enough. The game's table has three to five, replaces every one that is sunk, and sends a whole new set when he comes back to the water while the old ones are still leaving, so it
// felt like boat spam. Every boat on the water counts, also one that leaves or sinks (states 1 to 4); while there are two the timer of the next group is held, and orders beyond that are ended before they get a boat. When he
// sits in a boat himself it is the original chase with all of them.
enum{SHORE_BOATS=2};
static int fewBoats(u64 m){int n=0,want=0;u64 b=*(u64*)(m+0x38),e=*(u64*)(m+0x40);if(!b||e<b||e-b>64*8)return 0;
    for(u64 k=b;k<e;k+=8){u64 o=*(u64*)k;if(!o)continue;u32 s=*(u32*)(o+0x5c);if(s>=1&&s<=4&&++n>SHORE_BOATS&&s==4)*(u8*)(o+0x60)=0;}
    for(u64 k=b;k<e;k+=8){u64 o=*(u64*)k;if(!o||*(u32*)(o+0x5c))continue;if(n+want<SHORE_BOATS)++want;else *(u32*)(o+0x5c)=5;}return n+want;}
void boats(u64 m,float dt,int state){static ULONGLONG wet;static u64 whose,quiet;static int shore;ULONGLONG t=ticks();int byWater=0;
    if(state!=2&&t<shoreUntil&&*(u32*)(m+8)>=2){float at[3];if(lincolnAt(at)&&waterNear(at[0],at[1],at[2])){wet=t;whose=m;}if(whose==m&&wet&&t-wet<15000){state=2;byWater=1;}}
    if(byWater&&!shore){shore=1;say("police boats: Lincoln is near the water");}else if(shore&&t-wet>=15000){shore=0;say("police boats: the water no longer counts");}      // in a boat the game's own state changes from frame to frame and floods the log: only the 15 s decide
    if(lullUntil&&t<lullUntil&&lullHeld==m-0x138){if(quiet!=m){quiet=m;say("no new police boats for now");}*(float*)(m+0x10)=-1;
        u64 b=*(u64*)(m+0x38),e=*(u64*)(m+0x40);if(b&&e>=b&&e-b<=64*8)for(;b<e;b+=8){u64 o=*(u64*)b;if(!o)continue;u32 s=*(u32*)(o+0x5c);if(s==0)*(u32*)(o+0x5c)=5;else if(s==4)*(u8*)(o+0x60)=0;}}
    else if(quiet==m){*(u32*)(m+0xc)=0;*(u32*)(m+0x10)=0;quiet=0;say("police boats may come again");}
    else if(byWater&&fewBoats(m)>=SHORE_BOATS)*(float*)(m+0x10)=-1;
    ((void(*)(u64,float,int))(BASE+P(3618fb0)))(m,dt,state);if(byWater)fewBoats(m);}
static int jump(u8*at,u8*to);
static void boating(u8*m,u8*stub){static const u8 a[]={0xe9,0x37,0xee,0xff,0xff},b[]={0x40,0x56,0x48,0x83,0xec,0x50,0x80,0x79,0x2d,0x00},c[]={0x41,0x83,0xf8,0x02},d[]={0x48,0x8b,0x88,0x98,0x02,0,0};
    if(!same(m+P(361a174),a,sizeof a)||!same(m+P(3618fb0),b,sizeof b)||!same(m+P(3618feb),c,sizeof c)||!same(m+P(33caaf7),d,sizeof d)||!jump(m+P(361a174),stub)){say("police boats: code not recognised, left alone");return;}say("police boats can come to the shore");}
// SHOTS OUT OF POLICE CARS AND BOATS, not before level 4, as in GTA. The game's table for police passengers (dt_caraction_police_force) knows no wanted level. Our copy of it (made by police.py) marks the
// entry "shoot" with the probability 100.25 instead of 100. Whenever the game compares its dice with an entry (class C_BattleSwitch_CarAction::C_BattleCase_CarAction, table 0x5049f38, slot 3 = 0x322ca10;
// dice at state+8, range at +0x0c..+0x10), a marked one is set to shoot (1) or idle (0) at +0x24. Only allowed while the script says so ("[guns 1]"). Drivers never shoot, as in the original. Without this
// plugin the table behaves as the original one.
#define MARK 100.25f
static volatile LONG gunsAsked;
int carDice(u64 c,u64 state){if(*(float*)(c+8)==MARK){volatile u32*a=(volatile u32*)(c+0x24);if(*a<=1){u32 w=gunsUntil&&ticks()<gunsUntil;if(*a!=w)*a=w;InterlockedIncrement(&gunsAsked);}}
    float x=*(float*)(state+8);return x>=*(float*)(c+0xc)&&x<=*(float*)(c+0x10);}
static void guns(void){static int was;static LONG told;int on=gunsUntil&&ticks()<gunsUntil;if(on!=was){was=on;told=gunsAsked;say(on?"police may shoot out of cars and boats":"no shots out of police cars and boats");}
    else if(told>=0&&gunsAsked!=told){told=-1;say(on?"a passenger was asked: may shoot":"a passenger was asked: holds his fire");}}
static void passengers(u8*m){static const u8 a[]={0xf3,0x0f,0x10,0x42,0x08,0x32,0xc0,0x0f,0x2f,0x41,0x0c,0x72,0x0f,0x0f,0x2f,0x41,0x10,0x0f,0xb6,0xc0,0xba,0x01,0,0,0,0x0f,0x46,0xc2,0xc3},b[]={0xc7,0x47,0x24,0x01,0,0,0};u64*slot=(u64*)(m+P(5049f50));DWORD o,x;
    if(!same(m+P(322ca10),a,sizeof a)||!same(m+P(3234235),b,sizeof b)||*slot!=BASE+P(322ca10)||!VirtualProtect(slot,8,PAGE_READWRITE,&o)){say("shots out of cars: code not recognised, left alone");return;}*slot=(u64)carDice;VirtualProtect(slot,8,o,&x);say("passengers of police cars listen to the wanted level");}
// SHOTS OF FRIENDS don't count unless the player joins in. For every shot a witness hears the game asks: was it Lincoln (0x3115d3b, byte +0x200)? If not: was it a friend of his (AI type 1) and is the witness
// a policeman? Then it is booked as Lincoln's own street shooting. That second way is only open while Lincoln has fired himself within the last 30 s (heard by anybody).
// SHOTS OF GANGSTERS: a shoot-out in a compound is heard whoever fires. While the witness rule is on (3 gangsters near, not wanted) their shots (AI type 2) are booked like Lincoln's, whoever hears them; so
// the first shot fired AT him can bring the police.
volatile u32 ownShot,friendsCount,gangsCount,gangShot,gangFired;u64 goFriend,goShot,goNone;extern void friendEntry(void);
__asm__(".globl friendEntry\nfriendEntry:\n test %cl,%cl\n jne 1f\n cmpl $2,0x194(%rbx)\n je 3f\n cmpl $0,friendsCount(%rip)\n je 2f\n cmpl $1,0x194(%rbx)\n jne 2f\n jmp *goFriend(%rip)\n1: movl $1,ownShot(%rip)\n jmp *goShot(%rip)\n2: jmp *goNone(%rip)\n3: movl $1,gangFired(%rip)\n cmpl $0,gangsCount(%rip)\n je 2b\n cmpl $0,gangShot(%rip)\n jne 4f\n movl $1,gangShot(%rip)\n4:\n jmp *goShot(%rip)\n");
void joins(void){static ULONGLONG last;static int said;ULONGLONG t=ticks();if(ownShot){ownShot=0;last=t;}u32 on=last&&t-last<30000;if(on!=friendsCount){friendsCount=on;if(said<20){++said;say(on?"Lincoln fires: shots of his friends count as well":"shots of Lincoln's friends do not count");}}}
static void friends(u8*m,u8*stub){static const u8 w[]={0x84,0xc9,0x75,0x16,0x83,0xbb,0x94,0x01,0,0,0x01,0x75,0x53,0x48,0x8b,0x45,0xf8};goFriend=BASE+P(3115d48);goShot=BASE+P(3115d55);goNone=BASE+P(3115d9b);
    if(!same(m+P(3115d3b),w,sizeof w)||!jump(m+P(3115d3b),stub)){say("shots of friends: code not recognised, left alone");return;}say("shots of Lincoln's friends only count when he fires himself");}
// POLICE AGAINST GANGSTERS. The game's table says they are friends (+10): no officer ever takes a gangster for an enemy, and they cannot hurt each other. Setter 0x7a0fb0(table, side A, type A, side B, type B, value), "A looks at B"; police = 2 / 4, enemies = 1 / 2.
static int foesFit;
static void foes(void){static int now;int on=foesFit&&foesUntil&&ticks()<foesUntil;if(on==now)return;now=on;void(*set)(u64,int,int,int,int,float)=(void*)(BASE+P(7a0fb0));float v=on?-10.f:10.f;
    set(BASE+P(68d3658),2,4,1,2,v);set(BASE+P(68d3658),1,2,2,4,v);say(on?"police and gangsters are enemies":"police and gangsters leave each other alone again");}
// WITNESSES WHO ONLY HEAR. Lincoln's shots reach civilians up to 80 m away (silenced: 8 m), through walls, and count. Then the game looks for ONE of them who calls the police, and he has to be within 38 m AND in sight of Lincoln (0x360d900); nobody = the report is thrown away.
// So an attack on a walled compound never brought police. While the script asks for it, the last of the eight searches for a caller ("police" in /config/game/squealer_data) needs no line of sight and reaches 50 m. Data only; the searches before it, for people who see him, still come first.
// The game reads that list again now and then, even in the middle of a fight, so it is looked at once a second. For the log: how many heard the last shot (offence 7, records at [0x68f22f0]+0xc8, 0x58 bytes
// each, witnesses of 0x1c bytes, +0x14 = policeman).
// Places where witnesses do not count at all, like the sports bar: when Lincoln enters one the game sets a mark (police module +0x250, listener 0x361c7e0), and then only crimes seen by a policeman are looked
// at (0x360665b: cmp byte [m+0x250],0 / jne).
// The mark stays the game's own. While the rule is on, the jump behind the question leads nowhere (distance 0x20 -> 0); the question is only asked in the police tick, the same thread.
static u8*placeJump;static int sawDeath(void);static ULONGLONG diedUntil;static int lincolnAt(float*);static float earsAt[3];
// WHO COMES INTO QUESTION AS A CALLER (0x3665510): civilians in a box 33.75 m IN FRONT OF THE CAMERA, 45 m to each side, 10 m up and down. Whoever stands behind Lincoln does not exist, so five people could
// hear a shot at the sports bar and nobody would call. The four instructions read their numbers from here instead: the game's own ones, and while the rule is on a box around the camera itself, 70 m to each
// side, 20 m up and down. The same function serves gangsters who fetch help; for them it is as wide for as long.
static float*box;
static void boxRule(int on){if(!box)return;box[0]=on?0.f:33.75f;box[1]=on?70.f:45.f;box[2]=on?20.f:10.f;}
static void callers(u8*m,float*own){const struct{u32 at;u8 len,k;u8 is[5];float was;}w[4]={{P(3665607),8,0,{0xf3,0x0f,0x10,0x05},33.75f},{P(3665670),8,1,{0xf3,0x0f,0x10,0x0d},45.f},{P(3665664),9,2,{0xf3,0x44,0x0f,0x5c,0x0d},10.f},{P(3665683),9,2,{0xf3,0x44,0x0f,0x58,0x05},10.f}};DWORD o,x;
    for(int i=0;i<4;++i){u8*a=m+w[i].at;int n=w[i].len-4;long long d=(u8*)(own+w[i].k)-(a+w[i].len);if(!same(a,w[i].is,n)||*(float*)(a+w[i].len+*(int*)(a+n))!=w[i].was||d!=(int)d){say("callers: code not recognised, left alone");return;}}
    box=own;boxRule(0);for(int i=0;i<4;++i){u8*a=m+w[i].at;int n=w[i].len-4;if(VirtualProtect(a,16,PAGE_EXECUTE_READWRITE,&o)){*(int*)(a+n)=(int)((u8*)(own+w[i].k)-(a+w[i].len));VirtualProtect(a,16,o,&x);FlushInstructionCache(GetCurrentProcess(),a,16);}}
    say("callers may stand behind Lincoln");}
static void places(u8*m){static const u8 a[]={0x80,0xb9,0x50,0x02,0,0,0,0x75,0x20};DWORD o;if(same(m+P(360665b),a,sizeof a)&&VirtualProtect(m+P(3606663),1,PAGE_EXECUTE_READWRITE,&o)){placeJump=m+P(3606663);say("witnesses in compounds can count");}else say("witnesses in compounds: code not recognised, left alone");}
static void placeRule(int on){u8 w=on?0:0x20;if(!placeJump||*placeJump==w)return;*placeJump=w;FlushInstructionCache(GetCurrentProcess(),placeJump,1);if(on){u8 b=0;u64 m=q(BASE+P(6921b70));rd(m+0x250,&b,1);say(b?"witnesses did not count in this place, they do during the fight":"witnesses count everywhere during the fight");}}
// QUIET OR LOUD: police were being phoned in far too often, even for a stealth takedown nobody heard. Stealth takedowns and using the crowbar to open a door should not count within a hostile zone, only
// gunfire. So the rule now needs a shot, Lincoln's or a gangster's, that somebody heard (0x3115d3b, the place that only ever books offence 7), and lasts 60 s after the last one, longer while a caller is on
// his way. Without a shot the place is QUIET: the counter of forbidden callers is moved 1000 UP, so nobody looks for a caller, also where the game itself would. It stays quiet within 60 m of the place for
// two minutes when fewer than three gangsters are left. What a policeman sees himself is not touched by any of this.
static int quietNow;static int policeLevel(u64);static ULONGLONG callerAt;
static void ears(void){static int now,odd,set2;static ULONGLONG next,shotAt,zoneAt;static u32 most;static float zone[3];ULONGLONG t=ticks();int in=earsUntil&&t<earsUntil,quiet=0;
    if(ownShot||gangFired){gangFired=0;shotAt=t;}int on=in&&((shotAt&&t-shotAt<60000)||(now&&callerAt&&t-callerAt<2000));
    if(in&&lincolnAt(zone))zoneAt=t;if(!on){float a[3];quiet=in||(zoneAt&&t-zoneAt<120000&&!policeLevel(q(BASE+P(6921b70)))&&lincolnAt(a)&&(a[0]-zone[0])*(a[0]-zone[0])+(a[1]-zone[1])*(a[1]-zone[1])<3600.f);}
    if(quiet!=quietNow){quietNow=quiet;say(quiet?"quiet attack: nobody calls the police without a shot":on?"a shot was fired: from now on witnesses may call":"quiet attack: over");}
    if(on){u64 m=q(BASE+P(68f22f0)),a=q(m+0xc8),e=q(m+0xd0);if(a&&e-a>=8*0x58&&e-a<0x58*400){u64 w=q(a+7*0x58+0x30),z=q(a+7*0x58+0x38);u32 all=z>w&&z-w<0x1c*200?(u32)((z-w)/0x1c):0,cops=0;
        if(all>most){most=all;for(u32 k=0;k<all;++k){u8 c=0;rd(w+0x1c*k+0x14,&c,1);cops+=c!=0;}char b[120],*c=txt(b,"a shot was heard by ");c=num(c,all);c=txt(c,", policemen among them ");num(c,cops);say(b);}}}
    if(on){heardUntil=t+90000;lincolnAt(earsAt);if(sawDeath())diedUntil=t+90000;}
    // Forbidden callers: scripts raise a counter (police module +0x160; free play: "Lincoln enters a safehouse"), and above 0 the game does not even look for a caller. It is also up in a compound full of
    // enemies, gun in hand. While this rule is on the counter is moved 1000 down, afterwards back: the game's own plus and minus still add up. A counter the game has set anew meanwhile is left alone.
    placeRule(on);boxRule(on);if(gangsCount!=(u32)on){gangsCount=on;gangShot=0;}if(gangShot==1){gangShot=2;say("a gangster's shot was heard, it counts for the witnesses");}
    {u64 m=q(BASE+P(6921b70));int c=0;if(m&&rd(m+0x160,&c,4)){int have=c<-800&&c>-1200?-1000:c>800&&c<1200?1000:0,own=c-have,is=own;if(own>-100&&own<100){if(on)is=own>0||have==-1000?own-1000:own;else if(quiet)is=own+1000;}
        if(is!=c){*(int*)(m+0x160)=is;if(on&&have!=-1000&&own>0)say("calling the police was forbidden here, allowed during the fight");}}}
    if(on==now&&(!on||t<next))return;next=t+1000;if(on!=now){odd=set2=0;most=0;}int first=on!=now;now=on;
    u64 l=q(q(BASE+P(6925748))+8),b=q(l),e=q(l+8),set=0;for(u64 a=b;a&&a<e&&a<b+8*16;a+=8){u64 p=q(a);if(q(p)!=0x7b6c629a6c9bb397ull)continue;u64 f=q(p+0x18),u=q(p+0x20);if(u-f==8*0x48)set=f+7*0x48;}
    float far2=0,way=0;u8 fov=9,los=9;if(!set||!rd(set,&far2,4)||!rd(set+4,&way,4)||!rd(set+0x40,&fov,1)||!rd(set+0x41,&los,1)||(way!=100.f&&way!=150.f)||fov){if(!odd++)say("witnesses: not as expected, left alone");return;}
    if(on&&far2==1444.f&&los==1){*(u8*)(set+0x41)=0;*(float*)set=4900.f;*(float*)(set+4)=150.f;if(first)say("who hears Lincoln's shots may call the police");else if(set2++<3)say("the game had put the witnesses back, set again");}
    else if(!on){if(far2==4900.f&&!los){*(float*)set=1444.f;*(float*)(set+4)=100.f;*(u8*)(set+0x41)=1;}say("only who sees Lincoln calls the police");}}
// WHAT THE DISPATCHER SAYS ABOUT IT. For a shot the game asks for BrandishingFirearm, and all 50 recordings of it name the colour of the suspect's skin. Somebody who only heard the shots can't know that. So
// while a compound is attacked and for 90 s after it (the caller has to reach a phone first), the reports that may name it (BrandishingFirearm, Homicide, Assault, Loitering) become ReportCrimeFiringWeapon:
// "All units, be advised, shots fired on scene", none of whose recordings does. 0x360b4c0(module, number out, offence) = which report belongs to an offence.
// Where somebody saw a man die she names the place: Homicide, "All area units, we've got a reported homicide Downtown". Only in the districts where all three recordings name the place and none a skin colour.
// In French Ward, Frisco Fields and Southdowns every one of them does, in Sinclair 11 of 20 (tools/lab/dispatcher_places.py). The game's district: police module +0x1f8.
static const u64 plain[]={0x5e9ffcee2f65bfd4ull/* district_03_downtown */,0xf96950e56f40afa4ull/* district_02_industry_row */,0xdba9998a82379589ull/* district_06_shipyard */,0x5661e0dd8d10e7c9ull/* district_08_wharf */,0x2d28ad860ddbd14aull/* district_05_irish_point */,0xbe6eaf0c29577cabull/* district_09_west_marais */,0xb55d0cdf17f55d14ull/* district_10_bayou */};
static int sawDeath(void){u64 m=q(BASE+P(68f22f0)),a=q(m+0xc8),e=q(m+0xd0);static const u8 k[]={18,19,26};if(!a||e-a<27*0x58||e-a>=0x58*400)return 0;for(int i=0;i<3;++i)if(q(a+k[i]*0x58+0x38)>q(a+k[i]*0x58+0x30))return 1;return 0;}
static int plainHere(void){u64 d=q(q(BASE+P(6921b70))+0x1f8);for(u32 i=0;i<sizeof plain/8;++i)if(plain[i]==d)return 1;return 0;}
u64 goTag;extern u64*tagOrig(u64,u64*,int);
__asm__(".globl tagOrig\ntagOrig:\n mov %rbx,8(%rsp)\n jmp *goTag(%rip)\n");
// Only for a crime AT the compound: the 90 s are for the caller's way to a phone, but Lincoln may shoot somewhere else by then, and there the game's own line belongs. The report asks for a wanted zone: place
// at +0, active +0x75; it stands in the list before the dispatcher is asked. Within 100 m of where the rule was last on = the compound. The crime at +0x50 is no help, the game puts that back to 45 at once.
static int atCompound(void){u64 m=q(BASE+P(6921b70)),b=q(m+0x20),e=q(m+0x28);int other=0;for(u64 p=b;p&&p<e&&p<b+64*8;p+=8){u64 z=q(p);u8 act=0;float a[2];if(!z||!rd(z+0x75,&act,1)||!act||!rd(z,a,8))continue;
        float dx=a[0]-earsAt[0],dy=a[1]-earsAt[1];if(dx*dx+dy*dy<10000.f)return 1;other=1;}return !other;}
// SINCLAIR: a zone made on request is always told as crime 45, "suspicious person" (0x360e6a1), whatever the witness saw, so the dispatcher only ever had one line. The waiting report (police module +0xc8, a
// record of 0x1c bytes) holds the real crime at +0x14. While the police want him in the parish 45 is told as the last crime known: the witness's, later whatever the game names itself.
static volatile int waitCrime=-1,parishCrime=-1;static int inParish(u64);
u64*tagFor(u64 self,u64*out,int offence){if(inParish(q(BASE+P(6921b70)))){if(offence==45){if(parishCrime>=0){offence=parishCrime;char m[80],*p=txt(m,"dispatcher in the parish: crime ");num(p,offence);say(m);}}else if(offence>=0&&offence<45&&parishCrime>=0)parishCrime=offence;}u64*r=tagOrig(self,out,offence);if(heardUntil&&ticks()<heardUntil&&r&&atCompound()){u64 v=*r;
    if(v==TAG_ARMED||v==TAG_HOMICIDE||v==TAG_ASSAULT||v==TAG_LOITER){if((v==TAG_HOMICIDE||(diedUntil&&ticks()<diedUntil))&&plainHere()){*r=TAG_HOMICIDE;say("dispatcher: homicide, with the place, without a description");}else{*r=0x9a2c0899762609d2ull;say("dispatcher: shots fired, without a description");}}}return r;}
static int jump(u8*at,u8*to);
static void reports(u8*m,u8*stub){static const u8 w[]={0x48,0x89,0x5c,0x24,0x08,0x55,0x48,0x8b,0xec,0x48,0x83,0xec,0x20,0x48,0xc7,0x02};goTag=BASE+P(360b4c5);if(!same(m+P(360b4c0),w,sizeof w)||!jump(m+P(360b4c0),stub)){say("dispatcher: code not recognised, left alone");return;}}
// Policemen killed by Lincoln, the game's own statistics (raised at 0x35a89d6). -1 = not there.
static int killed(void){u8 ok=0;u32 i=0,k=0;if(!rd(BASE+P(691e564),&ok,1)||!ok||!rd(BASE+P(691e560),&i,4)||i>64)return -1;u64 rec=q(q(BASE+P(691e548))+8ull*i);return rec&&rd(rec+0x44,&k,4)&&k<1000000?(int)k:-1;}
// SINCLAIR PARISH: THE WITNESS CALLS THE POLICE, NOT ONLY THE HUNT. Even a small crime there should lead to an arrest, not to a manhunt. In free roam one small script of the DLC
// (master_quest/quest_dlc01_p.sds, "chase manager") turns every finished call into the sheriffs' hunt, level 14, shoot on sight. It asks first whether a hunt is running and then ends by its own way, and it
// asks while the caller is still in the list. So from the choice of a caller in the parish until 12 s after he is gone the answer is "hunting", and the city's police get a wanted zone of level 2 instead.
// Missions start their hunts themselves and switch the callers off, they are not touched. Hunt module = police module +0x2d0, hunts +8..+0x10, 0x90 each: zone +0 (active +0x75), state +0x6c (0 none, 2
// hunting).
static ULONGLONG caughtAt;static volatile int catchNow;static int policeLevel(u64);
static int inParish(u64 module){return q(module+0x1f8)==0xbab13057d2bf24f2ull;}      // FNV-1 64 of district_10_sundown
int huntState(u64 h){u64 b=q(h+8),e=q(h+0x10);for(u64 p=b;p&&p<e&&p<b+0x90*64;p+=0x90){u64 z=q(p);u8 on=0;int st=0;if(z&&rd(z+0x75,&on,1)&&on){rd(p+0x6c,&st,4);return st;}}
    ULONGLONG t=ticks();u64 m=q(BASE+P(6921b70));if(!callerAt||t-callerAt>12000||!inParish(m))return 0;
    if(!caughtAt||t-caughtAt>12000){caughtAt=t;catchNow=1;parishCrime=waitCrime;waitCrime=-1;say("parish: the call goes to the police, not to the sheriffs' hunt");}return 2;}
void parishCalls(u64 module){u64 b=q(module+0xf0),e=q(module+0xf8);if(b&&e>b)callerAt=ticks();
    int state=0,crime=45;if(rd(module+0xc8,&state,4)&&state&&rd(module+0xdc,&crime,4)&&crime>=0&&crime<45)waitCrime=crime;
    if(parishCrime>=0&&!catchNow&&(!inParish(module)||(!policeLevel(module)&&ticks()-caughtAt>5000)))parishCrime=-1;
    if(catchNow){catchNow=0;float at[3];u64 l=q(module+0x20),k=q(module+0x28);for(u64 p=l;p&&p<k&&p<l+64*8;p+=8){u8 on=0;u64 z=q(p);if(z&&rd(z+0x75,&on,1)&&on){say("parish: already wanted by the police");return;}}
        if(lincolnAt(at)){((void(*)(u64,float*,int,int,int))(BASE+P(361ba40)))(module,at,1,2,0);say("parish: wanted zone of the police made, level 2");}else say("parish: Lincoln not found, no zone");}}
// The question alone does not keep the hunt away: it still came 3 s after the police. So every start of a hunt (0x3616fa0) is looked at: while the police want him in the parish, at any level, or right after
// a call, the hunt that was just made is told to end, exactly as the game's own StopHunt does it (state 3, 0x1970e10, +0x80 = 0); the script that asked for it gets its handle as usual. Never both at once:
// with a hunt running, every single cop sat passively in his car. Whether the hunt is the cause is not proven. Without a wanted zone and where a mission has forbidden callers (+0x160) nothing is touched.
// THE EMPTY HUNT (crash exe+3609672): a hunt ended at its start has no wanted zone yet, and such an entry stays in the list for good. When the game clears everything (death, loading) 0x3609660 takes the zone
// without asking. So the plugin takes ended entries without a zone out again, with the game's own destroyer (0x36029f0), a second after it ended them, and 0x3609660 lets an entry without a zone pass.
u64 goHunt;static ULONGLONG endedAt;
void sweepHunts(u64 module){if(!endedAt||ticks()-endedAt<1000)return;u64 h=q(module+0x2d0),b=q(h+8);int n=0;for(;;){u64 e=q(h+0x10);int st=0;if(!b||e<b+0x90||(e-b)%0x90)break;e-=0x90;if(q(e)||!rd(e+0x6c,&st,4)||st!=3)break;((void(*)(u64))(BASE+P(36029f0)))(e);*(volatile u64*)(h+0x10)=e;++n;}
    endedAt=0;if(n)say("parish: ended hunt taken out of the list");}
static void emptyHunt(u8*m,u8*stub){static const u8 w[]={0x48,0x89,0x5c,0x24,0x18,0x48,0x89,0x6c,0x24,0x20,0x57,0x48,0x83,0xec,0x30,0x48,0x8b,0xd9,0x48,0x8b,0x49,0x60},d[]={0x40,0x57,0x48,0x83,0xec,0x30,0x48,0xc7,0x44,0x24,0x20};
    if(!same(m+P(3609660),w,sizeof w)||!same(m+P(36029f0),d,sizeof d)||!jump(m+P(3609660),stub))say("empty hunts: code not recognised, left alone");else say("clearing up passes hunts without a zone");}
static int policeLevel(u64 module){u64 b=q(module+0x20),e=q(module+0x28);for(u64 p=b;p&&p<e&&p<b+64*8;p+=8){u8 on=0;int l=0;u64 z=q(p);if(z&&rd(z+0x75,&on,1)&&on){rd(z+0x10,&l,4);return l;}}return 0;}
u64 startHunt(u64 h,u64*out,int follow,int pause,int red){u64 r=((u64(*)(u64,u64*,int,int,int))goHunt)(h,out,follow,pause,red),m=q(BASE+P(6921b70));int forbidden=0;rd(m+0x160,&forbidden,4);if(!inParish(m)||forbidden>0)return r;
    int level=policeLevel(m);ULONGLONG t=ticks();if(!level&&!(callerAt&&t-callerAt<=12000)&&!catchNow&&!(deskUntil&&t<deskUntil)){say("parish: a hunt begins, not touched");return r;}
    u64 e=q(h+0x10),b=q(h+8);if(!b||e<b+0x90)return r;e-=0x90;*(int*)(e+0x6c)=3;u64 w=q(e+0x88);if(w)((void(*)(u64))(BASE+P(1970e10)))(w);*(u8*)(e+0x80)=0;endedAt=t;
    if(!level&&!catchNow){caughtAt=t;catchNow=1;parishCrime=waitCrime;waitCrime=-1;}say("parish: hunt ended at once, this is for the police");return r;}
static void huntStarts(u8*m,u8*stub){static const u8 w[]={0x44,0x88,0x4c,0x24,0x20,0x44,0x88,0x44,0x24,0x18,0x48,0x89,0x54,0x24,0x10,0x53},v[]={0x0f,0xb6,0x51,0x28,0x0f,0xb6,0xc2,0xf6,0xd0,0xa8,0x01};
    if(!same(m+P(3616fa0),w,sizeof w)||!same(m+P(1970e10),v,sizeof v)||!jump(m+P(3616fa0),stub))say("parish: start of a hunt not recognised, left alone");else say("no hunt in the parish while the police want him");}
// DEPUTIES OF SINCLAIR ARE BORN AS POLICE: the side of a person (+0x270: 2 enemy, 4 police) is read once from his blueprint when he appears (0x35687b0, called at 0x33ce802), and Hangar 13's spawners in
// Sinclair use the enemies' one. While the script says the parish is free ("[desk 1]") a deputy of the world, side enemy with one of the four sheriffs' fighting types (blueprint +0xf8, part 0x6733eb8,
// +0x20), gets side 4 here, before map icon, zone and behaviour are built. ONLY THE SIDE: making his kind archetype_police as well crashed the game in its own background work each time the station's men were
// loaded or cleared away at 200 m.
static const u64 DEPUTY[4]={0xe00acbcc1207ba0dull, 0xacf03a46008f0a38ull, 0x1b8ffe991583cd21ull, 0x1681dc45a38afd9bull};
void remember(u64,int);  // below
void setSide(u64 man);void bornAs(u64 man){((void(*)(u64))(BASE+P(35687b0)))(man);int was=0;rd(man+0x270,&was,4);setSide(man);remember(man,was);}
void setSide(u64 man){int side=0;if(!deskUntil||ticks()>deskUntil||!rd(man+0x270,&side,4)||side!=2)return;u64 d=q(man+0xf8);if(!d)return;u64 it=((u64(*)(u64,u64))(BASE+P(30bf940)))(d,BASE+P(6733eb8));if(!it)return;
    u64 c=((u64(*)(u64))(BASE+P(2f0a3d0)))(it);if(!c)return;u64 f=q(c+0x20);for(int k=0;k<4;++k)if(DEPUTY[k]==f){*(volatile int*)(man+0x270)=4;return;}}
static void births(u8*m,u8*stub){static const u8 w[]={0x66,0xc7,0x81,0x91,0x04,0,0,0x01,0,0xe8},g[]={0x40,0x53,0x48,0x83,0xec,0x20,0x48,0x8b,0xd9};u8*a=m+P(33ce803);DWORD o,x;
    if(!same(m+P(33ce7f9),w,sizeof w)||!same(m+P(35687b0),g,sizeof g)||*(int*)a!=(int)(P(35687b0)-P(33ce807))||!VirtualProtect(a,4,PAGE_EXECUTE_READWRITE,&o)){say("deputies: beginning of a person not recognised");return;}*(int*)a=(int)(stub-(a+4));VirtualProtect(a,4,o,&x);FlushInstructionCache(GetCurrentProcess(),a,4);say("deputies of the free parish are born as police");}
static void patch(u8*,u32,const u8*,int,int,const u8*,int,const char*);
// A POLICEMAN GUARDS POLICE PROPERTY: the station of Sinclair was full of blue deputies, but the screen said "Enemy Turf" and nobody minded me walking in. Every trespass zone a person gets goes through
// 0x3419850(his brain, area, .., kind of zone): 0 a gang's, 1 the police's (SetHERDTrespassZone.. and SetPoliceTrespassZone.. differ in nothing else). Hangar 13's station in the parish gives its men a
// gang's. While the parish is free, a man of side 4 gets the police's instead.
int zoneKind(u64 brain,int kind){static int told;int side=0;if(kind||!deskUntil||ticks()>deskUntil||!rd(q(brain)+0x270,&side,4)||side!=4)return kind;if(told<3){++told;say("a deputy's gang zone is a police zone now");}return 1;}
static void zoneKinds(u8*m,u8*stub){static const u8 w[]={0x8b,0x8c,0x24,0x88,0,0,0,0x89,0x4c,0x24,0x20,0x4c,0x8b,0xcb},g[]={0x40,0x57,0x48,0x83,0xec,0x50};
    if(!same(m+P(341994e),w,sizeof w)||!same(m+P(3419850),g,sizeof g)||!jump(m+P(341994e),stub))say("kinds of trespass zones: code not recognised, left alone");else say("deputies guard police property");}
// "POLICE ZONE" INSTEAD OF "ENEMY TURF": the note on the screen is chosen by 0x387ed00(hud, 1 trespass "Enemy Turf", 2 restricted "Hostile Zone", 3 police "Police Zone", 4 shop). The station's zone counts as
// an enemy's there, whatever its men are. While the parish is free and Lincoln is within 40 m of the station, 1 and 2 become 3.
static volatile int atStation;
int policeNote(u64 hud,int kind){return atStation&&deskUntil&&ticks()<=deskUntil&&(kind==1||kind==2)?3:kind;}
void nearStation(const float*at){float x=at[0]+2435.9f,y=at[1]+1054.7f;int in=x*x+y*y<1600;if(in!=atStation){static int told;atStation=in;if(in&&told++<3)say("at the station of Sinclair: its zone is the police's on the screen");}}
static void zoneNote(u8*m,u8*stub){static const u8 w[]={0x48,0x83,0xec,0x28,0x3b,0x91,0xc8,0x04,0,0,0x74,0x70,0x89,0x91,0xc8,0x04,0,0};if(!same(m+P(387ed00),w,sizeof w)||!jump(m+P(387ed00),stub))say("note of a zone: code not recognised, left alone");else say("the station of the parish is a police zone on the screen");}
// A DEPUTY ON FOOT BY NAME: the script command ObtainHuman only knows occupations, a car's crew is made from names. Both make the same object; 0x36f9170 takes two sets of occupations, its sister 0x36f9020
// the number of a profile. When our script asks with a mark no occupation has (5263153 = "PO1"; then 1 to 4 = which deputy), the sister is taken. Everybody else's requests go on as they were.
static const u64 WALKER[4]={0x98b6dcb89c4bbce9ull,0xb5f79cd3c74b4832ull,0x804b422bb194a8cfull,0x37b0fa8e21aef4bfull};      // characters/ai/sheriff/ai_enemy_sheriff_hunter_{triggerman,shotgunner,machinegunner,rifleman}_lvl2
u64 footman(u64 mem,u64 base,int n,u64 a,u64 b,int c,int one){int mark=0,k=0;if(rd(a+0xc,&mark,4)&&mark==5263153&&rd(a+0x10,&k,4)&&k>=1&&k<=4){u64 who=WALKER[k-1];static int told;if(told<3){++told;say("a deputy on foot is made");}return((u64(*)(u64,u64,int,u64*,int,int))(BASE+P(36f9020)))(mem,base,n,&who,c,one);}
    return((u64(*)(u64,u64,int,u64,u64,int,int))(BASE+P(36f9170)))(mem,base,n,a,b,c,one);}
static void footmen(u8*m,u8*stub){static const u8 w[]={0x48,0x8b,0xc8,0xe8,0xee,0x27,0xfb,0xff,0x48,0x8b,0xf8},g[]={0x48,0x89,0x4c,0x24,0x08,0x55,0x56,0x57,0x48,0x83,0xec,0x30};u8*a=m+P(374697e);DWORD o,x;
    if(!same(m+P(374697a),w,sizeof w)||!same(m+P(36f9170),g,sizeof g)||!same(m+P(36f9020),g,sizeof g)||!VirtualProtect(a,4,PAGE_EXECUTE_READWRITE,&o)){say("deputies on foot: code not recognised, left alone");return;}*(int*)a=(int)(stub-(a+4));VirtualProtect(a,4,o,&x);FlushInstructionCache(GetCurrentProcess(),a,4);footOk=1;say("deputies can be sent on foot");}
// "ROADBLOCK IS IN POSITION": the dispatcher of the city and the one of the parish have three recordings each (RoadblockCreated), and nothing in the program ever asks for them. Every car of a group is sent
// by 0x3607ba0(zone, group, car, ..); group +0x54 = 2 is a barricade. What it returns is the order (class 0x50f7738 for cars), a small factory: +0x140 COUNTS the cars it has made (0x376b7e1: inc), it is no
// state, so waiting for a number there waits forever. What stands now is the list at +0x108 .. +0x110, 0x38 bytes each, +0 the car, +0x28 its place (0x37717b4). A car in the list = the roadblock is there.
// Then the script is told (11th number of PO_tick), once in 40 s; it makes the request.
static char*num(char*,long long);static char*txt(char*,const char*);
u64 goGroup;static struct{u64 order;ULONGLONG at;int was;}walls_[6];static int wallNext,wallTold;static ULONGLONG wallAt;
u64 sendGroup(u64 zone,u64 group,u64 car,u64 more){u64 r=((u64(*)(u64,u64,u64,u64))goGroup)(zone,group,car,more);int kind=0;if(!r||!rd(group+0x54,&kind,4)||kind!=2)return r;
    if(q(r)==BASE+P(50f7738)){int k=wallNext++%6;walls_[k].order=r;walls_[k].at=ticks();walls_[k].was=-1;say("roadblock: a car is ordered");}return r;}
int standing(void){int up=0;for(int k=0;k<6;++k){u64 o=walls_[k].order;int st=0;if(!o)continue;if(q(o)!=BASE+P(50f7738)||!rd(o+0x140,&st,4)||ticks()-walls_[k].at>300000){walls_[k].order=0;say("roadblock: an order is gone");continue;}
    u64 l=q(o+0x108),e=q(o+0x110);if(!l||e<=l||(e-l)%0x38||e-l>0x38*24)continue;walls_[k].order=0;up=1;
    float at[3],me[3];char b[80],*p=txt(b,"roadblock: car ");p=num(p,k);p=txt(p," stands");if(rd(l+0x28,at,12)&&lincolnAt(me)){float x=at[0]-me[0],y=at[1]-me[1],d=x*x+y*y;int n=0;while((float)(n+1)*(n+1)<=d&&n<3000)++n;p=txt(p,", metres from Lincoln: ");num(p,n);}say(b);}
    if(!up||(wallTold&&ticks()-wallAt<=40000))return 0;wallTold=1;wallAt=ticks();return 1;}
static void roadblocks(u8*m,u8*stub){static const u8 w[]={0x48,0x8b,0xc4,0x4c,0x89,0x48,0x20,0x55,0x41,0x54,0x41,0x55,0x41,0x56,0x41,0x57,0x48,0x8d,0x6c,0x24,0x90,0x48,0x81,0xec};
    if(!same(m+P(3607ba0),w,sizeof w)||!jump(m+P(3607ba0),stub))say("roadblocks: code not recognised, left alone");else say("the dispatcher can hear of roadblocks");}
// LEVEL 2 NEAR GANGSTERS: officers are armed there, but the tactics of level 1 and 2 let nobody attack and only four fight at all (our own change of police_default, so that arrests stay calm); the others
// just aim, which is no use in a shootout. The tactics belong to a whole side: 0x325a510(manager [0x690c4f0], side 4, name); the police module keeps the name it has set at +0xa0 and only sets again when the
// level's differs (0x36149ce). So while the script says "police and gangsters near Lincoln" and the level is 2, the police get those of level 3, afterwards their own again. Nothing else changes.
#define CALM_TACTICS 0xf500acff3d0a15d1ull
#define BOLD_TACTICS 0x0d1e245f7cc423eaull
static int boldNow,boldFits;
void boldTactics(u64 module,int level){static u64 known;if(module!=known){known=module;boldNow=0;}      // a new game or a loaded one starts with its own
    int want=level==2&&foesUntil&&ticks()<foesUntil;if(want==boldNow||!boldFits)return;u64 mgr=q(BASE+P(690c4f0)),own=q(module+0xa0);if(!mgr||!own)return;
    if(own!=CALM_TACTICS){boldNow=0;return;}      // level 3 and up: the game has set the bold ones itself, or will at once
    u64 h=want?BOLD_TACTICS:CALM_TACTICS;((void(*)(u64,int,u64*))(BASE+P(325a510)))(mgr,4,&h);boldNow=want;say(want?"level 2 near gangsters: the police fight as at level 3":"level 2: the police are calm again");}
// WHOLE MAGAZINES, ONE MORE FOR EVERY PERK, for every weapon. With all of Jean-Baptiste's perks the original gives the Masterson 33 rounds in reserve for a magazine of 7, and you don't need me to tell you
// how stupid that is. The game takes the weapon's reserve times 1.2 / 1.4 / 1.6 and cuts off the rest (0x33a162d in 0x33a15a0, the only place that uses the multiplier, for the player only; grenades and the
// like go another way). Now: the reserve, filled up to whole magazines, and one magazine for every level. Never less than the game's own number: for a weapon of two rounds and five loads both are the same.
// row = the weapon in human_items: +4 = distance from there to {reserve, magazine, ...}. Something without a magazine or without a reserve stays as it was.
int reserveOf(float k,const u8*row,int base){int mag=*(const int*)(row+4+*(const int*)(row+4)+4),own=(int)((float)base*k);if(mag<=0||base<=0)return own;int level=(int)((k-1.f)*5.f+.5f);if(level<0)level=0;if(level>9)level=9;
    int n=(base+mag-1)/mag*mag+level*mag;return n>own?n:own;}
static void magazines(u8*m,u8*stub){static const u8 w[]={0x0f,0x57,0xc9,0xf3,0x48,0x0f,0x2a,0xcb,0xf3,0x0f,0x59,0xc1,0xf3,0x48,0x0f,0x2c,0xc0,0x48,0x8b,0x5c,0x24,0x58};u8*a=m+P(33a162d),c[17]={0x48,0x8b,0x54,0x24,0x50,0x41,0x89,0xd8,0xe8,0,0,0,0,0x0f,0x1f,0x40,0};DWORD o,x;long long d=stub-(a+13);
    if(!same(a,w,sizeof w)||d!=(int)d||!VirtualProtect(a,17,PAGE_EXECUTE_READWRITE,&o)){say("ammo: code not recognised, left alone");return;}*(int*)(c+9)=(int)d;for(int i=0;i<17;++i)a[i]=c[i];VirtualProtect(a,17,o,&x);FlushInstructionCache(GetCurrentProcess(),a,17);say("ammo in whole magazines, one more for every perk");}
// REALISTIC RELOAD: off by default, RealisticReload=1 in PoliceOverhaul.ini, and then on the hard difficulty only, just like Mafia: DE gates its own behind Classic. Swapping a magazine throws the rounds left
// in it away, as in the first Mafia and in our plugin for Mafia II.
// 0x3436ca0 is what the reload animation calls: 0 = a whole magazine, 1 = one round (shotguns and the like, left alone). It ends in a jump to the inventory's reload (0x339fbc0), which counts what fits, adds
// it and takes it from the reserve. So the magazine is emptied just before: the game does the rest itself. Nothing is thrown away when nothing can be loaded. Player only. Weapons picked up and ammunition
// bought go other ways and lose nothing.
static int realReload;enum{HARD=3};      // 1 easy, 2 medium, 3 hard: the levels of DifficultyConfig in tables.sds (5365925164339322160). Not 0 to 2 as in Mafia II, which is why it did nothing at first
int reloadGun(u64 inv,int id,int count){typedef int(*fn)(u64,int,int);if(realReload&&count==0&&inv){u64 man=q(inv+0x68),item,state;u8 who=0;int level=-1,left=0,broken=1;u64 g=((u64(*)(void))(BASE+P(366ef30)))();if(g)rd(g+8,&level,4);
        if(man&&rd(man+0x18,&who,1)&&who==9&&level==HARD&&(item=((u64(*)(u64,int))(BASE+P(2eb3e00)))(inv,id))&&(state=q(item+8))&&rd(state+8,&broken,4)&&!broken&&rd(state+0x18,&left,4)&&left>0&&((int(*)(u64,int))(BASE+P(33a1a40)))(inv,id)>0){
            *(volatile int*)(state+0x18)=0;static int said;if(said<40){++said;char b[110],*p=txt(b,"reload: weapon ");p=num(p,id);p=txt(p,", ");p=num(p,left);p=txt(p," rounds thrown away");say(b);}}
        else{static int told;if(who==9&&level!=HARD&&!told){told=1;char b[90],*p=txt(b,"reload as usual: difficulty ");p=num(p,level);p=txt(p,", realistic only on 3 (hard)");say(b);}}}
    return ((fn)(BASE+P(339fbc0)))(inv,id,count);}
static void reloading(u8*m,u8*stub){static const u8 w[]={0x33,0xc0,0x44,0x8b,0xc2,0x48,0x89,0x41,0x30,0x48,0x8b,0x81,0xe8,0x01,0,0,0x48,0x8b,0x89,0x30,0x01,0,0,0x8b,0x10,0x48,0x8b,0x89,0x28,0x01,0,0,0xe9};u8*a=m+P(3436cc0);
    if(!same(a-32,w,sizeof w)||a+5+*(int*)(a+1)!=m+P(339fbc0)||!jump(a,stub)){say("reload: code not recognised, left alone");return;}say("realistic reload on the hard difficulty: rounds left in a magazine are lost");}
static void boldness(u8*m){static const u8 f[]={0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c,0x24,0x18,0x56,0x57,0x41,0x54,0x41,0x56,0x41,0x57,0x48,0x83,0xec,0x30,0x4c,0x8b},c[]={0x48,0x39,0xbe,0xa0,0,0,0,0x74,0x22,0x48,0x8b,0x0d,0xad,0x7a,0x2f,0x03,0x4c,0x8d,0x44,0x24,0x50,0xba,0x04,0,0,0};
    boldFits=same(m+P(325a510),f,sizeof f)&&sameBut(m+P(3614a33),c,sizeof c,12);say(boldFits?"tactics near gangsters can be changed":"tactics: code not recognised, left alone");}
// NO PLACE IN A GANG'S TEAM (crash exe+7646fd): the game sorts people of a gang into "team_gang" by side, and that directory has two places only, 1 friend and 2 enemy (0x327cbc0). A deputy born as police is
// looked up under 4; the look-ups on joining (0x3284da0) and leaving (0x3288270) do not ask whether they found anything and go on with nothing. Now they return when there is no place. The police have teams
// of their own ("team_police_force").
// A CAR'S CREW THAT HAS LOST SOMEBODY (crash exe+327de76, while I had eight officers told to get out of four patrol cars): who wants a place in a car is compared by side with whoever sits there. When that person is known to
// the car but not to the rules any more, the game compares him with nobody. The other branch of the same function asks first whether anybody was found, so this one now goes there: jump from +0 to +0x2b.
static void lostCrew(u8*m){static const u8 w[]={0x48,0x8b,0x44,0x24,0x38,0x8b,0x8d,0x94,1,0,0,0x39,0x88},r[]={0xeb,0x29},there[]={0x48,0x8b,0x5c,0x24,0x38,0x48,0x85,0xdb};if(same(m+P(327de6b)+0x2b,there,8))patch(m,P(327de6b),w,13,0,r,2,"a car may have lost somebody of its crew");}
static void gangTeams(u8*m){static const u8 w[]={0x49,0x8b,0xc9,0x48,0x8b,0x49,0x28,0xe9},r[]={0xc3};patch(m,P(3284de3),w,8,0,r,1,"police may stand among a gang's men (joining)");patch(m,P(32882ab),w,8,0,r,1,"police may stand among a gang's men (leaving)");}
// THE WARDROBE OF SINCLAIR: real deputies, and every car the sheriff has. The city's table says which cars and people come at each wanted level; the game turns it into five rows when it loads: object
// [0x68f22f0] +0xe8 = settings, +0xc8 rows of 0xd8 bytes, groups for the search +0x08 and the chase +0x20 (0x60 each): men on foot +0x00, cars +0x18, cars instead of men on foot +0x30, kind +0x54 (2 =
// barricade). Car 0x20 = crew list, number of the car +0x18. Man 0x18 = fighting type, spawn profile, how many; both texts are the game's own counted ones.
// They are read when a group is sent, so on entering the parish the cars and profiles are exchanged here and on leaving put back. The fighting types stay the city's: tickets, arrests and shooting go by them.
// Cars as Hangar 13 deals them out in the sheriffs' hunt: Ravine often first and always at a barricade, Mainline in the chase. The four profiles are deputies nothing else uses, made policemen by
// mods/police/deputies.py.
#define CAR_MAINLINE 0x468178c5131af6b1ull
#define CAR_WIZARD 0xf02bd62839095e0dull
#define CAR_SWAT 0x192f24608855884ull
#define SHERIFF_RAVINE 0x4c14357fc29b7dd1ull
#define SHERIFF_MAINLINE 0x37dccaa05f1a57b8ull
#define SETTEXT P(71ca40)      // (text*, char*) counts and lets go by itself, 0 = let go
static struct{u64 at,was,now;int text;}worn[900];static int wornN;static u64 wornRows;
static int starts(u64 t,const char*w){char b[32];int n=0;while(w[n])++n;if(!t||!rd(t,b,n))return 0;while(n--)if(b[n]!=w[n])return 0;return 1;}
static void wear(u64 at,u64 now,int text){if(wornN>=900)return;worn[wornN].at=at;worn[wornN].was=q(at);worn[wornN].now=now;worn[wornN].text=text;++wornN;*(volatile u64*)at=now;}
static void dressMen(u64 list){static const char P[]="characters/ai/police/ai_police_",D[]="characters/ai/sheriff/ai_enemy_sheriff_hunter_";u64 b=q(list),e=q(list+8);for(u64 a=b;a&&a<e&&a<b+0x18*32;a+=0x18){u64 t=q(a+8);if(!starts(t,P))continue;
        t+=sizeof P-1;const char*k=starts(t,"sniper")?"rifleman":starts(t,"machinegunner")?"machinegunner":starts(t,"shotgunner")?"shotgunner":starts(t,"triggerman")?"triggerman":0;if(!k)continue;
        char n[90],*p=txt(n,D);p=txt(p,k);p=txt(p,"_lvl2");u64 fresh=0;((void(*)(u64*,const char*))(BASE+SETTEXT))(&fresh,n);if(fresh)wear(a+8,fresh,1);}}
static u64 rowsOf(u64 module){u64 s=q(BASE+P(68f22f0))+0xe8;for(int i=0;i<2;++i){u64 b=q(s+0xc8);if(b&&q(s+0xd0)==b+5*0xd8)return b;s=0;u64 l=q(module+0x20),e=q(module+0x28);for(u64 p=l;p&&p<e&&p<l+64*8&&!s;p+=8)if(q(p))s=q(q(p)+0x58);if(!s)return 0;}return 0;}
void wardrobe(u64 module){static ULONGLONG next;static int told;ULONGLONG t=GetTickCount64();int in=inParish(module);if(wornN&&!in){int back=0;if(rowsOf(module)==wornRows)for(int i=wornN;i--;)if(q(worn[i].at)==worn[i].now){*(volatile u64*)worn[i].at=worn[i].was;++back;if(worn[i].text)((void(*)(u64*,const char*))(BASE+SETTEXT))(&worn[i].now,0);}wornN=0;told=0;char m[90],*p=txt(m,"wardrobe: the city's cars and officers are back, places ");num(p,back);say(m);return;}
    if(!in||t<next)return;next=t+1000;if(wornN){if(rowsOf(module)==wornRows&&q(worn[0].at)==worn[0].now&&q(worn[wornN-1].at)==worn[wornN-1].now)return;wornN=0;say("wardrobe: the game has loaded its table anew");}
    u64 rows=rowsOf(module);if(!rows){if(!told++)say("wardrobe: table of the police not found, the city's officers come");return;}
    wornRows=rows;int cars=0,ravines=0;for(int lv=0;lv<5;++lv)for(int l=0;l<2;++l){u64 g0=q(rows+0xd8*lv+(l?0x20:0x08)),g1=q(rows+0xd8*lv+(l?0x28:0x10));int k=0;for(u64 g=g0;g&&g<g1&&g<g0+0x60*32;g+=0x60){int kind=0;rd(g+0x54,&kind,4);dressMen(g);
            for(int w=0;w<2;++w){u64 c0=q(g+0x18+0x18*w),c1=q(g+0x20+0x18*w);for(u64 c=c0;c&&c<c1&&c<c0+0x20*16;c+=0x20){dressMen(c);u64 car=q(c+0x18);if(car!=CAR_MAINLINE&&car!=CAR_WIZARD&&car!=CAR_SWAT)continue;
                    int big=kind==2||car==CAR_SWAT||(l?k%4==3:k%2==0);++k;++cars;ravines+=big;wear(c+0x18,big?SHERIFF_RAVINE:SHERIFF_MAINLINE,0);}}}}
    char m[160],*p=txt(m,"wardrobe: Sinclair, cars ");p=num(p,cars);p=txt(p,", of them Bruno Ravine ");p=num(p,ravines);p=txt(p,", officers ");num(p,wornN-cars);say(m);}
static void huntQuestion(u8*m,u8*stub){static const u8 w[]={0x4c,0x8b,0x41,0x10,0x48,0x8b,0x49,0x08,0x49,0x3b,0xc8,0x74},z[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x74,0x24,0x10,0x57,0x48,0x83,0xec,0x40};
    if(!same(m+P(361ba40),z,sizeof z)||!same(m+P(360b670),w,sizeof w)||!jump(m+P(360b670),stub))say("parish: code not recognised, left alone");else say("calls in the parish can go to the police");}
// WHO IS AFTER LINCOLN: THE LABEL OVER THE HEALTH BAR. Hangar 13 made it for the sheriffs only: wanted zones of city and sheriffs are one class, and in three places the program asks for the sheriffs' type
// (settings +0xf8 == 1) before it tells the minimap "attacking" or "over" (0x35b9da0) and lets it flash (0x35b9c40). The city's zones now jump to just these two messages, past what the sheriffs' branch does
// to the marker on the map. The text comes from the text table under "sheriffs_combat"; the plugin hands out entries of its own: "New Bordeaux Police", in Sinclair "Sinclair Parish Sheriff" (the game says
// "Sheriff's Deputies"). The wording is the one the game's translators use; the language is known by the sheriffs' text itself.
static const struct{u64 is;const char*say,*parish;}CITY[]={
    {0xa5d466983945adf5ull,"New Bordeaux Police","Sinclair Parish Sheriff"},
    {0xf6ec0a4e84f8204eull,"Policie New Bordeaux","\xc5""\xa0""erif Sinclair Parish"},
    {0x16043abd8fd4ca35ull,"Polizei von New Bordeaux","Sheriff der Gemeinde Sinclair"},
    {0x5d28197dfbbb813full,"Polic\xc3""\xad""a de New Bordeaux","Sheriff de la parroquia de Sinclair"},
    {0x987b8744a89148feull,"Polic\xc3""\xad""a de New Bordeaux","Sheriff de la parroquia de Sinclair"},
    {0x464b0387c9f6f877ull,"Police de New Bordeaux","Sh\xc3""\xa9""rif de la paroisse de Sinclair"},
    {0xe9b40ad11de6e92cull,"Polizia di New Bordeaux","Sceriffo di Sinclair Parish"},
    {0x69fd765e8d3a5fefull,"\xe3""\x83""\x8b""\xe3""\x83""\xa5""\xe3""\x83""\xbc""\xe3""\x83""\x9c""\xe3""\x83""\xab""\xe3""\x83""\x89""\xe3""\x83""\xbc""\xe8""\xad""\xa6""\xe5""\xaf""\x9f""","\xe3""\x82""\xb7""\xe3""\x83""\xb3""\xe3""\x82""\xaf""\xe3""\x83""\xac""\xe3""\x82""\xa2"" \xe3""\x83""\x91""\xe3""\x83""\xaa""\xe3""\x82""\xb7""\xe3""\x83""\xa5""\xe4""\xbf""\x9d""\xe5""\xae""\x89""\xe5""\xae""\x98"""},
    {0xa0ee685910e0dfcull,"\xeb""\x89""\xb4""\xeb""\xb3""\xb4""\xeb""\xa5""\xb4""\xeb""\x8f""\x84"" \xea""\xb2""\xbd""\xec""\xb0""\xb0""","\xec""\x8b""\xb1""\xed""\x81""\xb4""\xeb""\xa0""\x88""\xec""\x96""\xb4"" \xed""\x8c""\xa8""\xeb""\xa6""\xac""\xec""\x8b""\x9c"" \xeb""\xb3""\xb4""\xec""\x95""\x88""\xea""\xb4""\x80"""},
    {0x926bc8dc45e89556ull,"Policja Nowego Bordeaux","Szeryf gminy Sinclair"},
    {0xb4efc54116bd52bull,"Pol\xc3""\xad""cia de New Bordeaux","Xerife de Sinclair Parish"},
    {0xb9b6c6956df2b318ull,"\xd0""\x9f""\xd0""\xbe""\xd0""\xbb""\xd0""\xb8""\xd1""\x86""\xd0""\xb8""\xd1""\x8f"" \xd0""\x9d""\xd1""\x8c""\xd1""\x8e""-\xd0""\x91""\xd0""\xbe""\xd1""\x80""\xd0""\xb4""\xd0""\xbe""","\xd0""\xa8""\xd0""\xb5""\xd1""\x80""\xd0""\xb8""\xd1""\x84"" \xd0""\xbf""\xd1""\x80""\xd0""\xb8""\xd1""\x85""\xd0""\xbe""\xd0""\xb4""\xd0""\xb0"" \xd0""\xa1""\xd0""\xb8""\xd0""\xbd""\xd0""\xba""\xd0""\xbb""\xd0""\xb5""\xd1""\x80"""},
    {0x82fcb0107ac04e1cull,"\xe6""\x96""\xb0""\xe6""\xb3""\xa2""\xe5""\xb0""\x94""\xe5""\xa4""\x9a""\xe8""\xad""\xa6""\xe5""\xaf""\x9f""","\xe8""\xbe""\x9b""\xe5""\x85""\x8b""\xe8""\x8e""\xb1""\xe6""\x95""\x99""\xe5""\x8c""\xba""\xe8""\xad""\xa6""\xe5""\xaf""\x9f""\xe5""\xb1""\x80"""},
    {0xeaf34f8d909fa524ull,"\xe6""\x96""\xb0""\xe6""\xb3""\xa2""\xe7""\x88""\xbe""\xe5""\xa4""\x9a""\xe8""\xad""\xa6""\xe6""\x96""\xb9""","\xe8""\xbe""\x9b""\xe5""\x85""\x8b""\xe8""\x90""\x8a""\xe6""\x95""\x99""\xe5""\x8d""\x80""\xe8""\xad""\xa6""\xe5""\xb1""\x80"""}};
static struct{u64 key;int off;char text[84];}cityName;
u64 findText(u64 self,u64 key){u64 e=((u64(*)(u64,u64))(BASE+P(21244b0)))(self,key);if(key!=0xfc3fd08b2c15084cull||!e)return e;int par=inParish(q(BASE+P(6921b70)));
    int off=*(int*)(e+8);if(off==-1)return e;const u8*t=(const u8*)(e+8+off);u64 h=0xcbf29ce484222325ull;while(*t)h=h*0x100000001b3ull^*t++;
    const char*n=par?CITY[0].parish:CITY[0].say;for(u32 i=0;i<sizeof CITY/sizeof*CITY;++i)if(CITY[i].is==h)n=par?CITY[i].parish:CITY[i].say;int k=0;for(;n[k]&&k<83;++k)cityName.text[k]=n[k];cityName.text[k]=0;cityName.key=key;cityName.off=4;return (u64)&cityName;}
// AS LONG AS THE SEARCH LASTS: the label is up while a wanted zone exists, also while nobody sees him or if a witness called. The game takes it away when he is lost from sight; that one message is passed
// over (0x36115f1, the flashing still ends). Zones that begin unseen, and a second zone that is left when the first one ends, get it from here: told again at every change and every 3 s (the minimap may have
// been loaded anew). When the last zone ends the game takes it away itself, but that single message can get lost: I was left with "New Bordeaux Police" flashing and no search zone on the map. So "over" and
// "stop flashing" are said from here as well, 20 times, 1 s of play apart, unless a new zone or a hunt of the sheriffs is on.
static volatile int labelOn;static void patch(u8*,u32,const u8*,int,int,const u8*,int,const char*);
static u64 flashing;static int sheriffsHunt(u64 module){u64 h=q(module+0x2d0),b=h?q(h+8):0,e=h?q(h+0x10):0;for(u64 p=b;p&&p<e&&p<b+0x90*64;p+=0x90){u64 z=q(p);u8 on=0;if(z&&rd(z+0x75,&on,1)&&on)return 1;}return 0;}
void keepLabel(u64 module){static u64 was;static ULONGLONG next;static int off;if(!labelOn)return;u64 b=q(module+0x20),e=q(module+0x28),now=0;for(u64 p=b;p&&p<e&&p<b+64*8;p+=8){u8 on=0;int seen=0;u64 z=q(p);if(z&&rd(z+0x75,&on,1)&&on){rd(z+0x14,&seen,4);now=now*31+(z^(u64)(seen+1));}}
    ULONGLONG t=GetTickCount64();if(!now&&was)off=20,next=0;if(now)off=0;
    if(!now){was=0;if(!off||t<next)return;--off;next=t+1000;if(sheriffsHunt(module)){off=0;return;}u64 hud=((u64(*)(void))(BASE+P(35acf00)))();if(hud){if(flashing)((void(*)(u64,int))flashing)(hud,0);((void(*)(u64,int))(BASE+P(35b9da0)))(hud,0);}return;}
    if(now==was&&t<next)return;was=now;next=t+3000;u64 hud=((u64(*)(void))(BASE+P(35acf00)))();if(hud)((void(*)(u64,int))(BASE+P(35b9da0)))(hud,1);}
static void cityLabel(u8*m,u8*stub){const struct{u32 at;u8 was,now;}J[]={{P(36010eb),0x32,0x13},{P(36115dd),0x1c,0x00},{P(3619656),0x34,0x13}};const u32 C[]={P(2133a0a),P(2133a60)};DWORD o,x;
    static const u8 ask[]={0x83,0xb8,0xf8,0,0,0,1,0x75};for(int i=0;i<3;++i)if(!same(m+J[i].at-7,ask,8)||m[J[i].at+1]!=J[i].was){say("label: code not recognised, only the sheriffs have one");return;}
    for(int i=0;i<2;++i)if(m[C[i]]!=0xe8||*(int*)(m+C[i]+1)!=(int)(P(21244b0)-(C[i]+5))){say("label: text lookup not recognised, only the sheriffs have one");return;}
    for(int i=0;i<2;++i){u8*a=m+C[i]+1;if(!VirtualProtect(a,4,PAGE_EXECUTE_READWRITE,&o))return;*(int*)a=(int)(stub-(a+4));VirtualProtect(a,4,o,&x);FlushInstructionCache(GetCurrentProcess(),a,4);}
    for(int i=0;i<3;++i){u8*a=m+J[i].at+1;if(!VirtualProtect(a,1,PAGE_EXECUTE_READWRITE,&o))return;*a=J[i].now;VirtualProtect(a,1,o,&x);FlushInstructionCache(GetCurrentProcess(),a,1);}{static const u8 lost[]={0x33,0xd2,0x48,0x8b,0xcb,0xe8,0xa5,0x87,0xfa,0xff,0x48,0x8b,0x5c,0x24,0x30},stay[]={0xeb,0x08};hole=6;patch(m,P(36115f1),lost,sizeof lost,0,stay,2,"the label stays up during a search");labelOn=m[P(36115f1)]==0xeb;if(labelOn&&m[P(36115f1)-5]==0xe8)flashing=(u64)(m+P(36115f1)+*(int*)(m+P(36115f1)-4));}
    say("the police have a label over the health bar");}
void onTick(u64 module){
    static ULONGLONG next,first;static int lastLevel=-9,lastSeen=-9,said;static u64 lastState;clockStep();ULONGLONG t=GetTickCount64();tickThread=GetCurrentThreadId();
    {static int was;int k=keysNow();if(k&&!was)pressed=1;was=k;}
    if(inScript)return;if(canDress)wardrobe(module);if(canSweep)sweepHunts(module);if(canLabel)keepLabel(module);if(canCall)parishCalls(module);lull(q(module+0x20),q(module+0x28));if(canFoes)foes();boldTactics(module,policeLevel(module));if(canEars)ears();guns();joins();
    if(t<next)return;next=t+200;if(!first){first=t;say("police tick is running");}
    u64 b=q(module+0x20),e=q(module+0x28),z=0;int level=0,seen=0;float points=0;
    for(u64 p=b;p&&p<e&&p<b+64*8;p+=8){u64 c=q(p);u8 on=0;if(c&&rd(c+0x75,&on,1)&&on){z=c;break;}}
    if(z){rd(z+0x10,&level,4);rd(z+0x14,&seen,4);rd(z+0x18,&points,4);}
    if(level!=lastLevel||seen!=lastSeen){char m[120],*p=txt(m,"wanted level ");p=num(p,level);p=txt(p,seen?", seen, points ":", not seen, points ");num(p,points>=0&&points<1e6f?(int)points:-1);say(m);lastLevel=level;lastSeen=seen;}
    if(!luaPath[0]||t<first+5000)return;
    if(!sameThread()){if(!(said&1)){said|=1;char m[200],*p=txt(m,"scripts held back: police tick thread ");p=num(p,tickThread);p=txt(p,", script threads");for(int i=0;i<8&&threads[i];++i){*p++=' ';p=num(p,threads[i]);}say(m);}return;}
    if(!(said&2)){said|=2;say("scripts and police tick share one thread, good");}
    u64 L=q(q(BASE+MACHINE)+0xd0);if(L!=lastState){lastState=L;loaded=0;haveTick=0;stamp.dwLowDateTime=stamp.dwHighDateTime=0;}if(!L)return;
    if(reload()){loaded=1;say("running the script file");run(code,codeLen,"PoliceOverhaul");if(!footOk)run("PO_NOFOOT=true",14,"PoliceOverhaul");fetchTick();}
#ifdef DEV
    {static char o[4096];int n=loaded?once(o,sizeof o):0;if(n){say("running once.lua");run(o,(u32)n,"once");fetchTick();return;}}      // instead of this one PO_tick
#endif
    {float at[3];if(deskUntil&&lincolnAt(at))nearStation(at);else atStation=0;}
    if(loaded){int v[]={level,seen,points>=0&&points<1e6f?(int)points:0,(int)(t-first),pressed,(int)zoneCount,(int)zoneType,(int)zoneLevel,killed(),inParish(module),standing()};pressed=0;callTick(v,11);}}
// Crash notes: writes down where a serious fault happened (address in the exe, what it wanted to read, callers found on the stack). Changes nothing: the game's own handling goes on.
#define hex hexa
static volatile LONG faults;
#ifdef DEV
// The crash on the stunt jump of Sinclair (exe+179e85b): the game picks how detailed the parts of a person are drawn (0x17d0d90: r15 = the person's model, its parts +0x1a0 -> +0x48, part +8 = the model's
// file, its details +0xe8, 24 bytes each), and one of the files is gone. For the next time: which file, which part, whose. DEVELOPMENT ONLY.
// It can also break a few steps deeper (exe+6ba611, same chain), so every fault below 0x3598ebd is noted. There: rbx = the list of people (kept at the return address +8), r14 = the place in it (-0x20), the
// person's model = list +0x4180 +0x10 per place; part = pushed first by 0x179e850.
// Every person who appears is remembered (last 256), so the notes can say whose model it is.
char clothes[4000];static LONG notedClothes;
static struct{u64 man,fight;ULONGLONG at;int side,was;}born[256];static volatile LONG births_;
void remember(u64 man,int was){int k=(InterlockedIncrement(&births_)-1)&255;int side=0;rd(man+0x270,&side,4);born[k].man=man;born[k].at=ticks();born[k].side=side;born[k].was=was;}
static int holds(u64 a,int n,u64 v){u64 b[256];if(!rd(a,b,n*8))return -1;for(int i=0;i<n;++i)if(b[i]==v)return i*8;return -1;}
void whoseClothes(u64 sp,u64 fault){u64 A=0,R=0;for(int i=0;i<400&&!A;++i){u64 v=q(sp+8*i);if(v==BASE+P(3598ebd))A=sp+8*i;else if(!R&&v==BASE+P(17d0e68))R=sp+8*i;}if(!A||InterlockedExchange(&notedClothes,1))return;
    u64 list=q(A+8),place=(u32)q(A-0x20),man=q(list+0x4180+place*0x10),part=R?q(R-8):0,file=q(part+8);u32 all=0;rd(list+0xc178,&all,4);char*p=txt(clothes,"CLOTHES fault ");p=hex(p,fault);p=txt(p," place ");p=num(p,(int)place);p=txt(p," of ");p=num(p,(int)all);p=txt(p," model ");p=hex(p,man);
    int hit=0,n=births_<256?births_:256;for(int k=0;k<n;++k){u64 m=born[k].man,b[256];if(!m||!rd(m,b,sizeof b))continue;int at=-1,via=-1;for(int i=0;i<256&&at<0;++i){if(b[i]==man)at=i*8;else if(b[i]>0x10000&&b[i]<0x7ff000000000ull&&(b[i]&7)==0){int h=holds(b[i],64,man);if(h>=0){at=i*8;via=h;}}}
        if(at<0)continue;++hit;p=txt(p,"\r\n         WHO ");p=hex(p,m);p=txt(p," +");p=hex(p,at);if(via>=0){p=txt(p," +");p=hex(p,via);}p=txt(p," side ");p=num(p,born[k].side);p=txt(p," born as ");p=num(p,born[k].was);p=txt(p,", ");p=num(p,(int)((ticks()-born[k].at)/1000));p=txt(p," s ago");if(p>clothes+1100)break;}
    if(!hit)p=txt(p,"\r\n         WHO unknown");
    const struct{const char*n;u64 a;int k;}T[]={{"\r\n         file ",file,34},{"\r\n         part ",part,16},{"\r\n         model ",man,64},{"\r\n         its parts ",q(q(man+0x1a0)+0x48),16}};
    for(int i=0;i<4;++i){if(p>clothes+3900)break;p=txt(p,T[i].n);p=hex(p,T[i].a);*p++=':';for(int k=0;k<T[i].k&&p<clothes+3900;++k){*p++=' ';p=hex(p,q(T[i].a+8*k));}}*p=0;say(clothes);}
// Whoever is meant by a register or the stack is noted at every fault, because one of the crashes near the stunt jump (exe+22e0a80) came while a person was being made. A person is known by his brain
// (+0x130), whose first word points back at him. Side, how he was born and when, his model (+0x478), its parts, and the blueprint (+0xf8), from which the profile can be read afterwards. DEVELOPMENT ONLY.
char persons[6000];static LONG notedPersons;
void whoIsMeant(const u64*regs,int nr,u64 sp){u64 seen[3];int n=0;char*p=persons;*p=0;
    for(int i=0;i<nr+500&&n<3;++i){u64 v=i<nr?regs[i]:q(sp+8*(i-nr));if(v<0x10000||v>=0x7ff000000000ull||v&7)continue;int old=0;for(int k=0;k<n;++k)old|=seen[k]==v;if(old)continue;u64 b=q(v+0x130);if(!b||b&7||q(b)!=v)continue;
        seen[n++]=v;int side=0,k=0,c=births_<256?births_:256;rd(v+0x270,&side,4);p=txt(p,n>1?"\r\n         PERSON ":"PERSON ");p=hex(p,v);p=txt(p,i<nr?" register ":" stack ");p=num(p,i<nr?i:i-nr);p=txt(p," side ");p=num(p,side);
        for(k=0;k<c&&born[k].man!=v;++k){}if(k<c){p=txt(p," born as ");p=num(p,born[k].was);p=txt(p,", ");p=num(p,(int)((ticks()-born[k].at)/1000));p=txt(p," s ago");}else p=txt(p," not born yet");
        u64 m=q(v+0x478),l=q(m+0x48),e=q(m+0x50);p=txt(p,"\r\n         model ");p=hex(p,m);p=txt(p," parts ");p=num(p,l&&e>=l?(long long)((e-l)/8):-1);*p++=':';for(int j=0;j<14&&l+8*j<e&&p<persons+5600;++j){u64 t=q(l+8*j);*p++=' ';p=hex(p,t);*p++='>';p=hex(p,q(t));*p++='>';p=hex(p,q(q(t+8)));}
        u64 d=q(v+0xf8);p=txt(p,"\r\n         blueprint ");p=hex(p,d);*p++=':';for(int j=0;j<48&&p<persons+5600;++j){*p++=' ';p=hex(p,q(d+8*j));}if(p>persons+5000)break;}
    *p=0;if(n)say(persons);else say("no person near this fault");}
#else
void remember(u64 man,int was){(void)man;(void)was;}
#endif
static LONG WINAPI onFault(EXCEPTION_POINTERS*e){
    DWORD c=e->ExceptionRecord->ExceptionCode;if(c!=0xC0000005&&c!=0xC000001D&&c!=0xC0000094&&c!=0xC00000FD&&c!=0xC0000409&&c!=0x80000003)return EXCEPTION_CONTINUE_SEARCH;
    if(InterlockedIncrement(&faults)>25)return EXCEPTION_CONTINUE_SEARCH;
    static char b[900];char*p=txt(b,"FAULT ");u64 ip=e->ContextRecord->Rip,sp=e->ContextRecord->Rsp;p=hex(p,c);p=txt(p," at ");if(ip>=BASE&&ip<BASE+0x7000000){p=txt(p,"exe+");p=hex(p,ip-BASE);}else p=hex(p,ip);
    if(c==0xC0000005&&e->ExceptionRecord->NumberParameters>1){p=txt(p,e->ExceptionRecord->ExceptionInformation[0]?" writing ":" reading ");p=hex(p,e->ExceptionRecord->ExceptionInformation[1]);}
    p=txt(p,GetCurrentThreadId()==tickThread?", script thread, callers":", another thread, callers");
    for(int i=0,n=0;i<220&&n<14;++i){u64 v=q(sp+8*i);if(v>=BASE+0x1000&&v<BASE+0x4900000){*p++=' ';p=hex(p,v-BASE);++n;}}
    say(b);if(inScript){u64 L=q(q(BASE+MACHINE)+0xd0),t=q(L+0x48);p=txt(b,"  the plugin was in a script; stack top ");p=hex(p,t);p=txt(p," base ");p=hex(p,q(L+0x50));p=txt(p," end ");p=hex(p,q(L+0x58));p=txt(p," topmost kind ");p=hex(p,q(t-16)&15);p=txt(p," threads seen ");for(int i=0;i<8&&threads[i];++i){p=hex(p,threads[i]);*p++=' ';}*p=0;say(b);}
#ifdef DEV
    if(c==0xC0000005)whoseClothes(sp,ip-BASE);if(!InterlockedExchange(&notedPersons,1)){CONTEXT*r=e->ContextRecord;u64 g[]={r->Rax,r->Rbx,r->Rcx,r->Rdx,r->Rsi,r->Rdi,r->Rbp,r->R8,r->R9,r->R10,r->R11,r->R12,r->R13,r->R14,r->R15};whoIsMeant(g,15,sp);}
#endif
    return EXCEPTION_CONTINUE_SEARCH;}
u64 goTick,goPcall;
// Every register that can hold an argument is kept, then the function's own first instructions run.
__asm__(".globl tickEntry\ntickEntry:\n push %rcx\n push %rdx\n push %r8\n push %r9\n push %rax\n sub $0x60,%rsp\n movups %xmm0,0x20(%rsp)\n movups %xmm1,0x30(%rsp)\n movups %xmm2,0x40(%rsp)\n movups %xmm3,0x50(%rsp)\n call onTick\n"
    " movups 0x20(%rsp),%xmm0\n movups 0x30(%rsp),%xmm1\n movups 0x40(%rsp),%xmm2\n movups 0x50(%rsp),%xmm3\n add $0x60,%rsp\n pop %rax\n pop %r9\n pop %r8\n pop %rdx\n pop %rcx\n push %rbp\n push %rsi\n push %r13\n jmp *goTick(%rip)\n");
__asm__(".globl pcallEntry\npcallEntry:\n push %rcx\n push %rdx\n push %r8\n push %r9\n sub $0x28,%rsp\n call sawPcall\n add $0x28,%rsp\n pop %r9\n pop %r8\n pop %rdx\n pop %rcx\n jmp *goPcall(%rip)\n");
extern void tickEntry(void),pcallEntry(void);
static int jump(u8*at,u8*to){DWORD o,x;long long d=to-(at+5);if(at<(u8*)BASE+0x1000||d!=(int)d||!VirtualProtect(at,5,PAGE_EXECUTE_READWRITE,&o))return 0;at[0]=0xe9;*(int*)(at+1)=(int)d;VirtualProtect(at,5,o,&x);FlushInstructionCache(GetCurrentProcess(),at,5);return 1;}
// Exceptions for policemen in the game's code, taken out. Each place is compared first; an unknown one is left alone.
static void patch(u8*m,u32 at,const u8*w,int n,int k,const u8*to,int len,const char*what){int h=hole;hole=-1;DWORD o,x;static char b[160];char*p;u8*a=m+at+k;
    if(!(h<0?same(m+at,w,n):sameBut(m+at,w,n,h))||!VirtualProtect(a,len,PAGE_EXECUTE_READWRITE,&o)){p=txt(b,"code not recognised, left alone: ");txt(p,what);say(b);return;}
    for(int i=0;i<len;++i)a[i]=to[i];VirtualProtect(a,len,o,&x);FlushInstructionCache(GetCurrentProcess(),a,len);say(what);}
// Wanted zones made by a mission: all three forms of game.police:ZoneCreate call 0x361ba40(module, position, type 1 = Red, level, yes/no). The three calls are led past a counter; registers and stack stay as they are.
u64 goZone;extern void zoneEntry(void);
__asm__(".globl zoneEntry\nzoneEntry:\n mov %r8d,zoneType(%rip)\n mov %r9d,zoneLevel(%rip)\n lock incl zoneCount(%rip)\n jmp *goZone(%rip)\n");
static void countZones(u8*m,u8*stub){const u32 at[]={P(35f7b09),P(35f7c1d),P(35f7cd3)};DWORD o,x;goZone=BASE+P(361ba40);
    for(int i=0;i<3;++i)if(m[at[i]]!=0xe8||*(int*)(m+at[i]+1)!=(int)(P(361ba40)-(at[i]+5))){say("mission zones: code not recognised, left alone");return;}
    for(int i=0;i<3;++i){u8*a=m+at[i];if(!VirtualProtect(a,5,PAGE_EXECUTE_READWRITE,&o))return;*(int*)(a+1)=(int)(stub-(a+5));VirtualProtect(a,5,o,&x);FlushInstructionCache(GetCurrentProcess(),a,5);}
    say("mission zones are counted");}
// THROWING A DRIVER OUT. Every seat of a car has an action E_AA_THROW_FROM_CAR; its check 0x2f36730(action, person, strict) ends in 0x2ef7170, which refuses everybody but the player (person+0x18 == 9). So an officer is always refused,
// although the game's AI knows the order. The matching check of the remake (0x2648aa0) has no such rule. Lifted only while the script asks for it ("[throw 1]") and only if Lincoln himself sits there; everybody else gets the game's own answer.
u64 goThrow;extern int throwOrig(u8*,u8*,int);
__asm__(".globl throwOrig\nthrowOrig:\n mov %rbx,8(%rsp)\n jmp *goThrow(%rip)\n");
int throwCheck(u8*act,u8*who,int strict){
    if(!throwUntil||!who||who[0x18]==9||ticks()>throwUntil)return throwOrig(act,who,strict);
    u64 car=((u64(*)(u8*))(BASE+P(2127e60)))(act),seat=0,man=0;u32 n=*(u32*)(act+0xd0),a=0,b=0;u8 kind=0,flag=0;if(car)seat=q(q(car+0xf8)+8ull*n);if(seat){man=q(seat);rd(seat+0x54,&flag,1);}
    if(man){rd(man+0x18,&kind,1);rd(man+0x270,&a,4);}rd((u64)who+0x270,&b,4);int own=throwOrig(act,who,strict)&255,busy=-1;
    if(kind==9)busy=((int(*)(u64))q(q(man)+0x3d8))(man)&255;
    if(InterlockedIncrement(&throwTold)<=6){static char m[260];char*p=txt(m,"throw check: seat ");p=num(p,n);p=txt(p,", driver kind ");p=num(p,kind);p=txt(p,", sides ");p=num(p,b);p=txt(p," against ");p=num(p,a);p=txt(p,", seat flag ");p=num(p,flag);p=txt(p,", busy ");p=num(p,busy);p=txt(p,", strict ");p=num(p,strict&255);p=txt(p,", active ");p=num(p,who[0x1c]&1);p=txt(p,", the game says ");num(p,own);say(m);}
    return own||(kind==9&&n==0);}
// The victim's side, 0x350cbe0: a thrown NPC gets Car_Carjack_Def, a thrown PLAYER only the request to leave the car (jne at 0x350cd27). It never happens in the unchanged game, because nobody but the player is allowed to throw. The remake treats him like an NPC, controls locked.
// 0x34bd758 keeps the seat for the local player, meant for the player as thrower; left out if he is the one who was thrown out (person in rsi+0x28). The remake has both repairs, and clears all 8 bytes at 0x34a52f7 (next phase after the throw).
u64 goSeat;extern void seatEntry(void);
__asm__(".globl seatEntry\nseatEntry:\n cmp 0x28(%rsi),%r8\n je 1f\n jmp *goSeat(%rip)\n1: ret\n");
static void victim(u8*m,u8*stub){
    static const u8 v[]={0x80,0x7e,0x18,0x09,0x75,0x21,0x48,0x8b,0x9e,0x48,0x04,0,0},jmp[]={0xeb},c[]={0x4c,0x89,0x65,0xbf,0x44,0x89,0x65,0xc7,0x48,0x8d,0x05},wide[]={0x4c},t[]={0x4c,0x8b,0xc0,0x41,0xb1,0x01,0x41,0x8b,0x56,0x10,0x48,0x8b,0xcb,0xe8};
    patch(m,P(350cd23),v,sizeof v,4,jmp,1,"a thrown out Lincoln gets the thrown out animation");
    patch(m,P(34a52f3),c,sizeof c,4,wide,1,"the phase after a throw starts at nothing");
    u8*a=m+P(34bd758);DWORD o,x;goSeat=BASE+P(35770c0);if(!same(m+P(34bd74b),t,sizeof t)||*(int*)(a+1)!=(int)(P(35770c0)-P(34bd75d))||!VirtualProtect(a,5,PAGE_EXECUTE_READWRITE,&o)){say("seat after a throw: code not recognised, left alone");return;}
    *(int*)(a+1)=(int)(stub-(a+5));VirtualProtect(a,5,o,&x);FlushInstructionCache(GetCurrentProcess(),a,5);}
// "Where is this person?" (0x34c94b0) takes the place of his SEAT as long as his car state is on (+0x34 == 1), seat number at +0x19c. Who throws a driver out is in that state without a seat, -1: the list of
// seats was read at -1 and the game crashed (exe+35660c3). Only a thrower who is not the player gets there, so the unchanged game never does. -1 now means what it means everywhere else: no seat, his own
// place counts. The list function behind it answers -1 like a missing seat.
u64 goSeatA,goSeatB,goPrevA,goPrevB,goListA,goListB;extern void seatNow(void),seatPrev(void),seatList(void);
__asm__(".globl seatNow\nseatNow:\n cmpl $1,0x34(%rdx)\n jne 1f\n cmpl $-1,0x19c(%rdx)\n je 1f\n jmp *goSeatA(%rip)\n1: jmp *goSeatB(%rip)\n"
    ".globl seatPrev\nseatPrev:\n cmpl $1,0x34(%rcx)\n jne 1f\n cmpl $-1,0x19c(%rcx)\n je 1f\n jmp *goPrevA(%rip)\n1: jmp *goPrevB(%rip)\n"
    ".globl seatList\nseatList:\n cmpl $-1,%edx\n je 1f\n cmpb $0,0x20(%rcx)\n je 1f\n jmp *goListA(%rip)\n1: jmp *goListB(%rip)\n");
static void noSeat(u8*m,u8*stub){const struct{u32 at;u8 is[6];}w[3]={{P(34c94f4),{0x83,0x7a,0x34,0x01,0x75,0x3c}},{P(34c9621),{0x83,0x79,0x34,0x01,0x75,0x58}},{P(35660b0),{0x80,0x79,0x20,0,0x74,0x1b}}};
    static void(*const f[3])(void)={seatNow,seatPrev,seatList};static u64*const go[6]={&goSeatA,&goSeatB,&goPrevA,&goPrevB,&goListA,&goListB};
    for(int i=0;i<3;++i)if(!same(m+w[i].at,w[i].is,6)){say("person without a seat: code not recognised, nobody is thrown out");throwFits=0;return;}
    for(int i=0;i<3;++i){u8*t=stub+32*i;static const u8 hop[]={0xff,0x25,0,0,0,0};memcpy(t,hop,6);*(void(**)(void))(t+6)=f[i];*go[2*i]=BASE+w[i].at+6;*go[2*i+1]=BASE+w[i].at+6+w[i].is[5];}
    throwFits=1;}
static int noSeatOn(u8*m,u8*stub){const u32 at[]={P(34c94f4),P(34c9621),P(35660b0)};if(!throwFits)return 0;for(int i=0;i<3;++i)if(!jump(m+at[i],stub+32*i)){throwFits=0;return 0;}say("a thrower without a seat has a place");return 1;}
// THE CAR DOOR. The carjacking clip carries a door bone and the times between which the hand holds the door; the game turns the car's door after it (0x34cc990), but only in phase 2, getting in (0x351f35f:
// cmp phase, 2). The player who throws somebody out also gets in and is in phase 2; everybody else would be in phase 6, only throwing, where the door was forgotten: nobody ever got there. Now phase 6 does
// the same. The clip begins with the door open already, so by itself it snaps from 0 to 57 degrees.
u64 goPhase2,goPhaseN;extern void phaseEntry(void);
__asm__(".globl phaseEntry\nphaseEntry:\n cmp $2,%r9d\n jne 1f\n jmp *goPhase2(%rip)\n1: cmp $6,%r9d\n jne 2f\n sub $0x20,%rsp\n mov %r14,%rcx\n call followDoor\n add $0x20,%rsp\n mov 0x1a0(%r14),%r9d\n2: jmp *goPhaseN(%rip)\n");
void followDoor(u8*st){static u64 who;static int most;u64 man=*(u64*)(st+0x28),car=*(u64*)(st+0x188),step=*(u64*)(st+0x1a8),end=*(u64*)(st+0x1b0);
    if(!man||!car||*(u8*)(man+0x18)==9||!step||end<=step||(*(int*)step!=5&&*(int*)step!=2)||!*(u64*)(st+0x38))return;int seat=*(int*)(step+0x10);if(seat<0||seat>7)return;
    ((void(*)(u64,u64,int,u8*,int))(BASE+P(34cc990)))(man,car,seat,st+0x38,2);
    int door=((int(*)(u64,int))(BASE+P(35646c0)))(car,seat);if(door<0)return;int now=(int)(((float(*)(u64,int))(BASE+P(35646a0)))(car,door)*57.29578f);
    if(who!=man+*(u32*)(st+0x38)){who=man+*(u32*)(st+0x38);most=-1;}if(now/20>most){most=now/20;char m[80],*p=txt(m,*(int*)step==2?"opens the car door: ":"car door follows the hand: ");p=num(p,now);txt(p," degrees");say(m);}}
// So a closed door is opened first, as the remake does (0x2c6881b) and as the game does for people who want to get in (0x34f88b6: step 2, Car_Open_Door, clip male_nw_car_open_door_and_enter, hand on the door from frame 10 to 30): the same test and step in front of step 5,
// at both places that ask for it: phase 6 (0x34cb05b, state in rdi) and 0x34f889f (state in rsi).
u64 goDoorA,goDoorB;extern void doorA(void),doorB(void);
__asm__(".globl doorA\ndoorA:\n sub $0x20,%rsp\n mov %rdi,%rcx\n call openDoor\n add $0x20,%rsp\n mov $5,%edx\n jmp *goDoorA(%rip)\n"
    ".globl doorB\ndoorB:\n sub $0x20,%rsp\n mov %rsi,%rcx\n call openDoor\n add $0x20,%rsp\n mov $1,%r9d\n mov $5,%edx\n jmp *goDoorB(%rip)\n");
void openDoor(u8*st){u64 man=*(u64*)(st+0x28),car=*(u64*)(st+0x188),act=*(u64*)(st+0x190);if(!man||!car||!act||*(u8*)(man+0x18)==9)return;int seat=*(int*)(act+0xd0);
    if(!(((int(*)(u64,int))(BASE+P(3561110)))(car,seat)&255))return;
    int state=((int(*)(u64,int,int))(BASE+P(35646f0)))(car,seat,1),door=((int(*)(u64,int))(BASE+P(35646c0)))(car,seat);float open=((float(*)(u64,int))(BASE+P(35646a0)))(car,door)*57.29578f;
    int first=!state||((((int(*)(u64,int))(BASE+P(3568cc0)))(car,door)&255)&&!(open>35.f));
    if(first)((void(*)(u8*,int,int,int))(BASE+P(34a52a0)))(st,2,seat,0);
    char m[120],*p=txt(m,"car door: state ");p=num(p,state);p=txt(p,", open ");p=num(p,(int)open);p=txt(p,first?" degrees, opened first":" degrees, left as it is");say(m);}
static void doors(u8*m,u8*stub){static const u8 a[]={0x45,0x8b,0x8e,0xa0,0x01,0,0,0x41,0x83,0xf9,0x02,0x0f,0x85,0x04,0x04,0,0},a5[]={0xba,0x05,0,0,0,0x48,0x8b,0x87,0x90,0x01,0,0,0x44,0x8b,0x80,0xd0},b5[]={0x44,0x0f,0xb6,0xca,0xba,0x05,0,0,0,0xe9},hop[]={0xff,0x25,0,0,0,0};
    if(!throwFits||!same(m+P(351f358),a,sizeof a)||!same(m+P(34cb05b),a5,sizeof a5)||!same(m+P(34f889b),b5,sizeof b5)){say("car door: code not recognised, stays closed");return;}
    goPhase2=BASE+P(351f369);goPhaseN=BASE+P(351f76d);memcpy(stub,hop,6);*(void(**)(void))(stub+6)=phaseEntry;goDoorA=BASE+P(34cb060);goDoorB=BASE+P(34f9122);memcpy(stub+32,hop,6);*(void(**)(void))(stub+38)=doorA;memcpy(stub+64,hop,6);*(void(**)(void))(stub+70)=doorB;}
static void doorsOn(u8*m,u8*stub){if(goPhase2&&jump(m+P(351f35f),stub)&&jump(m+P(34cb05b),stub+32)&&jump(m+P(34f889f),stub+64))say("officers open the car door when they throw somebody out");}
static void rampage(u8*m){static const u8 a[]={0x48,0x89,0x5c,0x24,0x10,0x57,0x48,0x83,0xec,0x20,0x48,0x8b,0x99,0x08,0x01,0,0},b[]={0x48,0x8b,0xc4,0x48,0x83,0xec,0x58,0x48,0x89,0x58,0x10},c[]={0x48,0x89,0x5c,0x24,0x10,0x48,0x89,0x6c,0x24,0x18,0x48,0x89,0x74,0x24,0x20,0x57,0x48,0x83,0xec,0x30},d[]={0x8b,0x44,0x24,0x28,0x44,0x8b,0xd2,0x8b,0x51,0x08};
    lullFits=same(m+P(3607110),a,sizeof a)&&same(m+P(3616950),b,sizeof b)&&same(m+P(3616ac0),c,sizeof c);foesFit=same(m+P(7a0fb0),d,sizeof d);say(lullFits?"rampages can end":"rampages: code not recognised, left alone");if(!foesFit)say("police and gangsters: code not recognised, left alone");}
static void throwing(u8*m,u8*stub){static const u8 w[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57,0x48,0x83,0xec,0x20,0x41,0x0f,0xb6,0xe8,0x48,0x8b,0xfa,0x48,0x8b,0xf1};
    goThrow=BASE+P(2f36735);if(!same(m+P(2f36730),w,sizeof w)||!jump(m+P(2f36730),stub)){say("throwing a driver out: code not recognised, left alone");return;}say("officers can throw Lincoln out of his car when the script asks");}
static void exceptions(u8*m){
    // Weapon drop. When a person loses his weapon the game asks "is this a policeman?" (0x3569530: AI type at +0x270 == 4) and then only takes it away (0x3436eb0) instead of dropping it (0x3436360). The branch at 0x344417a goes.
    static const u8 d[]={0x41,0xb0,0x01,0x48,0x8b,0xcb,0x84,0xc0,0x75,0x09,0x33,0xd2,0xe8,0xdd,0x21,0xff,0xff,0xeb,0x0b},nop[]={0x90,0x90};
    patch(m,P(3444172),d,sizeof d,8,nop,2,"police drop their weapons");
    // Lethal takedowns (function 0x34f4350: option on and knife unlocked -> descriptor Knife, else NoKnife). Before that: Pedestrian -> no, bounty_target -> no, Police without the tag sheriff -> no. Only the last question is skipped: je 0x34f4428 becomes jmp.
    static const u8 l[]={0x84,0xc0,0x74,0x22,0x48,0x8b,0x07,0x4c,0x8d,0x05,0x88,0x8c,0x40,0x03},jmp[]={0xeb};
    hole=10;patch(m,P(34f4402),l,sizeof l,2,jmp,1,"lethal takedowns work on police");}
// The game is the program this plugin is loaded into, whatever its file is called: players rename the exe for another graphics driver profile. Which version it is, start() decides by comparing code.
static u8*gameExe(void){u8*m=(u8*)GetModuleHandleW(0);if(!m)return 0;const IMAGE_NT_HEADERS64*h=(const void*)(m+((const IMAGE_DOS_HEADER*)m)->e_lfanew);return h->OptionalHeader.Magic==0x20b&&h->OptionalHeader.SizeOfImage>=0x6000000?m:0;}
// Loaded once per process. The mark holds the process number: a game started by another program with this plugin would inherit a plain mark and stay off without a word.
static int second(void){WCHAR now[12],had[12]={0};DWORD id=GetCurrentProcessId();int i=0,j=0;do now[i++]=(WCHAR)('0'+id%10);while(id/=10);now[i]=0;GetEnvironmentVariableW(L"POLICEOVERHAUL_LOADED",had,12);while(j<=i&&now[j]==had[j])++j;if(j>i)return 1;SetEnvironmentVariableW(L"POLICEOVERHAUL_LOADED",now);return 0;}
// NO STRICT CHECK OF THE VERSION, it only has to make sure the plugin can hook where needed: in a program that is none of the known ones every place is looked for by its code (signs.h). A sign counts only if
// it is there exactly once. What is not found is left alone by the part that needs it; without a place that is used directly (must & 1) the plugin does nothing at all, because it would crash the game. One
// pass over the code: four rare bytes of every piece first, then the whole piece.
#define SIGNS (int)(sizeof signs/sizeof*signs)
static int search(u8*m){static u8 may[8192];static short head[256],next[SIGNS];static u8 hits[SIGNS];static u32 at[SIGNS];u32 text=0,size=0;const IMAGE_NT_HEADERS64*h=(const void*)(m+((const IMAGE_DOS_HEADER*)m)->e_lfanew);const IMAGE_SECTION_HEADER*c=IMAGE_FIRST_SECTION(h);u32 image=h->OptionalHeader.SizeOfImage;
    for(int i=0;i<h->FileHeader.NumberOfSections;++i)if(same(c[i].Name,(const u8*)".text",6)){text=c[i].VirtualAddress;size=c[i].Misc.VirtualSize;}if(!text||size<0x1000||text+size>image)return SIGNS;
    ULONGLONG t0=GetTickCount64();for(int i=0;i<256;++i)head[i]=-1;for(int i=0;i<SIGNS;++i){const u8*k=(const u8*)signs[i].code+signs[i].key;u32 w=k[0]|k[1]<<8;may[w>>3]|=1<<(w&7);u32 b=(k[0]*31+k[1])&255;next[i]=head[b];head[b]=(short)i;}
    for(const u8*p=m+text,*e=p+size-4;p<e;++p){u32 w=p[0]|p[1]<<8;if(!(may[w>>3]>>(w&7)&1))continue;for(int i=head[(p[0]*31+p[1])&255];i>=0;i=next[i]){const Sign*g=&signs[i];const u8*d=(const u8*)g->code,*a=p-g->key;if(*(const u32*)p!=*(const u32*)(d+g->key)||a<m+text||a+g->n>m+text+size)continue;
        int k=0;while(k<g->n&&(g->fixed[k]=='0'||a[k]==d[k]))++k;if(k==g->n&&hits[i]<2){++hits[i];at[i]=(u32)(a-m);}}}
    int lost=0,stop=0;char b[200],*o;for(int i=0;i<SIGNS;++i){const Sign*g=&signs[i];u32 v=0;if(hits[i]==1){if(g->at<0)v=at[i]+g->off;else{v=at[i]+g->at+g->off+*(const int*)(m+at[i]+g->at)+g->plus;if(g->must&2)v=v+8<text+size&&m[v]==0x48&&m[v+1]==0x8b&&m[v+2]==5?v+7+*(const int*)(m+v+3):0;}if(v>=image)v=0;}
        places_[g->place][FOUND]=v;if(!v){++lost;if(g->must&1)++stop;o=txt(b,g->must&1?"needed and not found: ":"not found: ");o=hexa(o,places_[g->place][GOG_OR_FIRST]);o=txt(o,hits[i]?", there more than once":"");say(b);}}
    o=txt(b,"places found: ");o=num(o,SIGNS-lost);o=txt(o," of ");o=num(o,SIGNS);o=txt(o,", milliseconds: ");num(o,(long long)(GetTickCount64()-t0));say(b);return stop;}
static void start(void){
    static const u8 a[]={0x40,0x55,0x56,0x41,0x55,0x48,0x8d,0x6c,0x24,0xb9,0x48,0x81,0xec,0xa0,0,0,0,0x48,0x8b,0xf1},b[]={0xe9,0xeb,0x16,0,0},c[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57,0x48,0x83,0xec,0x30,0x49,0x8b,0xf9};
    u8*m=gameExe();
    if(!m)return;int known=0,look=1;gameBase=(u64)m;
#ifdef DEV
    {WCHAR w[4];if(GetEnvironmentVariableW(L"PO_SEARCH",w,4))look=0;}      // the offline checks: as if no version were known
#endif
    u32 image=((IMAGE_NT_HEADERS64*)(m+((IMAGE_DOS_HEADER*)m)->e_lfanew))->OptionalHeader.SizeOfImage;
    if(look&&image>=0x7000000)for(edition=0;edition<FOUND;++edition)if(same(m+TICK,a,sizeof a)&&same(m+PCALL,b,sizeof b)&&same(m+LOADBUF,c,sizeof c)){known=1;break;}
    if(!known&&image>=0x1000000){edition=FOUND;say("not one of the known versions, looking for every place by its code");known=!search(m)&&same(m+TICK,a,sizeof a)&&same(m+LOADBUF,c,sizeof c);}
    if(!known){edition=0;
#ifdef DEV
        {WCHAR w[4]={0};GetEnvironmentVariableW(L"PO_STEAM",w,4);if(w[0]>='1'&&w[0]<'0'+FOUND)edition=w[0]-'0';}      // the offline checks lay the program into a test program: they say which one it is
#endif
        say("The plugin did not find its way in this version of the game. Nothing was changed.");return;}
#ifdef DEV
    if(edition==FOUND)for(int v=0;v<FOUND;++v){int d=0;for(int i=0;i<SIGNS;++i)d+=places_[i][v]!=places_[i][FOUND];char n[120],*o=txt(n,"found places that differ from the list of ");o=txt(o,editionName[v]);o=txt(o,": ");num(o,d);say(n);}
#endif
    say(editionName[edition]);
    u8*s=0;u32 size=((IMAGE_NT_HEADERS64*)(m+((IMAGE_DOS_HEADER*)m)->e_lfanew))->OptionalHeader.SizeOfImage;
    for(u64 at=(BASE+size+0xffff)&~0xffffull;!s&&at<BASE+0x70000000;at+=0x10000)s=VirtualAlloc((void*)at,8192,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);      // first page code, second page numbers
    if(!s){say("No memory near the game's code. Nothing was changed.");return;}
    static const u8 hop[]={0xff,0x25,0,0,0,0};DWORD o;goTick=BASE+TICK+5;goPcall=BASE+PCALL2;
    memcpy(s,hop,6);*(void**)(s+6)=(void*)tickEntry;memcpy(s+32,hop,6);*(void**)(s+38)=(void*)pcallEntry;memcpy(s+64,hop,6);*(void**)(s+70)=(void*)zoneEntry;memcpy(s+96,hop,6);*(void**)(s+102)=(void*)throwCheck;memcpy(s+416,hop,6);*(void**)(s+422)=(void*)tagFor;memcpy(s+448,hop,6);*(void**)(s+454)=(void*)boats;memcpy(s+480,hop,6);*(void**)(s+486)=(void*)friendEntry;memcpy(s+512,hop,6);*(void**)(s+518)=(void*)huntState;memcpy(s+544,hop,6);*(void**)(s+550)=(void*)findText;memcpy(s+576,hop,6);*(void**)(s+582)=(void*)startHunt;{static const u8 first[]={0x44,0x88,0x4c,0x24,0x20};memcpy(s+608,first,5);memcpy(s+613,hop,6);*(u64*)(s+619)=BASE+P(3616fa5);goHunt=(u64)(s+608);static const u8 pass[]={0x48,0x85,0xc9,0x75,0x01,0xc3,0x48,0x89,0x5c,0x24,0x18};memcpy(s+640,pass,11);memcpy(s+651,hop,6);*(u64*)(s+657)=BASE+P(3609665);memcpy(s+704,hop,6);*(void**)(s+710)=(void*)bornAs;{static const u8 z[]={0x48,0x8b,0xcf,0x8b,0x94,0x24,0x88,0,0,0,0xff,0x15,0x17,0,0,0,0x89,0x44,0x24,0x20,0x48,0x8b,0x44,0x24,0x40};memcpy(s+736,z,25);memcpy(s+761,hop,6);*(u64*)(s+767)=BASE+P(3419959);*(void**)(s+775)=(void*)zoneKind;}{static const u8 z[]={0x51,0x48,0x83,0xec,0x20,0xff,0x15,0x1f,0,0,0,0x48,0x83,0xc4,0x20,0x59,0x8b,0xd0,0x48,0x83,0xec,0x28,0x3b,0x91,0xc8,0x04,0,0};memcpy(s+800,z,28);memcpy(s+828,hop,6);*(u64*)(s+834)=BASE+P(387ed0a);*(void**)(s+842)=(void*)policeNote;}memcpy(s+864,hop,6);*(void**)(s+870)=(void*)footman;{static const u8 first[]={0x48,0x8b,0xc4,0x4c,0x89,0x48,0x20};memcpy(s+896,first,7);memcpy(s+903,hop,6);*(u64*)(s+909)=BASE+P(3607ba7);goGroup=(u64)(s+896);memcpy(s+928,hop,6);*(void**)(s+934)=(void*)sendGroup;memcpy(s+976,hop,6);*(void**)(s+982)=(void*)reserveOf;memcpy(s+1008,hop,6);*(void**)(s+1014)=(void*)reloadGun;}}memcpy(s+128,hop,6);*(void**)(s+134)=(void*)seatEntry;noSeat(m,s+160);doors(m,s+256);VirtualProtect(s,4096,PAGE_EXECUTE_READ,&o);
    if(!jump(m+PCALL,s+32)||!jump(m+TICK,s)){say("Could not be applied completely.");return;}
    AddVectoredExceptionHandler(1,onFault);
    canDress=HAVE(P(71ca40),P(68f22f0));canLabel=HAVE(P(35acf00),P(35b9da0));canCall=HAVE(P(361ba40));canSweep=HAVE(P(36029f0));canEars=HAVE(P(68f22f0),P(6925748));canFoes=HAVE(P(7a0fb0),P(68d3658));
    if(!canDress)say("not possible in this version: the sheriff's cars");if(!canLabel)say("not possible in this version: label kept up");if(!canEars)say("not possible in this version: witnesses of shots");if(!canFoes)say("not possible in this version: police against gangsters");
#define PART(what,places,go) if(HAVE places){go;}else say("not possible in this version: " what)
    exceptions(m);PART("mission zones",(P(361ba40)),countZones(m,s+64));PART("pulled out of the car",(P(2127e60),P(2f36735)),throwing(m,s+96));PART("seat after a throw",(P(35770c0)),victim(m,s+128));noSeatOn(m,s+160);
    PART("the car door is opened",(P(34a52a0),P(34cb060),P(34cc990),P(34f9122),P(351f369),P(351f76d),P(3561110),P(35646a0),P(35646c0),P(35646f0),P(3568cc0)),doorsOn(m,s+256));
    PART("rampages with an end",(P(3607110),P(3616950),P(3616ac0)),rampage(m));PART("dispatcher",(P(360b4c5)),reports(m,s+416));PART("police boats at the shore",(P(3618fb0)),boating(m,s+448));PART("shots out of cars",(P(322ca10)),passengers(m));places(m);callers(m,(float*)(s+4096));
    PART("shots of friends",(P(3115d48),P(3115d55),P(3115d9b)),friends(m,s+480));PART("calls in the parish",(P(361ba40)),huntQuestion(m,s+512));PART("hunts in the parish",(P(1970e10),P(3616fa5)),huntStarts(m,s+576));gangTeams(m);PART("crews of cars",(P(327de6b)),lostCrew(m));PART("empty hunts",(P(3609665)),emptyHunt(m,s+640));
    PART("deputies as police",(P(2f0a3d0),P(30bf940),P(6733eb8),P(35687b0)),births(m,s+704));PART("police property",(P(3419959)),zoneKinds(m,s+736));PART("note of a zone",(P(387ed0a)),zoneNote(m,s+800));PART("deputies on foot",(P(36f9020),P(36f9170)),footmen(m,s+864));
    PART("roadblocks",(P(3607ba7),P(50f7738)),roadblocks(m,s+928));PART("ammo in whole magazines",(P(33a162d)),magazines(m,s+976));if(realReload){PART("realistic reload",(P(339fbc0),P(2eb3e00),P(33a1a40),P(366ef30),P(3436cc0)),reloading(m,s+1008));}PART("tactics near gangsters",(P(325a510),P(690c4f0)),boldness(m));PART("label",(P(21244b0)),cityLabel(m,s+544));
    say("active");}
BOOL WINAPI DllMainCRTStartup(HINSTANCE h,DWORD why,LPVOID r){(void)r;
    if(why==DLL_PROCESS_ATTACH){DisableThreadLibraryCalls(h);if(!gameExe()||second())return TRUE;
        static WCHAR ini[MAX_PATH+32];DWORD n=GetModuleFileNameW(h,ini,MAX_PATH),k;while(n&&ini[n-1]!='\\')--n;const WCHAR*a=L"PoliceOverhaul.ini";k=n;while((ini[k++]=*a++)){}
        GetPrivateProfileStringW(L"PoliceOverhaul",L"Folder",L"",dir,MAX_PATH,ini);if(!dir[0]){for(k=0;k<n;++k)dir[k]=ini[k];dir[n?n-1:0]=0;}
        for(k=0;dir[k];++k)logPath[k]=luaPath[k]=dir[k];n=k;a=L"\\PoliceOverhaul.log";while((logPath[k++]=*a++)){}a=L"\\PoliceOverhaul.lua";k=n;while((luaPath[k++]=*a++)){}
        {static WCHAR old[MAX_PATH+40];for(k=0;logPath[k];++k)old[k]=logPath[k];a=L".previous";while((old[k++]=*a++)){}MoveFileExW(logPath,old,MOVEFILE_REPLACE_EXISTING);}      // the last session's log is kept: it names a crash
        DeleteFileW(logPath);say("Police Overhaul " VERSION);realReload=GetPrivateProfileIntW(L"PoliceOverhaul",L"RealisticReload",0,ini)==1;start();logAll=GetPrivateProfileIntW(L"PoliceOverhaul",L"Log",LOGS,ini);}
    return TRUE;}

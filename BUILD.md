# Building Police Overhaul from source

## Checking the plugin (PoliceOverhaul.asi)

One C file, one script, no libraries besides Windows' own:

    mods/police-plugin/src/policeoverhaul.c
    mods/police-plugin/src/build.sh

`build.sh` needs clang, lld and Wine's development files (Linux). The build is reproducible: with the same compiler version, the same source gives the same file, byte for byte, so its checksum can be compared with the one in the download.

**Why a scanner may flag it.** The plugin does things that malware also does, for harmless reasons:

| What a scanner sees | Where | Why |
|---|---|---|
| Changes program code in memory (`VirtualProtect`, `VirtualAlloc`) | `start`, `jump`, `patch`, `countZones` | Hooks the game's police update and lifts two special rules for police officers. Only inside the game's own process, and only after comparing the bytes there |
| Reads key states (`GetAsyncKeyState`) | `keysNow` | The button for breaking free from an arrest: E, F, Q, space, or Y on a controller. Nothing is stored |
| Looks up functions while running (`GetProcAddress`) | `keysNow` | Keyboard and controller functions of Windows |
| `ReadProcessMemory` | `rd` | On its own process only: a read that cannot crash the game |
| Handles exceptions (`AddVectoredExceptionHandler`) | `onFault` | Writes the place of a crash into the log. Changes nothing |
| Not signed, very small, no C runtime | `build.sh` | It needs none |

No network functions, no registry, no other processes. It writes to `PoliceOverhaul.log` and `PoliceOverhaul.log.previous`, nowhere else.

`dinput8.dll` is not ours: Ultimate ASI Loader by ThirteenAG, unchanged, https://github.com/ThirteenAG/Ultimate-ASI-Loader

## The script (PoliceOverhaul.lua)

`mods/police-plugin/dev/PoliceOverhaul.lua`. The one in the download is the same without the remarks. Test it outside the game with Lua 5.1:

    cd mods/police-plugin/dev && lua5.1 test.lua PoliceOverhaul.lua

## The game files (.sds)

They are not in this repository, because they belong to 2K. One command makes all 26 out of **your own copies of the two games**:

    python tools/build_assets.py "<folder of Mafia III: Definitive Edition>" "<folder of Mafia: Definitive Edition>"

| You need | Why |
|---|---|
| Mafia III: Definitive Edition, GOG or Steam, **unmodified**, with its three story DLCs | The files that are changed, the banknote and the pen. Another mod installed? Verify the game files first |
| Mafia: Definitive Edition | Eight animations, and `oo2core_8_win64.dll` to unpack them |
| Python 3.8 or later | Nothing else on Windows |
| On Linux also Wine, and MinGW-w64 (`x86_64-w64-mingw32-gcc`) | To call that DLL |

Both game folders are only read. The result is in `dist/`, in the same subfolders as in the game, after about half a minute. From the same originals it gives the same files as in the download. The way on Windows has not been tested yet.

**To install what you built:** keep your originals, then copy into the game folder: everything in `dist/`, `PoliceOverhaul.asi`, `PoliceOverhaul.lua`, and an ASI loader such as Ultimate ASI Loader (`dinput8.dll`). All of it belongs together.

`mods/police-plugin/make-lines.py` made the table of dialogue at the top of the script. You do not need it.

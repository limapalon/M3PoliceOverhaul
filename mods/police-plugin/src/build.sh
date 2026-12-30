#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
# clang, lld and Wine's development files -> PoliceOverhaul.asi. usage: build.sh [dev]   dev = with test commands and long crash notes
set -euo pipefail; cd "$(dirname "$(realpath "$0")")"; D=(); [ "${1:-}" = dev ] && D=(-DDEV)
clang --target=x86_64-w64-mingw32 -O2 -ffreestanding -fno-builtin -fno-stack-protector -mno-stack-arg-probe -Wall -Wshadow -Wno-ignored-attributes -Wno-inconsistent-dllimport \
  -isystem /usr/include/wine/msvcrt -isystem /usr/include/wine/windows "${D[@]}" -c policeoverhaul.c -o a.o
ld.lld -m i386pep --shared -s --no-insert-timestamp -e DllMainCRTStartup -o PoliceOverhaul.asi a.o /usr/lib/wine/x86_64-windows/libkernel32.a
rm a.o; ls -l PoliceOverhaul.asi

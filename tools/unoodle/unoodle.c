// SPDX-License-Identifier: GPL-3.0-or-later   Copyright (C) 2026 limapalon. Additional permission for loading it into the game: NOTICE.txt
/* Decompresses Oodle blocks with the game's own oo2core DLL.
   usage: unoodle.exe <dll> <in> <out>   in: repeated u32 csize, u32 usize, data */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
typedef long long (WINAPI *D)(const void*, long long, void*, long long, int, int, int, void*, long long, void*, void*, void*, long long, int);
int main(int c, char **v) {
    if (c < 4) return 2;
    HMODULE m = LoadLibraryA(v[1]); D d = m ? (D)(void*)GetProcAddress(m, "OodleLZ_Decompress") : 0;
    if (!d) { printf("no OodleLZ_Decompress (%lu)\n", GetLastError()); return 3; }
    FILE *i = fopen(v[2], "rb"), *o = fopen(v[3], "wb"); unsigned h[2]; long n = 0, bad = 0;
    if (!i || !o) return 4;
    while (fread(h, 4, 2, i) == 2) {
        if (h[0] > 1u << 28 || h[1] > 1u << 28) return 5;
        char *a = malloc(h[0] + 64), *b = calloc(1, h[1] + 64);
        if (fread(a, 1, h[0], i) != h[0]) return 6;
        if (d(a, h[0], b, h[1], 1, 0, 0, 0, 0, 0, 0, 0, 0, 3) != (long long)h[1]) bad++;
        fwrite(b, 1, h[1], o); free(a); free(b); n++;
    }
    fclose(o); printf("%ld blocks, %ld bad\n", n, bad); return bad != 0;
}

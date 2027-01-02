// 1.0.35 地址平移回归：核对本次补包 DA() 的 5 处宿主数据偏移在 1.0.34 原样返回、在 1.0.35 命中平移表且不报红。
// 1.0.35 address translation regression: verify the 5 host data offsets newly wrapped in DA() pass through on 1.0.34 and translate cleanly on 1.0.35 without red logs.
#include "dm_port.h"
#include <stdio.h>
#include <stdlib.h>

static int g_reds;
void dm_log(const char *fmt, ...) { (void)fmt; g_reds++; }

int main(void) {
    static const struct { uint64_t v34, v35; const char *what; } cases[] = {
        { 0x20c1328, 0x20c83b8, "dm_cursor inside_walk vtable" },
        { 0x32116f8, 0x32186f8, "game allocator pointer" },
        { 0x3211700, 0x3218700, "game allocator ready flag" },
        { 0x32137a0, 0x321a7a0, "StandardAllocator (dm_guest_heap_stat)" },
        { 0x3213dd8, 0x321add8, "charname filter slot (dm_charname_unfilter)" },
    };
    const int n = (int)(sizeof cases / sizeof *cases);
    g_game_rev = 34;
    for (int i = 0; i < n; i++) {
        uint64_t got = DA(cases[i].v34);
        if (got != cases[i].v34) { fprintf(stderr, "FAIL rev34 %s: got %#llx want %#llx\n", cases[i].what, (unsigned long long)got, (unsigned long long)cases[i].v34); return 1; }
    }
    g_game_rev = 35;
    for (int i = 0; i < n; i++) {
        uint64_t got = DA(cases[i].v34);
        if (got != cases[i].v35) { fprintf(stderr, "FAIL rev35 %s: got %#llx want %#llx\n", cases[i].what, (unsigned long long)got, (unsigned long long)cases[i].v35); return 1; }
    }
    static const struct { uint64_t v34, v35; } fields[] = { { 0x66a4, 0x66bc }, { 0xee78, 0xee98 }, { 0xee7c, 0xee9c }, { 0xee88, 0xeea8 }, { 0xee8c, 0xeeac } };   // 渲染器对象字段 | renderer object fields
    for (int i = 0; i < (int)(sizeof fields / sizeof *fields); i++) {
        g_game_rev = 34; uint64_t a = DF_RENDER(fields[i].v34); g_game_rev = 35; uint64_t b = DF_RENDER(fields[i].v34);
        if (a != fields[i].v34 || b != fields[i].v35) { fprintf(stderr, "FAIL renderer field %#llx: %#llx / %#llx\n", (unsigned long long)fields[i].v34, (unsigned long long)a, (unsigned long long)b); return 1; }
    }
    if (g_reds) { fprintf(stderr, "FAIL: unexpected dm_log calls=%d\n", g_reds); return 1; }
    printf("t_port_1035 OK (%d offsets x 2 revs)\n", n);
    return 0;
}

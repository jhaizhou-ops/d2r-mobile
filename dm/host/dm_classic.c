// 经典画面（原版像素）开关。
//
// 真正的开关是引擎的画面过渡状态：main+0x2dc0758 起 4 个 float（+0 当前 / +4 起点 / +8 目标 / +0xc 进度），
// 1.0 = 高清、0 = 经典。写 0,0,0,1 立即切过去并保持（实测）；引擎自带的切换函数 0xb15d60 主机版被模式门挡着，
// 所以这里直接写状态，不走它。
// 经典模式读字符串表 A（data/local/lng/strings-legacy/*.json，17 个）；首次切经典之前用原版装载函数
// main+0x7f72e0(路径, 1) 手动装载这 17 个表。
//
// Classic graphics (original pixel look) switch.
// The real switch is the engine's picture transition state at main+0x2dc0758: four floats (+0 current / +4 start /
// +8 target / +0xc progress), 1.0 = HD and 0 = classic. Writing 0,0,0,1 switches immediately and holds (measured); the
// engine's own toggle 0xb15d60 is blocked by a mode gate on the console build, so the state is written directly.
// Classic mode reads string table A (17 data/local/lng/strings-legacy/*.json files); before the first switch to
// classic they are loaded with the original loader main+0x7f72e0(path, 1).
#include "dm.h"
#include "dm_classic.h"
#include <stdint.h>
#include <string.h>
#include <stdatomic.h>

#define OFF_STATE   DA(0x2dc0758)   // 画面过渡状态（当前 / 起点 / 目标 / 进度） | picture transition state (current / start / target / progress)
#define OFF_LOADSTR DA(0x7f72e0)    // int load(const char *path, int); 原版字符串表装载 | original string-table loader

static const char *const k_str[17] = {
    "data/local/lng/strings-legacy/bnet.json",
    "data/local/lng/strings-legacy/item-gems.json",
    "data/local/lng/strings-legacy/item-modifiers.json",
    "data/local/lng/strings-legacy/item-nameaffixes.json",
    "data/local/lng/strings-legacy/item-names.json",
    "data/local/lng/strings-legacy/item-runes.json",
    "data/local/lng/strings-legacy/keybinds.json",
    "data/local/lng/strings-legacy/levels.json",
    "data/local/lng/strings-legacy/mercenaries.json",
    "data/local/lng/strings-legacy/monsters.json",
    "data/local/lng/strings-legacy/npcs.json",
    "data/local/lng/strings-legacy/objects.json",
    "data/local/lng/strings-legacy/quests.json",
    "data/local/lng/strings-legacy/shrines.json",
    "data/local/lng/strings-legacy/skills.json",
    "data/local/lng/strings-legacy/ui.json",
    "data/local/lng/strings-legacy/vo.json" };

static uint8_t *main_base(void) {
    extern module_t g_mod[]; extern int g_nmod;
    for (int i = 0; i < g_nmod; i++) if (!strcmp(g_mod[i].name, "main")) return (uint8_t *)g_mod[i].base;
    return NULL;
}

static _Atomic int g_req = -1;   // -1 没请求 / 0 切高清 / 1 切经典 | -1 none / 0 to HD / 1 to classic
static int g_str_loaded;         // 文案表只装一次 | string tables are loaded once

int dm_classic_on(void) {
    uint8_t *b = main_base(); if (!b) return 0;
    float *st = (float *)(uintptr_t)(b + OFF_STATE);
    return st[2] < 0.5f;   // 目标值 < 0.5 = 经典 | target below 0.5 = classic
}

void dm_classic_request(int on) { atomic_store(&g_req, on ? 1 : 0); }

void dm_classic_pump(void) {
    int r = atomic_exchange(&g_req, -1);
    uint8_t *b = main_base(); if (!b || r < 0) return;
    if (r && !g_str_loaded) {   // 第一次切经典：先把 17 个 legacy 文案表装进表 A | first switch to classic: load the 17 legacy string tables into A
        g_str_loaded = 1;
        int (*ld)(const char *, int) = (int (*)(const char *, int))(b + OFF_LOADSTR);
        int ok = 0; for (int i = 0; i < 17; i++) if (ld(k_str[i], 1)) ok++;
        LOG("经典画面：装载 strings-legacy 文案表 %d/17", ok);
    }
    float *st = (float *)(uintptr_t)(b + OFF_STATE);
    float v = r ? 0.0f : 1.0f;
    st[0] = v; st[1] = v; st[2] = v; st[3] = 1.0f;
    unsigned long long dm_guest_frame(void);
    LOG("经典画面：切到%s 帧 %llu（状态 %.1f/%.1f/%.1f/%.1f）", r ? "经典" : "高清", dm_guest_frame(), st[0], st[1], st[2], st[3]);
}

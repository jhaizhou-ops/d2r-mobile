// 游戏版本适配：宿主里写死的主程序地址都是 1.0.34.0（构建号 db0507f3…，PC 3.3.94012）的；装的是别的已适配版本时，用 DA() 换算成那一版的地址。
// 版本由改写器写进产物表头（main.fixups.tsv 的 GAME_REV，34 / 35），装载器读主程序时设好；没有这一行的旧产物按 34。
// Game version support: main-program addresses written in the host are those of 1.0.34.0 (build db0507f3..., PC 3.3.94012); with another supported
// build installed, DA() translates them. The rewriter writes the version into the build output header (GAME_REV in main.fixups.tsv, 34 / 35) and the
// loader sets it when it reads the main program; an older output without that line counts as 34.
#pragma once
#include <stdint.h>
extern int g_game_rev;                 // 34 / 35
uint64_t dm_ga(uint64_t off);          // 1.0.34 的主程序内偏移 → 当前版本的 | a 1.0.34 offset in main -> the current build's
#define DA(off) dm_ga((uint64_t)(off))
// 物品控件类（虚表 1.0.34 main+0x20892f8）在 1.0.35 里 0x600 起的字段都后移 8 | the item widget class (vtable 1.0.34 main+0x20892f8) shifts fields from 0x600 on by 8 in 1.0.35
#define DF_ITEMW(off) ((uint64_t)(off) + ((g_game_rev >= 35 && (off) >= 0x600) ? 8 : 0))
// 渲染器对象（全局指针 1.0.34 main+0x31e0848）在 1.0.35 里也挪了字段：3D 比例 +0x66a4 → +0x66bc；3D 目标 / 输出尺寸 +0xee78–0xee8c 后移 0x20
// （两版的重建函数 0x1627ef0 / 0x162e6ac 对照）。只用于这几格。
// The renderer object (global pointer 1.0.34 main+0x31e0848) moved fields in 1.0.35 too: 3D scale +0x66a4 -> +0x66bc; 3D target / output sizes +0xee78-0xee8c shift by 0x20
// (compare the rebuild function 0x1627ef0 / 0x162e6ac in the two versions). Only for these fields.
#define DF_RENDER(off) ((uint64_t)(off) + (g_game_rev < 35 ? 0 : (off) >= 0xee78 ? 0x20 : 0x18))

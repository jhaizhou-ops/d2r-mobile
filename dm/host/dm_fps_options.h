// 安卓帧率目标及旧设置迁移；依据当前显示刷新率选择可用目标。
// Android FPS targets and legacy settings migration; select available targets from the active display refresh rate.
#pragma once
#include <ctype.h>
#include <stdlib.h>

static inline int dm_fps_index_from_legacy(int eco) { return eco ? 0 : 2; }
static inline int dm_fps_from_index(int index) { return index == 0 ? 30 : index == 1 ? 40 : index == 3 ? 120 : 60; }
static inline int dm_fps_default_index(double refresh_hz) {
    return refresh_hz >= 119.0 ? 3 : refresh_hz >= 59.0 || !(refresh_hz > 0) ? 2 : refresh_hz >= 39.0 ? 1 : 0;
}
static inline int dm_fps_effective_index(int index, double refresh_hz) {
    return index == 3 && refresh_hz < 119.0 ? 2 : index;
}
static inline int dm_fps_index_parse(const char *text) {
    char *end;
    long fps = strtol(text, &end, 10);
    if (end == text) return -1;
    while (isspace((unsigned char)*end)) end++;
    if (*end) return -1;
    return fps == 30 ? 0 : fps == 40 ? 1 : fps == 60 ? 2 : fps == 120 ? 3 : -1;
}

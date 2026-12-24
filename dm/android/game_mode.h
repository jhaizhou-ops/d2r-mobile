// 根据系统游戏模式、帧周期和输入选择帧率与刷新率。
// Select frame and display rates from Android game mode, frame period and input.
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum dm_game_mode { DM_DEFAULT, DM_PERFORMANCE, DM_BATTERY };
// 系统性能模式不改变玩家保存的帧率上限。
// Performance mode preserves the player's saved FPS cap.
static inline int dm_game_fps(enum dm_game_mode mode, int player_fps) {
    return mode == DM_BATTERY || player_fps == 30 ? 30 : 60;
}

static inline int dm_game_efficient(enum dm_game_mode mode, int64_t period_ns) {
    return mode == DM_BATTERY || (mode != DM_PERFORMANCE && period_ns >= 30000000);
}

static inline int64_t dm_game_budget(enum dm_game_mode mode, int64_t period_ns) {
    return period_ns * (mode == DM_PERFORMANCE ? 7 : 9) / 10;
}

// 表面刷新率请求只影响合成节奏。第二个触点或右摇杆表示精细操作，温控优先。
// Surface votes affect compositor cadence only. A second pointer or the
// right stick indicates precision interaction. Let thermal policy win.
static inline int dm_display_vote(enum dm_game_mode mode, int eco, int thermal,
                                  int64_t since_input_ms, int64_t since_precision_ms) {
    if (!thermal && mode != DM_BATTERY && since_precision_ms < 1200) return 120;
    if (since_input_ms < 1800) return 60;
    return mode == DM_BATTERY || eco ? 30 : 60;
}

enum { DM_INPUT_TOUCH = 1, DM_INPUT_PAD = 2 };
void dm_android_input_activity(unsigned source, int down, int precision);
enum dm_game_mode dm_android_game_mode(void);
void dm_android_set_game_mode(enum dm_game_mode mode);

#ifdef __cplusplus
}
#endif

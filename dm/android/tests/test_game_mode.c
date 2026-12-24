// 用模拟的游戏模式和输入时间检查帧率策略。
// Check frame rate policy against simulated game modes and input times.
#include "../game_mode.h"
#include <assert.h>

int main(void) {
    const int64_t fast = 16666667, slow = 33333333;
    assert(dm_game_fps(DM_DEFAULT, 60) == 60);
    assert(dm_game_fps(DM_DEFAULT, 30) == 30);
    assert(dm_game_fps(DM_BATTERY, 60) == 30);
    assert(dm_game_fps(DM_PERFORMANCE, 30) == 30);
    assert(dm_game_fps(DM_PERFORMANCE, 60) == 60);
    assert(dm_game_efficient(DM_BATTERY, fast));
    assert(dm_game_efficient(DM_DEFAULT, slow));
    assert(!dm_game_efficient(DM_DEFAULT, fast));
    assert(!dm_game_efficient(DM_PERFORMANCE, slow));
    assert(dm_game_budget(DM_PERFORMANCE, slow) < dm_game_budget(DM_DEFAULT, slow));
    assert(dm_game_budget(DM_DEFAULT, fast) < fast);
    assert(dm_game_budget(DM_BATTERY, slow) == 29999999);
    assert(dm_display_vote(DM_DEFAULT, 1, 0, 1800, 1800) == 30);
    assert(dm_display_vote(DM_DEFAULT, 1, 0, 1799, 1799) == 60);
    assert(dm_display_vote(DM_DEFAULT, 1, 0, 0, 1199) == 120);
    assert(dm_display_vote(DM_DEFAULT, 1, 0, 0, 1200) == 60);
    assert(dm_display_vote(DM_BATTERY, 1, 0, 0, 0) == 60);
    assert(dm_display_vote(DM_PERFORMANCE, 0, 1, 0, 0) == 60);
    assert(dm_display_vote(DM_DEFAULT, 0, 0, 5000, 5000) == 60);
    return 0;
}

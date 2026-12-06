// 帧率目标、刷新率缺省值与旧设置迁移测试。 | FPS targets, refresh defaults and legacy migration tests.
#include "../dm_fps_options.h"
#include <assert.h>
#include <stdio.h>

int main(void) {
    assert(dm_fps_index_from_legacy(1) == 0);
    assert(dm_fps_index_from_legacy(0) == 2);
    assert(dm_fps_index_parse("30\n") == 0);
    assert(dm_fps_index_parse("40\n") == 1);
    assert(dm_fps_index_parse("60\n") == 2);
    assert(dm_fps_index_parse("120\n") == 3);
    assert(dm_fps_index_parse("40junk") == -1);
    assert(dm_fps_index_parse("") == -1);
    assert(dm_fps_index_parse("45") == -1);
    assert(dm_fps_from_index(0) == 30);
    assert(dm_fps_from_index(1) == 40);
    assert(dm_fps_from_index(2) == 60);
    assert(dm_fps_from_index(3) == 120);
    assert(dm_fps_default_index(119.88) == 3);
    assert(dm_fps_default_index(90) == 2);
    assert(dm_fps_default_index(59.94) == 2);
    assert(dm_fps_default_index(40) == 1);
    assert(dm_fps_default_index(30) == 0);
    assert(dm_fps_default_index(0) == 2);
    assert(dm_fps_effective_index(3, 60) == 2);
    assert(dm_fps_effective_index(3, 119.88) == 3);
    assert(dm_fps_effective_index(1, 60) == 1);
    puts("FPS option migration and parsing: PASS");
    return 0;
}

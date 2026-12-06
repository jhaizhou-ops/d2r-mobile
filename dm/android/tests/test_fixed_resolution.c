// 测试安卓前端固定输出尺寸及变更通知。 | Test Android frontend fixed output dimensions and change notifications.
#include "../front_android.c"
#include <assert.h>

static int notifications;
void dm_oe_res_changed(void) { notifications++; }
int dm_uiscreen_res_live(void) { return 1; }
void dm_uiscreen_enable(int mode) { (void)mode; }
void xbg_set_ui_rect_fn(void (*fn)(double *, double *)) { (void)fn; }
void dm_ui_rect(int *x, int *y, int *w, int *h) { *x = *y = *w = *h = 0; }
int dm_screen_real(int *w, int *h) { *w = *h = 0; return 0; }

int main(int argc, char **argv) {
    (void)argv;
    if (argc > 1) {
        unsetenv("DM_ANDROID_FIXED_900");
        front_android_set_window((void *)1, 1600, 1200);
        assert(front_android_full());
        assert(front_game_res(1) != (900ull << 32 | 1600));
        return 0;
    }
    setenv("DM_ANDROID_FIXED_900", "1", 1);
    setenv("DM_ANDROID_FULL", "1", 1);
    front_android_set_window((void *)1, 1920, 1080);
    assert(!front_android_full());
    assert(atomic_load(&g_res_now) == (900ull << 32 | 1600));
    notifications = 0;
    front_android_set_window((void *)1, 1920, 1026);
    front_android_set_window((void *)1, 1600, 1200);
    assert(!front_android_full());
    assert(atomic_load(&g_res_now) == (900ull << 32 | 1600));
    assert(notifications == 0);

    setenv("DM_GAME_RES", "1280x720", 1);
    front_android_set_window((void *)1, 1920, 1080);
    assert(atomic_load(&g_res_now) == (720ull << 32 | 1280));
    assert(notifications == 1);
    return 0;
}

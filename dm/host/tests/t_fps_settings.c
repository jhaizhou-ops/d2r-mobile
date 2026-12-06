// 基于实际设置实现测试安卓帧率保存及刷新率切换。 | Test Android FPS persistence and refresh transitions using the settings implementation.
#define __ANDROID__ 1
#include "../dm_custom.c"
#include <assert.h>
#include <unistd.h>

static double refresh = 60;
double front_display_refresh(char *name, size_t n) { (void)name; (void)n; return refresh; }
const char *dm_save_commitdir(void) { return NULL; }
int dm_lang_group(void) { return DM_LG_EN; }
void dm_cam_set_mode(int mode) { (void)mode; }
void dm_3d_quality_mode_set(int mode) { (void)mode; }
void dm_3d_scale_level_set(int level) { (void)level; }
int dm_3d_quality_mode_get(void) { return 0; }
float dm_3d_scale_cur(void) { return 1; }

static void reload(void) { atomic_store(&g_loaded, 0); }

int main(void) {
    char dir[] = "/tmp/dm-fps-settings-XXXXXX";
    assert(mkdtemp(dir));
    dm_custom_init(dir);
    assert(dm_fps_setting() == 60);
    refresh = 120;
    assert(dm_fps_setting() == 120);
    atomic_store(&g_pend[K_FPS], 3);
    dm_custom_on_uimsg("OptionsPanelMessage", "AcceptChanges", NULL);
    refresh = 60;
    assert(dm_fps_setting() == 60);
    atomic_store(&g_pend[K_Q3D], 1);
    dm_custom_on_uimsg("OptionsPanelMessage", "AcceptChanges", NULL);
    reload();
    assert(dm_fps_setting() == 60);
    refresh = 120;
    assert(dm_fps_setting() == 120);
    atomic_store(&g_pend[K_FPS], 0);
    dm_custom_on_uimsg("OptionsPanelMessage", "AcceptChanges", NULL);
    reload();
    assert(dm_fps_setting() == 30);
    refresh = 60;
    assert(dm_fps_setting() == 30);
    char path[1100];
    snprintf(path, sizeof path, "%s/sw_custom.txt", dir);
    assert(unlink(path) == 0);
    FILE *f = fopen(path, "w");
    assert(f && fputs("eco_fps=1\n", f) >= 0 && fclose(f) == 0);
    reload();
    assert(dm_fps_setting() == 30);
    assert(unlink(path) == 0 && rmdir(dir) == 0);
    puts("FPS settings refresh and persistence: PASS");
    return 0;
}

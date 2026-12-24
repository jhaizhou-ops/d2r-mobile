// 安卓温控和 Vulkan 缓存策略的跨语言接口。
// C interface for Android thermal state and Vulkan cache policy.
#pragma once

#ifdef __cplusplus
extern "C" {
#endif

int dm_android_thermal_level(void);
void dm_android_set_budget_supported(int enabled);
void dm_android_trim_caches(void);

#ifdef __cplusplus
}
#endif

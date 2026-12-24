// 根据安卓温度状态和余量预测逐档调整渲染负载。
// Adjust rendering load in tiers using Android thermal status and headroom forecasts.
#pragma once

// 每 11 秒采样一次。余量值 1.0 表示严重限频。连续三个低温样本才恢复一档，防止渲染尺寸反复变化。
// Sampled every eleven seconds. Headroom 1.0 corresponds to severe throttling.
// Recover one tier per three cool samples to avoid oscillating render sizes.
struct DmThermalPolicy {
    int level = 0;
    unsigned cool_samples = 0;

    int sample(int status, float headroom) {
        const int requested = status >= 3 || headroom >= 1.0f ? 2 :
                              status >= 2 || headroom >= 0.85f ? 1 : 0;
        if (requested >= level) {
            level = requested;
            cool_samples = 0;
        } else if (headroom >= (level == 2 ? 0.95f : 0.75f) || (status < 0 && !(headroom >= 0.0f))) {
            cool_samples = 0;
        } else if (++cool_samples == 3) {
            --level;
            cool_samples = 0;
        }
        return level;
    }
};

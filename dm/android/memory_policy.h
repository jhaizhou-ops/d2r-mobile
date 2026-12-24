// 根据内存回收通知和显存预算调整缓存上限。
// Select cache limits from Android trims and GPU budget samples.
#pragma once
#include <stdint.h>

// 系统要求回收内存后，保持较低缓存上限 30 秒。用不同的进入和退出阈值防止显存预算波动导致缓存反复伸缩。
// Keep conservative cache limits for 30 seconds after a framework trim.
// Hysteresis prevents ordinary variation around a driver's reported budget
// from repeatedly shrinking and regrowing the caches.
struct DmMemoryPolicy {
    int64_t last_check = -1, next_query = 0, trim_until = 0;
    bool gpu_pressure = false, reduced = false;

    void trim(int64_t seconds) { trim_until = seconds + 30; }
    void gpu_sample(double fraction, int64_t seconds) {
        gpu_pressure = fraction >= (gpu_pressure ? 0.80 : 0.90);
        next_query = seconds + 5;
    }
    bool update(int64_t seconds) {
        last_check = seconds;
        return reduced = gpu_pressure || seconds < trim_until;
    }
};

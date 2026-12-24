// 通过安卓温控接口采样温度状态和预测余量。
// Sample thermal status and forecast headroom through the Android thermal API.
#include "resource_policy.h"
#include "thermal_policy.h"
#include <android/log.h>
#include <android/thermal.h>
#include <atomic>
#include <chrono>
#include <jni.h>

namespace {
// 只有 Activity 线程访问管理器和策略。Binder 回调用原子变量发布状态，不持有 Activity 引用。
// Access the manager and policy on the Activity thread only. Binder callbacks
// publish status through an atomic and carry no Activity reference.
AThermalManager *manager;
bool listening;
DmThermalPolicy policy;
std::atomic<int> status{-1}, level{0};
using Clock = std::chrono::steady_clock;
Clock::time_point next_headroom{};

void on_status(void *, AThermalStatus current) {
    status.store(current, std::memory_order_relaxed);
}
}

extern "C" int dm_android_thermal_level(void) {
    return level.load(std::memory_order_relaxed);
}

extern "C" int dm_thermal_now(void) {
    return status.load(std::memory_order_relaxed);
}

extern "C" JNIEXPORT void JNICALL
Java_com_xiaoboluo_d2r_ResourcePolicy_nativeResume(JNIEnv *, jclass) {
    if (manager) return;
    manager = AThermal_acquireManager();
    if (!manager) return;
    listening = AThermal_registerThermalStatusListener(manager, on_status, nullptr) == 0;
    on_status(nullptr, AThermal_getCurrentThermalStatus(manager));
}

extern "C" JNIEXPORT void JNICALL
Java_com_xiaoboluo_d2r_ResourcePolicy_nativeSample(JNIEnv *, jclass) {
    if (!manager) return;
    const auto now = Clock::now();
    if (now < next_headroom) return;
    next_headroom = now + std::chrono::seconds(11);
    if (!listening) on_status(nullptr, AThermal_getCurrentThermalStatus(manager));
    const float headroom = AThermal_getThermalHeadroom(manager, 10);
    const int current = dm_thermal_now();
    const int next = policy.sample(current, headroom);
    if (next != level.exchange(next, std::memory_order_relaxed))
        __android_log_print(ANDROID_LOG_INFO, "dm", "Thermal status=%d forecast=%.2f scale tier=%d",
                            current, headroom, next);
}

extern "C" JNIEXPORT void JNICALL
Java_com_xiaoboluo_d2r_ResourcePolicy_nativePause(JNIEnv *, jclass) {
    if (!manager) return;
    if (listening) AThermal_unregisterThermalStatusListener(manager, on_status, nullptr);
    AThermal_releaseManager(manager);
    manager = nullptr;
    listening = false;
    status.store(-1, std::memory_order_relaxed);
}

extern "C" JNIEXPORT void JNICALL
Java_com_xiaoboluo_d2r_ResourcePolicy_nativeTrim(JNIEnv *, jclass) {
    dm_android_trim_caches();
}

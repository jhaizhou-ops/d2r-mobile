// 用单调时钟和输入通知控制暂停菜单的空闲帧率。
// Pace the idle pause menu with a monotonic clock and input notifications.
#pragma once
#include <chrono>
#include <condition_variable>
#include <mutex>

// 只有游戏线程调用 pace()，安卓输入回调可以中断等待。原有的图像获取期限和 GPU 所有权检查仍然有效。
// Only the game thread enters pace(). Android input callbacks can interrupt it.
// The ordinary acquire deadline and GPU ownership checks remain in force.
class PauseIdle {
    using Clock = std::chrono::steady_clock;
    using Time = Clock::time_point;
    std::mutex mutex;
    std::condition_variable changed;
    Time activity{}, next{};
    unsigned held = 0;
    bool eligible = false;
    bool idle = false;

public:
    void input(unsigned source, bool down) {
        std::lock_guard<std::mutex> lock(mutex);
        held = down ? held | source : held & ~source;
        activity = Clock::now();
        changed.notify_one();
    }

    static bool ready(bool enabled, unsigned held, Clock::duration quiet) {
        return enabled && !held && quiet >= std::chrono::seconds(3);
    }

    // 返回状态变化供诊断，状态不变时返回零。
    // Return a transition for diagnostics, with zero on steady frames.
    int pace(bool enabled) {
        if (!enabled && !eligible) return 0;
        std::unique_lock<std::mutex> lock(mutex);
        auto now = Clock::now();
        if (eligible != enabled) {
            eligible = enabled;
            activity = now;
        }
        bool active = ready(enabled, held, now - activity);
        if (active && idle) {
            const auto prior = activity;
            if (changed.wait_until(lock, next, [&]{ return activity != prior; })) active = false;
        }
        if (active) next = Clock::now() + std::chrono::milliseconds(100);
        int transition = int(active) - int(idle);
        idle = active;
        return transition;
    }
};

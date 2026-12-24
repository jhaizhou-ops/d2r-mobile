// 检查暂停菜单的空闲条件与输入唤醒。
// Check pause menu idle eligibility and wakeup on input.
#include "../pause_idle.h"
#include <cassert>
#include <thread>

int main() {
    using namespace std::chrono_literals;
    assert(!PauseIdle::ready(false, 0, 4s));
    assert(!PauseIdle::ready(true, 1, 4s));
    assert(!PauseIdle::ready(true, 0, 2999ms));
    assert(PauseIdle::ready(true, 0, 3s));
    PauseIdle gate;
    assert(gate.pace(true) == 0);
    std::this_thread::sleep_for(3010ms);
    assert(gate.pace(true) == 1);
    auto start = std::chrono::steady_clock::now();
    std::thread input([&]{ std::this_thread::sleep_for(10ms); gate.input(1, true); });
    assert(gate.pace(true) == -1);
    input.join();
    assert(std::chrono::steady_clock::now() - start < 90ms);
    gate.input(1, false);
    assert(gate.pace(false) == 0);
}

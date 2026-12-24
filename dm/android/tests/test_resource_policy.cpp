// 用模拟的温度和内存样本检查降档与恢复。
// Check reduction and recovery with simulated thermal and memory samples.
#include "../thermal_policy.h"
#include "../memory_policy.h"
#include <cassert>
#include <cmath>

int main() {
    DmThermalPolicy heat;
    assert(heat.sample(0, NAN) == 0);
    assert(heat.sample(0, .86f) == 1);
    assert(heat.sample(3, NAN) == 2);
    assert(heat.sample(0, .97f) == 2);
    assert(heat.sample(0, .6f) == 2);
    assert(heat.sample(0, .6f) == 2);
    assert(heat.sample(0, .6f) == 1);
    assert(heat.sample(0, NAN) == 1);
    assert(heat.sample(0, NAN) == 1);
    assert(heat.sample(0, NAN) == 0);

    assert(heat.sample(-1, .9f) == 1);
    assert(heat.sample(-1, NAN) == 1);
    assert(heat.sample(-1, .6f) == 1);
    assert(heat.sample(-1, .6f) == 1);
    assert(heat.sample(-1, .6f) == 0);

    DmMemoryPolicy memory;
    assert(!memory.update(0));
    memory.gpu_sample(.91, 1);
    assert(memory.update(1));
    memory.gpu_sample(.85, 6);
    assert(memory.update(6));
    memory.trim(10);
    memory.gpu_sample(.74, 11);
    assert(memory.update(39));
    assert(!memory.update(40));
    memory.trim(55);
    memory.trim(60);
    assert(memory.update(88));
    assert(!memory.update(90));
}

// 经典画面（原版像素）开关。实现在 dm_classic.c。
// Classic graphics (original pixel look) switch. Implemented in dm_classic.c.
#pragma once

// 当前是不是经典画面（读引擎画面过渡状态的目标值，任意线程可调） | whether classic graphics is on (reads the target of the engine's transition state; any thread)
int dm_classic_on(void);

// 请求切换（任意线程）：只记一个原子请求，下一次服务端拍真正写状态；切经典那次会先装 legacy 文案表
// Request a switch (any thread): only records one atomic request, the next server tick writes the state; the first switch to classic also loads the legacy string tables
void dm_classic_request(int on);

// 服务端拍里调（diag.c）：处理排队中的切换请求 | Called in the server tick (diag.c): applies a queued switch request
void dm_classic_pump(void);

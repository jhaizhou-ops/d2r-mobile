# 安卓移植

English: [README.md](README.md)

这是 ARM64 安卓版。APK 接入了公用宿主、Vulkan 回放引擎、AAudio、与 iOS 同一套画法的透明触摸覆盖层及系统输入框，已在真机上玩过（营地、战斗、各面板、NPC 对话），实测数据在 `docs/android-notes/`。玩家装发布页的 APK、导入自己的游戏内容即可，见下面「玩家怎么装」。

## 源码结构

- `app/`：Java Activity、全屏 SurfaceView、触摸覆盖层及 Gradle 应用工程。
- `jni_android.c`、`front_android.c`：启动、资源路径、生命周期及平台前端接口。
- `touch_android*`：接入公用 `dm/ios/Sources/dm_touch_controls.c` 状态机；`text_input_jni.c` 将客体同步输入请求接到安卓系统对话框。
- `vulkan_present.*`：安卓窗口引用、交换链及呈现。
- `../gfx/vulkan/`：NVN 回放适配器和 Vulkan 引擎。
- `compat/`：宿主 Apple 平台接口的安卓实现。
- `tools/`：源码清单解析、ELF 汇编转换及本地化资源生成。

## 玩家怎么装

发布页的 `D2RMobile-android.apk` 不含任何游戏内容（由 `dm/android/tools/shell_apk.sh` 出：三张从游戏文件生成的表换成替身，运行时读导入的 `derived.tsv`，做法同 iOS 壳）。游戏内容用你自己的游戏文件在电脑上做：

```sh
python3 dm/tools/d2rm_android.py <Switch 版 3.3.94012 的 Update 目录> <输出目录>
```

它改写游戏程序（安卓目标）、把全部着色器翻成 Vulkan 包、生成触屏覆盖层与几张数据表，写出 `<输出目录>/android/`。需要的工具见脚本开头（Python 包、.NET SDK、Vulkan SDK 里的 `spirv-opt` / `spirv-val` / `glslc`），缺什么它会逐项报。Windows 和 Apple 芯片的 Mac 上加 `--shell <同一版本的 D2RMobile-shell-build-input.zip>` 就用壳里预编的着色器翻译工具和贴图库，不用装 .NET SDK 和 clang。

把这个 `android` 文件夹整个拷到手机的 `Download/S2X/D2R Mobile/` 下，游戏资源（`RomFS/data` 整个目录）拷成同一处的 `data`。打开 App：发现新的导入包就拷进内部目录 `files/dm/`（显示进度，第一次一两分钟），然后启动。导入包要与 App 同一版本（`pack_info.txt` 里的产物代号与 App 编入的相同），不同时 App 会说明。导入完，手机上的 `android` 文件夹可以删掉；导入包里有游戏内容，只给自己用。

### Retroid 私人侧载配置

要启用固定输出配置，在启动 App 前于 `Android/data/<package>/files/` 创建空文件 `fixed-900p`。此配置将输出和 UI 固定在 1600x900；没有该文件时保持原有的设备比例和全屏行为。自定义页的 3D 清晰度控制中，流畅优先在 60% 和所选上限之间自动调整，画质优先则固定所选值。清晰允许 900p 到 540p 的完整范围，均衡将上限限制为 85%，省电固定为 60%。帧率上限可选 30、40、60 或 120 fps；只有当前显示刷新率约为 120 Hz 或更高时才显示 120。没有已存帧率设置时，默认选择不高于当前刷新率的最高目标，在保存设置前随刷新率变化。已有设置会保留；保存的 120 目标在刷新率低于 120 Hz 时暂用 60，刷新率恢复后再用 120。旧版 30/60 省电设置会迁移；回退到旧版时，40 和 120 对应 60。帧率是目标而非保证。

安卓使用 FIFO 垂直同步，默认请求 120 Hz 显示模式（`gfx-frame-rate` 标记可覆盖该请求），实际模式由安卓决定。60 Hz 下的 40 fps 呈现间隔不均匀（16.7/33.3 毫秒）。已保存的设置优先；120 fps 也需要足够快的设备，支持 120 Hz 不代表安卓一定会启用该模式。

安卓控制器根据约 350 毫秒的平均帧间隔和近期 GPU 时间估算目标比例，直接跳到支持的 5 个百分点档位，避免中间档位重建。持续 GPU 压力下目标是在半秒内响应；恢复画质需约 1–2 秒的稳定帧间隔和估算的 GPU 余量，每次最多提高 10 个百分点。每次调整后要等新尺寸生效和新的 GPU 采样，避免将重建卡顿误认为新的过载。实际响应受帧交付、测量和主线程调度限制。GPU 余量充足时不会降低分辨率，因此 CPU 或加载瓶颈仍可能导致帧率低于目标。选角 3D 场景也参与调整，加载时暂停；没有 GPU 时间数据时保守地按帧间隔一次下降一档，不能预测下一档的成本。

私人离线使用时，可由自己的资源目录及匹配的安卓导入包生成 ZIP64 包；存在匹配的 `.data.holes` 表时也会包含：

```sh
python3 dm/tools/d2rm_private_bundle.py --data /path/to/Update/RomFS/data \
  --runtime /path/to/android --product "$(cat dm/PRODUCT)" \
  --output /private/path/d2r-data.zip
python3 dm/android/tools/deploy_private_bundle.py --adb /path/to/adb \
  --aapt /path/to/build-tools/aapt --serial DEVICE_SERIAL \
  --package com.xiaoboluo.d2r.adaptive --apk /path/to/app-debug.apk \
  --bundle /private/path/d2r-data.zip
```

APK 必须具有指定应用 ID 和兼容的签名。安装脚本拒绝覆盖已有资源包，校验 USB 传输的哈希并启动 App。原生启动之前，App 校验产物代号、路径、大小和逐文件哈希，暂存到应用专属存储并导入运行文件；再次启动时重新校验暂存文件而不重新解压。空间须容纳压缩包、解压文件、导入副本及安全余量。包内含自己的游戏内容，只能私人保存；不要包含密钥、存档或签名材料，且须独立备份，因为卸载时安卓可能删除应用专属文件。此 ZIP64 格式用于私人侧载，不是 Google Play 扩展文件。没有资源包时仍可使用旧的共享目录导入。资源包安装的 `export` 和 `save-import` 标记放在 `Android/data/<package>/files/`，而非旧共享游戏目录。

目前 App 使用安卓系统 Vulkan 驱动，没有自定义驱动加载器，因此此配置不能选择 Turnip 压缩包。

## 本地构建

当前配置使用 JDK 17 或更新版本、Gradle 9.8.1、Android SDK 36、NDK 29.0.14206865、CMake 3.31.6 和 Python 3。ARM64 设备要求 Android 12/API 31 或更新系统及具备所需设备能力的 Vulkan 1.1。这些是构建和清单要求，不代表符合条件的机型都已验证。首台目标是 vivo X200 Ultra（Android 16/API 36、Adreno 830）。

要隔离构建调试壳 APK，可运行 `python3 dm/android/tools/shell_apk.py <RomFS 目录> <工作目录>`：它把当前 Git 工作树文件复制到工作目录下的新目录，在那里生成壳用数据表并用 Gradle 构建。需要 Python 3.10 或更新版本及上述安卓构建工具；设置 `JAVA_HOME`、`ANDROID_HOME` 并将 Gradle 加入 `PATH`（或用 `--gradle` 指定）。`--offline` 禁止 Gradle 下载依赖。构建文件和游戏派生数据留在新工作目录中。此工具仅用于构建，不安装或传输到设备；原生 Windows 和 Linux 尚未验证。

按根目录准备说明提供自己的游戏文件。参考 `dm/host/Makefile` 的规则，在仓外生成 `dm_vault_tab.h`、`dm_hud_exp.h`、`dm_bright_levels.inc`。`ANDROID_HOME` 与 `ANDROID_SDK_ROOT` 必须指向同一个 SDK，`JAVA_HOME` 指向 JDK。在仓库根目录执行：

```sh
gradle -p dm/android :app:assembleDebug :app:lintDebug \
  -PdmGenDir=/absolute/path/to/private/generated/headers \
  -PdmPython=/absolute/path/to/python
```

APK 位于 `dm/android/app/build/outputs/apk/debug/app-debug.apk`，原生链接启用 `--no-undefined`。`-PdmPrebuiltJni=...` 只供使用已有库打包，不是当前原生源码编译通过的证据。

在 Linux 或 WSL 上，可用 `dm/android/docker/` 在容器里跑同一构建，上述版本均已钉死，不需要在 Windows 侧装 Python、NDK 或 CMake：

```sh
docker build -t dm-android-build:1 dm/android/docker
DM_GEN_DIR=/绝对路径/私有生成表头目录 dm/android/docker/build.sh
```

脚本以当前用户身份运行，调试签名钥匙保存在 `~/.android-dm`；挂载说明见脚本开头。

## 仓外运行材料

APK 和 Git 仓库均不含游戏程序、着色器、游戏美术或存档。这些由导入包提供（见「玩家怎么装」），App 导入到下表的内部目录。

| 位置 | 内容 |
| --- | --- |
| 应用内部 `files/dm/out/` | 使用 `DM_TARGET=android` 生成的 `main`、`sdk` 改写产物，含 patched 模块、fixups 和 gates |
| 应用内部 `files/dm/shaders/` | 与游戏及 Vulkan 后端匹配的仓外 `.xgs` 包 |
| 应用内部 `files/dm/overlay/` | 必需 CASC 触摸覆盖层，含 `overlay.manifest`，由匹配源码及用户资源生成 |
| 应用内部 `files/dm/overlay/touchart/`、`files/dm/overlay/hud_v4_ui/` | 由 `stage_touch_assets.py` 放入的技能图集及其银色剪影、地图图标、圆框、底栏素材，以及技能钮底座（仓库的 `dm/ios/Sources/ControlArt/dm_mobile_socket.png`）。触屏控件与 iOS 同一套画法（`dm/ios/Sources/DmTouchControlArt.h`、`DmTouchOverlay.m`），摇杆用代码画 |
| 应用内部 `files/dm/overlay_variants/` | 可选：走覆盖层的自定义开关（目前只有「物品注释与旧译名」）每种组合一份完整覆盖层，各带 `overlay.manifest`；App 启动时把与开关相符的那份叠在 `overlay/` 前面 |
| 共享 `Download/S2X/D2R Mobile/data/` | 用户资源档案及 `.build.config`，需要安卓“所有文件访问”授权；没有这个目录、而早先的 `Download/data/` 在时，App 沿用 `Download/data/` |
| 应用内部 `files/dm/derived.tsv`、`files/dm/pack_info.txt` | 从游戏文件生成的数据表（不含游戏内容的发布包启动时读）；导入包的产物代号与生成时刻 |
| 应用内部 `files/save/` | 存档，升级时必须保留 |
| 应用内部 `files/temp/`、`files/dm/boot.log` | 临时文件及追加写入的启动日志 |

内部没有主程序时，启动器回退到应用外部私有目录下的 `dm/`。启动前会检查必要路径，但不能据此证明着色器身份及资源兼容性。调试包可使用 `run-as` 导入内部文件，升级使用相同签名覆盖安装，不以卸载或清数据作为升级步骤。真机验证前备份已有存档，不向 PR 上传 APK 或上述私人文件。

覆盖层生成器 `dm/ios/tools/gen_romfs_overlay.py` 支持用 `DM_DESWIZZLE_LIB` 指定本地编译的纹理处理库。生成的精简 CASC 只含变更并引用原资源，不得替换原始资源目录。

### 着色器包

`files/dm/shaders/` 里，游戏用到的每个着色器各有一个 `<键>.xgs`；键是该着色器控制段 SHA-256 的前 16 位十六进制。包是 XGS1 文件：文件头、各绑定、顶点输入位置、c1 字节，然后是 SPIR-V（`dm/gfx/vulkan/engine/xbg_game.h` 的 `xbg_shader_header`）。目前测试用的一套共 6,931 个包：

- **6,927 个是游戏自己着色器的翻译。** 它们出自游戏文件，所以不进 Git、PR 和 APK。`dm/gfx/tools/dmsh_vk.py` 从头做出它们：用 `dm/gfx/tools/dmsh_xlate` 翻成面向 Vulkan 的 SPIR-V，绑定号改成单描述符集的编号（原号 × 6 + 阶段号）、补上「未定格式」存储图像读写的能力、裁掉多余能力，导出 `<键>.vk.json`，再用 `pack_game_shaders.py` 的打包函数写成包。做出的 6,927 个包与 biglawine 鸿蒙着色器流程做出的测试包逐字节相同（`dmsh_vk.py --compare <参考目录> <输出目录>`）。
- **4 个是 main 程序本体内嵌的查询核**（`q_val0`、`q_val8`、`q_dlt0`、`q_dlt8`；Mac 与 iOS 用 `dm/gfx/nvn/nvn_builtin.h` 里的 MSL 版）。它们是手写的，能从源码做：`python3 dm/gfx/tools/pack_builtin_queries.py --output <新目录>` 用 `glslc`（NDK 的 `shader-tools/` 下就有）编译 `dm/gfx/vulkan/kernels/builtin_queries.comp`，写出这 4 个文件。

一套包还可以附带 `vk-pipeline-list.seed`。首次启动、还没有 `files/dm/vk-pipeline-list.bin` 时，引擎在启动期间编好种子里列出的管线，种子覆盖的地方第一次去就不会因为现编管线而卡。`dm/android/tools/merge_warm_lists.py` 把几台设备的 `files/dm/vk-pipeline-list.bin` 合成一个种子。种子只能和录它时的那套包一起用，所以随包发放：`dm/tools/d2rm_android.py --warm-seed <文件>` 把它放进导入包（在耗时的步骤之前先核种子），并记在 `pack_info.txt` 的 `WARM_SEED=` 一行。种子放在仓库外。种子只对首次启动有用：手机上已经有 `files/dm/vk-pipeline-list.bin` 的，重新导入后仍用自己的清单。工具的检查随 `make -C dm/host/tests run` 跑（也可以 `python3 dm/tools/tests/test_warm_seed.py`）。实测见 `docs/android-notes/2026-10-22-first-play-stutter.zh-CN.md`。

## 比 16:9 窄的屏幕（折叠屏内屏）

折叠屏内屏（vivo X Fold3：2480x2200，比例 1.127）比 16:9 窄，按 16:9 出图上下就会留黑边。所以 `front_android.c` 接上 iOS（`front_ios.m`）与鸿蒙（`front_ohos.c`）那套「真全屏」：局内按屏幕比例出图、3D 铺满整屏，游戏界面由宿主按 16:9 摆好并贴底（`dm_uiscreen.c`），图形层把界面那一趟绘制下移（`xbg_set_ui_rect_fn`）。前端各页与读取画面仍是 16:9 居中留边——它们本来就是按 16:9 整页设计的。

触控层（`TouchOverlay.java`）与原生触控布局都按 `front_android_view_rect` 走：局内是贴底的 16:9 界面矩形，局外是居中的 16:9，比 16:9 宽的屏幕（普通手机）= 整个窗口（行为不变）。绘制、命中判定与 `dm_ui_*` 坐标都在这个矩形里；矩形上方那条只有 3D 的区域仍能点世界（游戏侧收到负的 y），点世界再按 `world_rect`/`world_norm` 换回出图画面归一化（同 `touch_ohos.c`）。

出图尺寸缺省 = 屏幕比例、短边 1080，3D 比例缺省补到约 700 高（0.65）：GPU 开销与原来 720p × 0.75 相当，界面比 720p 清晰 2.25 倍。用屏幕原生像素会把 3D 从 540p 抬到 1100p——游戏的 3D 比例下限是 0.5（`hle_oe.c`），骁龙 8 这一档没有能稳住 60 帧的。`DM_ANDROID_RES=<短边>` 覆盖这档，`DM_NATIVE_RES=1` 用屏幕原生像素（跑得动再开），`DM_ANDROID_FULL=0` 关掉真全屏（全程 16:9 留边，同 iPad 的 `DM_IPAD_FULL=0`）。

游戏对界面高有个 720 像素的下限（`dm_uiscreen.c`）。3.3.94012 上实测：分别写 684 / 756 / 792，读回 HUD 球心间距 = 0.667 × 游戏实际排版的高，也就是 684 被按 720 排版——界面因此比我们算的 16:9 条带高、底边溢出画面，覆盖层按 684 摆就整体差几像素。所以宿主改写 `max(宽×9/16, 720)`（前端的出图高同样受这个下限约束，选角页不再溢出），`DM_UI_MIN_H` 可覆盖这个下限；纵向偏移、覆盖层视图矩形、界面字与点按换算都跟着这个值走。

图形层配套两处（`xbg_game.cpp`）：与「认出来的界面绘制」共用同一个投影常量缓冲的绘制也一起下移（小地图的几何用的是另一套顶点签名）；宿主上提到界面矩形上方的贴顶控件，游戏给的剪裁是空矩形，图形层换成画面顶条而不是整块丢掉——真全屏里小地图消失就是这个原因。

覆盖层四条边都要跟着游戏走，而水平基准也不是常数：游戏按 16:9 设计排版，HUD 中线始终在「界面矩形左起 1920 布局单位」= 1173.6 效果图像素处。界面矩形正好 16:9 时它就是矩形中线，比 16:9 窄时（720 下限造成的正是这种）它偏右。所以 `front_android_view_rect` 按当前分辨率算出这个差值，把整个覆盖层的视图矩形整体右移：自绘 HUD、按钮、触点映射一起走，而 `world_rect` 里的 `-vr_x` 又把它加回来，点世界不受影响。在模拟的 Galaxy Z Fold 8 内屏（2448x1848，1.325）与外屏（1972x1248，1.58）上算出来是 0，在 2480x2200 上正好是 HUD 内容需要的那 ~50 像素。

同一块 2480x2200 上还量到两处：真全屏下游戏自己的 HUD 水平基准比 16:9 效果图的中线（1434）右移 44 效果图像素，自绘格子、数字与角标就比游戏腰带的内容偏左约 50 屏幕像素（`TouchOverlay.hudX` 在该情形按游戏的基准画）；右上角小地图与地名会画到画面右边缘之外，真全屏时触控层给一份缺省右安全区（`touch_android.c`）把这整块内移。宽屏这两个值都是 0，行为不变。

已在红米 12T Pro 上验证：2480x2200（格子与腰带内容对齐、小地图可见、地名完整）、2480x1995 / 2480x1900、以及原生 2712x1220。

游戏只接受不超过它启动时那张窗口贴图（`dm_uiscreen.c`）的出图尺寸，所以第一次报出去的值是「上限」，之后报当前值。展开 / 折叠时重算当前值、等比缩进上限里，并推通知 31 让游戏重读。先在外屏启动再展开的，只能缩进启动时给的上限：画面铺满但不如展开着启动清晰。相关回归用例在 `dm/android/tests/test_touch_snapshot.c`（`android_view_rect_coordinates`、`android_world_tap_fullscreen`）。

## 验证与剩余工作

执行根目录贡献检查及 `:app:lintDebug`。纯 Java 输入测试不需要手机：

```sh
javac -encoding UTF-8 -d /tmp/dm-input-tests \
  dm/android/app/src/main/java/com/xiaoboluo/d2r/TextInputRules.java \
  dm/android/tests/TextInputRulesTest.java
java -cp /tmp/dm-input-tests com.xiaoboluo.d2r.TextInputRulesTest
```

存档导出 / 导入（`SaveTransfer.java`，见 `docs/ANDROID.zh-CN.md`「备份与搬存档」）同样只在临时目录里测：

```sh
javac -encoding UTF-8 -d /tmp/dm-save-tests \
  dm/android/app/src/main/java/com/xiaoboluo/d2r/SaveTransfer.java \
  dm/android/tests/SaveTransferTest.java
java -cp /tmp/dm-save-tests com.xiaoboluo.d2r.SaveTransferTest
```

真机验收须分别记录安装、真实 GPU 出图/帧率、建角、进局、移动停止、NPC 交互、背包/技能、声音、后台恢复及保存重进。无窗口宿主帧率不等于渲染帧率。本后端尚未接入 Metal GPU 计时及实际扫描显示时间，缺失读数不能当作零耗时。

Vulkan 当前每次全画，并使用同步宿主翻译（`DM_NVN_SYNC=1`）；上游新增异步路径需独立审计对象生命周期。呈现层仍逐帧等待队列。iOS 技能图、空技能槽菜单、专用数量/属性加点浮层及商店拖动跟随图尚未完整实现，通用控件和系统输入框不代表完整 iOS 功能对齐。提交上游集成前，还须在 Apple 构建机上验证 macOS/iOS 回归。

覆盖层生成器将源码指纹和逐文件哈希写入 `overlay.manifest`，APK 编入同一生成器输入指纹。缺失、不完整或不匹配时，启动界面提示并在宿主线程启动前退出启动流程。须部署完整生成目录，不可把新清单贴到旧资源上，也不可在手机启动时补清单；生成器或布局修改后应重新生成。这项校验不负责认证第三方下载来源。

`gen_romfs_overlay.py` 显式请求只生成 overlay 所需资产，跳过 iOS 技能图集及未使用的技能剪影；完整 `gen_assets.ensure()` 仍要求这些产物。技能图集改核尺寸和解码 RGBA 像素，保留原 sprite SHA256/MD5。生成子进程显式使用 UTF-8/LF，并保留已有只读资源适配器；Windows/Linux 的字节一致性仍须以同一游戏输入和工具版本实测。

Vulkan 兼容路径按实际格式能力选择，不根据 Android 版本推断。启动日志记录 `format_feature_flags2` 与 `depth16_as_d24`；仅 D16 缺线性过滤且 X8_D24 满足全部用途时拓宽深度格式。Vulkan 1.1 版本号本身不等于兼容通过；vivo 应保持 `1 / 0`，Redmi K50 Ultra 仍需单独真机验证。
# 当期iOS触控

安卓复用上游触控状态机及只读技能绑定观测桥。用自己的匹配RomFS在仓外生成绑定索引和图集PNG：

```
python dm/ios/tools/native_art/generate.py <RomFS> --output-dir <仓外native-art>
```

只把`dm_touch_native_art.c`复制到现有`DM_GEN_DIR`。CMake要求该仓外索引与原有宿主生成头同时存在。生成新的overlay和HUD后执行：

```
python dm/android/tools/stage_touch_assets.py --native-art <仓外native-art>/TouchArt --hud <assets>/NativeHUD/v4/hud_v4_ui --overlay <候选overlay>
```

导入完整且已生成最终manifest的候选overlay。技能PNG和HUD图像留在外部资源载荷，不加Git或APK assets；绘制层从已校验导入的`files/dm/overlay`读取。设置`DM_NATIVE_ART_DIR=<仓外native-art>`可让素材采图测试核验仓外索引和像素。五个导航键保留，等完整替代背包流程通过真机验证后再调整。

## Debug性能参数

仅CMake的Debug配置读取`<files>/dm/android-debug.env`，Release不包含读取函数或调用。它与游戏通用`env`不同，只接受`DM_3D_SCALE`、`DM_3D_SCALE_DYN`、`DM_3D_SCALE_FLOOR`，每行一个`KEY=VALUE`。支持空行、`#`注释及CRLF；未知/重复键、文件超过4096字节、行超过127字符、非有限值/错误数字、非法开关、下限高于起点均整份拒绝。起点和下限范围为0.50至1.00，DYN只允许0或1。日志仅记录接受/拒绝，不输出数值。

安卓默认比例上限0.85（其他手机平台0.75）、动态比例开启、下限0.60。固定比例A/B对照示例：

```
DM_3D_SCALE=0.75
DM_3D_SCALE_DYN=0
DM_3D_SCALE_FLOOR=0.60
```

同步仍开启；此文件不能覆盖同步、帧重叠或其他设置。解析器回归位于`dm/android/tests/test_debug_env.c`，可独立于游戏构建运行。

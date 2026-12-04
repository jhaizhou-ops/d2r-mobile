# D2R Mobile

**开源的《暗黑破坏神 II：狱火重生》术士君临兼容层，支持 iOS、macOS、安卓与鸿蒙。** 把你自己购买的 Nintendo Switch 版游戏（含「术士君临」资料片）完整带到 iPhone、iPad 和 Mac 上：原版内核原生执行，整套操作为触屏重做，稳定 60 帧，一秒进局。现在也有原生的 macOS 版（第一版）：Apple 芯片的 Mac 上双击启动，键盘、鼠标、手柄都能用。**v2.0 起有了安卓版**（社区移植）：同一份游戏程序在 ARM64 安卓手机上原生执行，图形在 Vulkan 上重新实现；骁龙 8+ 一代的手机上，营地、邪恶洞穴和奶牛关的战斗都是中位 60 帧，详见下面的「安卓版」；同一套引擎上还有鸿蒙版（社区移植，发布页下载未签名壳、自己重签即可，不用自己构建，见「鸿蒙版」）。Apple TV 4K（第三代 A15）有社区移植（开发者预览），只在作者的实机上到过职业选择画面，详见下面的设备表。

这不是一个「勉强能跑」的技术演示，而是一个打磨到可以天天玩、从开荒一路玩到终局的移动版。

平台：iPhone / iPad（iOS 26 起；iOS 18 – 25 用旧接口版）· Mac（Apple 芯片，macOS 26 及以上；macOS 15 – 25 用旧接口版）· Apple TV 4K（第三代 A15，社区移植，开发者预览）· 安卓手机（ARM64，Android 12 起，Vulkan 1.1；社区移植）· 鸿蒙手机（HarmonyOS NEXT；社区移植，发布页的未签名壳 + 自己重签）· 游戏版本：Switch 版「术士君临」1.0.34.0（对应 PC 版 3.3.94012）· 中文 / English / Español / Русский / 한국어 · 许可证：MIT · **需要自备游戏文件**

游戏版本：全面支持 Switch 最新版 **1.0.35.0**（对应 PC 版 3.4.95035，第十六赛季内容）；**1.0.34.0**（PC 版 3.3.94012，第十五赛季）照样能用，工具按你的游戏文件自动认版本。鸿蒙暂时只支持 1.0.34.0。

English: [README.md](README.md) · Español: [README.es.md](README.es.md)

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/hero_zh.jpg" width="100%" alt="iPhone 上全面屏铺满的游戏画面：地狱难度的哈洛加斯，红门通往秘境">
</p>

## 实机宣传片

<p align="center">
  <a href="https://www.bilibili.com/video/BV1W7pz6CE89/"><img src="https://hubeiqiao.github.io/d2r-mobile/promo/media/cover-zh-v2.jpg" width="100%" alt="点击观看中文实机宣传片"></a>
</p>

[▶ 在 B 站观看](https://www.bilibili.com/video/BV1W7pz6CE89/) · [YouTube](https://www.youtube.com/watch?v=C2LDoMhCtrw)

<sub>1 分 36 秒 · 实机宣传片。点击封面在 B 站观看，也可以选择 YouTube。</sub>

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/touch.jpg" width="49%" alt="触屏战斗，首领血条置顶">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/ipad.jpg" width="49%" alt="iPad 上的真全屏">
</p>

| 100% | 60 帧 | 约 1 秒 | 约 3.8 W |
|:---:|:---:|:---:|:---:|
| 原版玩法，跑的就是原版程序 | 稳定，热机不掉帧 | 从主菜单进到局里 | 60 帧时的整机功耗 |

## 这是什么，不是什么

**是：**

- 游戏自己的 aarch64 程序**直接在设备上执行**，没有模拟 CPU。iPhone 和 Switch 是同一类处理器，程序里只有极少数在苹果内核下不能原样执行的指令被改写，其余逐字节保持原样。所有职业、全部符文之语、恐怖地带、首领、掉落规则、任务流程，都和原版一模一样。
- 游戏需要的平台服务——系统调用、文件系统、图形接口、音频、输入——由一个为苹果平台写的小型宿主提供；图形接口完全重新实现——苹果上用 Metal，安卓上用 Vulkan——中间不经过任何模拟层，着色器由游戏原版离线翻译。
- 一次真正为手机做的移植，而且做到了底：整套触屏操作、全面屏与 iPad 真全屏、手柄支持、省电模式、存档同步、中英西俄韩葡六种语言，以及一整套原版没有的终局玩法与便利功能。

**不是：**

- 不是模拟器，也不是云游戏或串流。
- **不含、也不分发任何游戏内容。** 仓库里没有游戏程序、美术、文字、数据表或着色器，这些都在你自己的机器上、用你自己的文件现做出来（见 [docs/GAME_FILES.zh-CN.md](docs/GAME_FILES.zh-CN.md)）。仓库里带着的是我们为适配而记录的接口信息——着色器的接口描述、图形接口的函数表、程序内的地址等——逐项列在 [docs/DERIVED.zh-CN.md](docs/DERIVED.zh-CN.md)。
- 不支持联机，游戏完全离线运行，不需要任何联网账号。

## 经过实战检验

内测的 **44 台** iPhone 与 iPad——35 台登记设备（25 台 iPhone、10 台 iPad），加上 9 个 TestFlight 账号各一台——**全部顺利完成了普通、噩梦、地狱三个难度的多角色通关**，体验极佳。从 6 GB 内存的 iPhone 14 Pro Max 到最新的 iPad Pro，没有一台掉队。

| | 机型 |
|---|---|
| iPhone | 14 Pro Max、15、15 Pro、15 Pro Max、16 Plus、16 Pro、16 Pro Max、17 Pro Max 等 |
| iPad | iPad Air、iPad mini、iPad Pro 11 寸与 12.9 / 13 寸（含 M2、M4）等 |
| 最低实测机型 | **iPhone 14 Pro Max（A16，6 GB 内存）：60 帧完美运行** |

iPhone 与 iPad 共用一个安装包。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/act1.jpg" width="19%" alt="第一幕">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/act2.jpg" width="19%" alt="第二幕">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/act3.jpg" width="19%" alt="第三幕">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/act4.jpg" width="19%" alt="第四幕">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/act5.jpg" width="19%" alt="第五幕">
</p>

## 极速、流畅、省电

真机实测（iPhone 17 Pro Max）：

| 项 | 读数 |
|---|---|
| 局内帧率 | **60 帧**，稳定，热机不掉帧 |
| App 启动 | 0.15 秒 |
| 到主菜单 | 约 1 秒 |
| 从主菜单进到局里 | **约 1 秒** |
| 一键重开，回到局里 | 约 1.2 秒 |
| 换幕时最长的一帧 | 约 0.1 秒 |
| 整机功耗，60 帧 | **约 3.8 W**（营地，亮度 50%），满电可连续玩近 5 小时 |
| 整机功耗，省电模式 30 帧 | **约 1.85 W**，约为 60 帧时的一半，续航约翻倍 |

<sub>测量条件：功耗为 2026-10-10 在 iPhone 17 Pro Max 上量的整机功耗，第一幕营地站立，亮度 50%，60 帧与省电模式同场景；续航由实测功耗与电池容量换算，不是从满电玩到没电。启动与入局时间为 2026-10 同机型实测；帧率与换幕为 2026-10-12 同机型进局后走图、换幕的读数。</sub>

安装包只有一百多 MB；游戏资源（约 5.6 GB）单独放进手机，升级 App 时存档和资源都不动。

之所以能这么快：程序是原生执行的，没有一条指令经过模拟；图形直接走 Metal；着色器全部离线翻译、预先编好，进新场景不用现编。旧机型（A16 及更早，如 iPhone 14 系列、iPhone 15）不支持游戏原本的贴图压缩格式，要用你自己的游戏文件另做一份贴图包，同样满帧——做法见 [docs/LEGACY_DEVICES.zh-CN.md](docs/LEGACY_DEVICES.zh-CN.md)。

## 为手指重新设计

这不是把手柄按键贴到屏幕上。每一个面板、每一种操作都按手指重新做过，设计原则只有一条：**沿用原版的界面语言，靠手势而不是往屏幕上加按钮**；字号和点击范围按手指大小重新设计。上手就会，玩久了也顺。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/touch_game.jpg" width="49%" alt="触屏界面：摇杆与技能键">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/belt.jpg" width="49%" alt="腰带与药水">
</p>

- **走**：摇杆移动，斜推方向精准；点 NPC、点地面自动寻路；门、传送门、洞口整扇都能点中。
- **打**：技能按钮按下就放、按住连放、**拖动朝任意角度瞄准**，附近有怪自动锁定。两组技能；副手技能一键放——自动换武器、放技能、换回来，按钮上显示剩余次数。
- **首领血条**固定在屏幕顶部，显示剩余百分比。
- **物品**：单击、双击、长按、拖放全部跟手。双击装备直接穿上或卸下，拖到商人面板任意位置就能卖；成叠物品双击取 1 个、长按取 3 个；长按背包空格一键整理。
- **文字**：用系统键盘输入，角色名可以用中文，留空随机取名。
- **屏幕**：iPhone 19.5:9 全面屏铺满，避开刘海和圆角；iPad 游戏画面铺满整块屏幕，打开功能页时界面自动居中；3D 画面可加亮。

### 手柄

接上手柄、按任意键，界面自动换成原版手柄布局，每个面板底部带按键提示；碰一下屏幕，立刻回到触屏界面。物品栏、储藏箱、技能树、编年史、设置页全程手柄可操作，键位与 Switch 一致。接的是 Xbox 手柄时会自动换成 PC / Xbox 版的键位（下确认、右返回），按键提示也换成 Xbox 的图标，不用去设置里开。接的是 PlayStation 手柄（DualSense 或 DualShock 4）时，按键提示自动换成游戏原版的 PS 图标（✕ 确认、○ 返回），由 [@Ti800](https://github.com/Ti800) 贡献（[#119](https://github.com/jhaizhou-ops/d2r-mobile/pull/119)）。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/pad_game.jpg" width="49%" alt="接手柄时的界面">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/pad_inv.jpg" width="49%" alt="手柄操作物品栏，底部有按键提示">
</p>

## 原版之上的新玩法

原版通关只是开始。我们在不动原版规则的前提下，加了一整套让人刷得停不下来的终局内容。

### 秘境

通关地狱后从哈洛加斯的红门进入。共 100 层，怪物逐层变强；15 分钟内攒满进度、打倒守护者即过关。每过 2 层 +1 技能点、+5 属性点，技能等级上限从 20 提到 40；每 10 层有首通奖励；打通 10 层解锁佣兵的六个新装备位。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/rift_panel_zh.jpg" width="40%" alt="秘境选层面板">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/rift_game.jpg" width="58%" alt="秘境里的战斗">
</p>

### 终局首领连战、极乐世界、刷怪积分牌

- **终局首领连战**：地狱难度通关后开启，共 12 关；第 11 关是暗黑克隆，第 12 关是超级三首领。
- **极乐世界模式**（建角时勾选）：暗金 ×5、套装 ×3、符文 ×5，「不掉落」的概率缩小十倍，首领每次都按首杀掉落。
- **刷怪积分牌**：每个首领的击杀次数、首杀时间、出了多少暗金与套装、最快和平均用时。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/score.jpg" width="49%" alt="刷怪积分牌">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/ely.jpg" width="49%" alt="建角时选择极乐世界模式">
</p>

### 仓库：装备党的收纳天堂

- **编年史仓库**：每件已鉴定的暗金、套装各有固定一格，所有角色共用，可搜索、存取；「存放」按钮一键把背包和魔盒里的暗金、套装收进去。
- **储藏箱**加宽到 14 列，个人仓库 5 页，共享仓库 5 页。
- **珍宝匣**：宝石、符文、材料三页合成一页，中间就是魔盒的合成格，找东西、做合成不用来回翻页。往个人页或共享页里存的符文、宝石、材料会自动归进来。
- **百宝囊**：扩展背包。野外的符文、宝石自动收进来，不占背包格。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/trove.jpg" width="49%" alt="珍宝匣：宝石、符文、材料与合成格合在一页">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/vault.jpg" width="49%" alt="编年史仓库">
</p>

### 省心刷宝

| | |
|---|---|
| 增益技能自动补 | 学了的增益技能不用摆在技能栏上：身上的增益没了，站定的那一刻自动补放；副手武器带的增益（如战争召唤）自动换手、补上、再换回 |
| 药水与腰带 | 自动喝药分两档：生命低于 50% 喝红药，低于 30% 喝紫药；**佣兵同样自动喂药**。腰带有空位自动捡起地上的药水；双击腰带空格一键补满 |
| 掉落过滤 | 进噩梦起自动启用原版的战利品过滤器，把杂物藏起来：噩梦轻筛，地狱重筛 |
| 自动拾取 | 低号符文和宝石自动收进百宝囊，高号的留给你亲手捡 |
| 高价值掉落提醒 | 高级符文和暗金冒光柱、换一个落地音，手机按价值震动轻、中、重三档 |
| 符文之语助手 | 长按带孔底材，列出能做的符文之语和属性；符文齐了一键镶嵌 |
| 小地图指引 | 每张地图标出小站和出入口，并写上传送点和入口通向的区域名（iOS / Mac）；所有任务终点上图；目标在画面外时贴着屏幕边写名字 |
| 省掉的琐事 | 鉴定免费、回城免费、进局直接落在传送小站旁、一键重开、商人货架可刷新、找阿卡拉洗点免费且不限次数 |
| 存档 | 切后台、划掉、退出都立刻存盘；iCloud 多设备同步（需要付费开发者账号签名） |
| 娱乐模式（实验） | 越肩视角与第一人称：右半屏拖动看四周、画面外怪物指针、地图上的人物朝向指针（[说明](docs/over-the-shoulder-camera.zh-CN.md)；与 [@yyan160](https://github.com/yyan160) 合作，[#165](https://github.com/jhaizhou-ops/d2r-mobile/pull/165)） |

多数功能能在游戏里「选项 → 自定义」页逐项开关。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/rw.jpg" width="32%" alt="符文之语助手">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/tomb.jpg" width="33%" alt="小地图标出任务终点">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/map.jpg" width="33%" alt="全屏地图">
</p>

### 中文、英文、西班牙语、俄语、韩语与葡萄牙语

整个游戏可在「选项 → 自定义」里切换中文、英文、西班牙语、俄语、韩语或葡萄牙语（六项、两行三列），重启后界面就是所选语言；第一次打开时跟随设备语言（西班牙的西语用原版 esES 文字，其他地区的西语用拉美 esMX 文字；葡语用原版 ptBR 文字）。英文、西语、俄语、韩语和葡语下，物品、技能、怪物名沿用原版译名，我们新增的内容——秘境、编年史、设置页、手势提示、地图名牌——也全部配了对应语言（物品注释只有中文与西语）。语音：中文界面配中文语音；俄语、韩语、葡语界面在你的游戏文件里带对应配音时（用完整游戏数据出的包都带）配原版俄语、韩语、葡语语音，否则配英文；其余配英文语音。韩语由 [@soulsakura](https://github.com/soulsakura) 贡献（[#118](https://github.com/jhaizhou-ops/d2r-mobile/pull/118)）。

<p align="center">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/en_game.jpg" width="58%" alt="英文界面下的游戏画面">
  <img src="https://github.com/jhaizhou-ops/d2r-mobile/releases/download/assets/en_panel.jpg" width="40%" alt="英文的秘境面板">
</p>

## 怎么做到的

```mermaid
flowchart LR
    G["你的游戏文件<br/>（程序 + 资源）"] --> P["改写器<br/>只改少数指令"]
    G --> S["着色器翻译<br/>原版 → Metal"]
    P --> H["宿主<br/>系统服务"]
    S --> X["图形层<br/>Metal 上的图形接口"]
    H --> A["iOS App<br/>触屏与界面"]
    X --> A
```

| 部分 | 位置 | 做什么 |
|---|---|---|
| 程序改写器 | `dm/tools/patch_nso.py` | 只改写在苹果内核下不能原样执行的少数指令（线程指针寄存器、系统调用、计时器），程序其余部分逐字节保持原样 |
| 宿主 | `dm/host` | 装载改写后的程序，提供它调用的平台服务 |
| 图形 | `dm/gfx` | 在 Metal 上实现游戏用的图形接口；着色器由游戏原版离线翻译 |
| iOS App | `dm/ios` | App 外壳、触摸操作与界面 |
| 安卓 App | `dm/android` | 安卓外壳、触屏覆盖层、Vulkan 呈现 |
| 鸿蒙 App | `dm/harmony` | 鸿蒙外壳（ArkTS + N-API），与安卓共用宿主和 Vulkan 引擎 |
| Vulkan 图形层 | `dm/gfx/vulkan` | 在 Vulkan 上实现同一套图形接口（安卓、鸿蒙共用；引擎来自鸿蒙移植） |
| 验证 | `dm/verify` | 核对改写后的代码与原版行为完全一致，以及每次改动都要过的回归闸门 |

**为什么可信：** 稳定不是靠运气。测试与验证工具是项目的一部分——宿主与图形层的单元测试、对每一处改写指令的等价核对、触摸界面的脚本化走查回归、真机冒烟。从 `make -C dm/host/tests run`、`make -C dm/gfx/tests run` 与 `dm/verify/regress.sh` 开始（都在下面第 2 步准备的 Python 环境里跑；`regress.sh` 另需 `brew install llvm`）。怎么参与见 [CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)。

## 安卓版（v2.0 新增）

安卓手机和 Switch 一样是 ARM64 处理器，所以和苹果上一样，游戏自己的程序直接在手机上执行，没有模拟 CPU。这一版把整套宿主——系统调用、文件系统、音频、输入、存档——原样带到了安卓上，图形层换成 Vulkan：NVN→Vulkan 的回放引擎来自 [@biglawine](https://github.com/biglawine) 的鸿蒙移植，安卓 App、触屏、Vulkan 呈现和一整轮在真机上逐项测量的性能优化由 [@yyan160](https://github.com/yyan160) 完成（[#113](https://github.com/jhaizhou-ops/d2r-mobile/pull/113)）。苹果版和安卓版用的是同一份宿主代码，以后的改动两边一起受益。

合作者的真机实测（产品缺省设置：3D 渲染比例上限 0.85，按掉帧动态调低）：

| 手机 | 读数 |
|---|---|
| Redmi K50 Ultra（骁龙 8+ 一代，Adreno 730，Android 15） | 营地、邪恶洞穴战斗、奶牛关战斗：**中位 60 帧**，GPU 每帧约 14–15 ms |
| OnePlus 13（Adreno 830） | 能玩；营地里有一种光效出现时，偶尔会闪过一瞬的小黑块，正在查 |

最低要求：ARM64，Android 12（API 31）及以上，显卡支持 Vulkan 1.1。

**现在怎么用**：装发布页的 `D2RMobile-android.apk`（不含任何游戏内容），在电脑上用你自己的游戏文件跑 `python3 dm/tools/d2rm_android.py <Update 目录> <输出目录>` 做出导入包（`android` 文件夹：改写后的游戏程序、全部 Vulkan 着色器包、触屏覆盖层与几张数据表），把它和游戏资源（`data` 文件夹）一起拷到手机的 `Download/S2X/D2R Mobile/`，打开 App 会带进度条自己导入。不用 adb，也不用自己编 APK。完整步骤见 [docs/ANDROID.zh-CN.md](docs/ANDROID.zh-CN.md)。触屏控件和 iPhone 版同一套画法（按钮底座、银灰技能剪影、摇杆），面板打开时不再压着虚拟手柄圆钮。和 iOS 版相比，还没做完的是几处触屏细节：空技能格菜单、加点浮层、商店拖动时跟着手指的物品图。

开发进度、每一轮的实测记录与待办在 [docs/ANDROID_COLLABORATION.zh-CN.md](docs/ANDROID_COLLABORATION.zh-CN.md) 和 [docs/android-notes/](docs/android-notes/)。鸿蒙版见下一节。

## 鸿蒙版（v2.0 新增）

鸿蒙 NEXT 应用（`dm/harmony`）由 [@biglawine](https://github.com/biglawine) 完成（[#114](https://github.com/jhaizhou-ops/d2r-mobile/pull/114)），和安卓用同一份宿主和同一套 Vulkan 引擎。作者在 Mate 90 Pro Max（马良 955）上实测：罗格营地按住摇杆 59.7 帧，上屏间隔 p50 16.6 / p99 18.1 ms。

**怎么用**：和 iOS 的壳一个思路。发布页有一个**不含任何游戏内容的未签名安装包**（`D2RMobile-harmony-shell-unsigned.hap`）；鸿蒙 NEXT 只装用你自己的开发者证书签名的应用，所以你用自己的调试证书把它重签、装上，不用自己编应用。再在电脑上用你自己的游戏文件跑 `python3 dm/tools/d2rm_android.py --target ohos <Update 目录> <输出目录>` 做出运行包，和游戏资源一起放进手机上的「D2R Mobile」文件夹，打开应用选它导入。完整步骤见 [docs/HARMONYOS.zh-CN.md](docs/HARMONYOS.zh-CN.md)。作者在 Mate 90 Pro Max 上把「重签 → 安装 → 首次导入 → 进局 → 保存退出」整条走通，连续三次冷启动都正常；需要华为开发者账号（DevEco Studio 能自动生成调试证书与登记设备）。

## 支持哪些设备

最低要求：**A14 / M1 及以后的芯片**——本项目的图形层要用 Metal 3，苹果从 A14 / M1 起才支持（依据：苹果的[Metal 支持的设备](https://support.apple.com/102894)、[Metal 功能表](https://developer.apple.com/metal/Metal-Feature-Set-Tables.pdf)）。

| 设备 | 能不能玩 | 怎么做 | 把握程度 |
|---|---|---|---|
| **iPhone / iPad，A17 Pro 及以后**（iPhone 15 Pro 起、iPhone 16 起、M 系列芯片的 iPad） | 直接玩 | iOS 26 及以上用默认的壳 / 默认构建；iOS 18 – 25 用 iOS 18 的壳 / [旧接口版](docs/OLDER_SYSTEMS.zh-CN.md) | 主力机型，日常在玩 |
| **iPhone Duo**（折叠屏） | 直接玩，展开、折叠时画面跟着换尺寸 | 发布页的壳已用 Xcode 27.1 出；自己用 Xcode 构建要用 27.1，内屏才能铺满（见 [docs/DEPENDENCIES.zh-CN.md](docs/DEPENDENCIES.zh-CN.md)） | v2.0 起支持。已在 Mac 上按 iPhone Duo 模拟器给出的内外屏尺寸来回切验过（模拟器本身跑不了游戏的图形层）；拿到真机后会实测，有真机的玩家也欢迎开 Issue 告诉我们 |
| **iPhone / iPad，A16 及更早**（iPhone 14 全系、iPhone 15 / 15 Plus、iPhone 13 系列等） | 可以玩，多一步 | 按 [docs/LEGACY_DEVICES.zh-CN.md](docs/LEGACY_DEVICES.zh-CN.md) 用自己的游戏文件做一份老机型补充包，做安装包时带上它；系统同上一行分 iOS 26 / iOS 18 – 25 | 已有玩家实测：iPhone 14 Pro Max（A16，6 GB）60 帧；iPhone 13 Pro Max（A15，6 GB）30 帧档 |
| **4 GB 内存的设备**（如 iPad mini 第 6 代、iPad Air 第 4 代） | 能进游戏，内存很紧（在继续优化内存） | 同 A16 及更早那一行（带老机型补充包） | 已有玩家实测：iPad mini 6（A15，4 GB，iPadOS 27）第一幕实际玩了几分钟，画质自动降低后 50–58 帧，但一直收到系统内存告警、离系统内存上限只剩约 560 MB，怪多特效多的场景可能被系统结束；更早的版本上 iPad Air 4（A14，4 GB）启动几秒即被系统结束 |
| **A14 芯片、6 GB 及以上内存**（如 iPhone 12 Pro / 12 Pro Max） | 尚无报告 | 同 A16 及更早那一行 | 欢迎试过的人开 Issue 告诉我们结果 |
| **A13 及更早的芯片**（如 iPhone 11 系列、2020 年的 iPad Pro） | 不支持 | — | 图形芯片不支持 Metal 3（玩家在 iPad Pro A12Z 上实测；苹果依据见表上方）；App 启动时会直接提示，不会闪退 |
| **Mac，Apple 芯片** | 直接玩（原生 macOS App） | macOS 26 及以上用默认出法；macOS 15 – 25 用[旧接口出法](docs/OLDER_SYSTEMS.zh-CN.md)。键盘、鼠标、手柄都能玩，各自能做什么见 [docs/MAC.zh-CN.md](docs/MAC.zh-CN.md) | 已有玩家在 macOS 15.7.7 上实际玩过旧接口版 |
| **Apple TV 4K（第三代 A15）** | 社区移植（[@yinqingyan](https://github.com/yinqingyan)，经作者同意按 MIT 许可贡献），开发者预览 | 照 [dm/tvos/README.md](dm/tvos/README.md) 构建并把游戏文件、老机型补充包拷进 App；只能在实机上跑，模拟器跑不了；存档放在系统可清理的 Caches 目录里 | 已在实机上到达职业选择画面；进游戏、手柄全键位、存档尚未验证，维护者没有实机测试过 |
| **鸿蒙手机**（HarmonyOS NEXT，API 26） | 能玩（社区移植） | 发布页的未签名壳用自己的调试证书重签 + 用自己的游戏文件做的运行包，见 [docs/HARMONYOS.zh-CN.md](docs/HARMONYOS.zh-CN.md) | 作者实测：Mate 90 Pro Max 上重签、安装、导入、进局、保存退出走通 |
| **安卓手机**（ARM64，Android 12 起，Vulkan 1.1） | 可以玩（社区移植） | 发布页的 APK + 用自己的游戏文件做的导入包，见 [docs/ANDROID.zh-CN.md](docs/ANDROID.zh-CN.md) | 合作者实测：Redmi K50 Ultra 中位 60 帧；OnePlus 13 能玩，偶有一瞬的小黑块；vivo X200 Ultra 上试玩过 |
| **Intel 芯片的 Mac** | 不支持 | — | — |

**App 里弹的框是什么意思**

- **「这台设备要多做一步」**：这台手机可以玩，只是做安装包时没有带上老机型补充包。照 [docs/LEGACY_DEVICES.zh-CN.md](docs/LEGACY_DEVICES.zh-CN.md) 做好补充包、带着它重新做一次安装包再装，就能进游戏。
- **「暂不支持本机型……iPhone 15 Pro 及以后可以玩」**：这是 v1.0.9 以前的旧文字。用的是旧版本，更新到最新版本即可；A16 及更早的机型照上一条做。

**自己做的包和我们内测包的差别**：公开版可以用免费的 Apple ID 自己做包、自己装。内测包里有三样公开版没有：iCloud 存档同步（需要 App 带着 iCloud 的签名权限，自己签的包没有）、App 内下载补充包与资源、新版本提醒（这两样要用到我们自己的服务端）。游戏本身和我们加的玩法两边一样。

## 开始使用

不管用哪种设备玩，都要先有**你自己购买的游戏的文件**：Switch 版《暗黑破坏神 II：狱火重生》本体加「术士君临」资料片，更新到 1.0.34.0 或 1.0.35.0（主机上显示的版本号；分别对应 PC 版的 3.3.94012 与 3.4.95035，本仓库的目录名和工具里固定用 3.3.94012 这个名字，两版都放这里）。本项目是按带这部资料片的版本做的，没有资料片的情况不支持、也没有验过。怎么准备见 [docs/GAME_FILES.zh-CN.md](docs/GAME_FILES.zh-CN.md)。

> 本项目只提供工具与不含任何游戏内容的安装壳。我们不提供、不认可、也不对任何第三方分发游戏资源、游戏主程序或含游戏内容的安装包的行为负责。请只使用你自己合法拥有的游戏文件。

本项目基于 Switch 版 1.0.34.0（对应 PC 版的 3.3.94012）实现，也支持 1.0.35.0（PC 版 3.4.95035）：工具按主程序的构建号认版本，把写死的地址逐个换到 1.0.35.0 里的同一处（`dm/tools/port_map.py`）。其他版本会被拒绝。已有社区用户反馈，参照仓库结构自行适配了其他版本并成功运行。规则表按游戏版本分组存放（`dm/tools/patch_nso.py` 里按主程序的构建标识分组），欢迎把你适配的版本提交回来。

**先对一下你的设备**，按下表找到你该走的那一节；上面「支持哪些设备」那张表告诉你苹果设备该用哪种构建、要不要多做一份老机型补充包。

| 你的设备 | 怎么做 | 步骤 |
|---|---|---|
| iPhone / iPad，手上有 Apple 芯片的 Mac（最省事） | 用 S2Arm 一键出包、装机 | 下面「最省事：用 S2Arm 一键出包」 |
| iPhone / iPad，手上有 Apple 芯片的 Mac | 从源码完整构建 | 下面「有 Mac：三步」 |
| iPhone / iPad，没有 Mac | 下载不含游戏内容的壳，在 Windows / Linux 上把游戏内容做进去 | 下面「没有 Mac：壳 + 做包工具」与 [docs/NO_XCODE.zh-CN.md](docs/NO_XCODE.zh-CN.md) |
| Mac（Apple 芯片） | 出一个原生 macOS App | 下面「在 Mac 上直接玩」与 [docs/MAC.zh-CN.md](docs/MAC.zh-CN.md) |
| 安卓手机 | 装发布页的 APK，用电脑做一份导入包拷进手机 | 下面「安卓」与 [docs/ANDROID.zh-CN.md](docs/ANDROID.zh-CN.md) |
| 鸿蒙手机 | 用自己的调试证书重签发布页的未签名壳，用电脑做一份运行包拷进手机 | 下面「鸿蒙」与 [docs/HARMONYOS.zh-CN.md](docs/HARMONYOS.zh-CN.md) |

iPhone / iPad 的两种做法对比：

| | 有 Mac | 没有 Mac |
|---|---|---|
| 电脑 | Apple 芯片的 Mac，装好 Xcode | Windows / Linux / 没装 Xcode 的 Mac |
| 做法 | 从源码完整构建 | 下载不含游戏内容的「壳」，用工具把你的游戏内容做进去，再用自签工具装机 |
| 现状 | 主路，上面的一切都出自它 | Windows 上从做包到真机游玩整条走通，两个系统做出的游戏程序逐字节相同；只剩用自签工具签名这一步等你来反馈 |
| 说明 | 下面三步 | [docs/NO_XCODE.zh-CN.md](docs/NO_XCODE.zh-CN.md) |

签名用的 Apple 账号：付费的开发者账号功能最全；免费的 Apple ID 也可以（没有 iCloud 存档同步，每 7 天要重新签名重装）。完整的依赖清单见 [docs/DEPENDENCIES.zh-CN.md](docs/DEPENDENCIES.zh-CN.md)。

### 最省事：用 S2Arm 一键出包（推荐）

[S2Arm](https://github.com/jhaizhou-ops/S2Arm) 是我们的通用 Switch 移植启动器，D2R Mobile 是它登记的第一个「下游深度方案」：在 S2Arm 里导出这款游戏时，它会问你用不用 D2R Mobile 方案；选了之后出包的底层就是本仓库，导入、出包、装机、推游戏资源都在 S2Arm 里点按钮完成，不用开终端，也不用自己装做包工具。

1. 在 Apple 芯片的 Mac 上装 S2Arm（[s2arm.com](https://s2arm.com)），按它的环境检查装好缺的组件；在 Xcode 里登录你的 Apple ID（签名用）。
2. 把你的游戏包（.xci / .nsp，含 1.0.34.0 或 1.0.35.0 更新）和 prod.keys 放进 S2Arm。
3. 在「导出」页勾 iPhone / iPad、点「开始导出」，弹出确认页时选「用 D2R-Mobile 方案」；做完点「装到 iPhone」。手机上会多一个 D2R Mobile App，游戏资源由 S2Arm 推进去，打开直接进主菜单。

现状：iPhone / iPad（iOS 26 及以上）已走通（Mac 上出包，Wi-Fi 装到 iPhone 进局）；iOS 18 – 25 的旧接口版还没接进 S2Arm。安卓、鸿蒙、Mac 原生版和 Windows 版 S2Arm 还没接上，走下面各节。S2Arm 用的是本仓库每个发布版附带的 `D2RMobile-s2arm-bundle.zip`，两边的约定见 [docs/S2ARM.zh-CN.md](docs/S2ARM.zh-CN.md)。

### 有 Mac：三步

1. 把游戏文件放进工作区（缺省 `~/dm-work`，或设 `DM_ROOT`）：

   ```
   ~/dm-work/data/switch/3.3.94012/Update/ExeFS/    main、sdk、subsdk0
   ~/dm-work/data/switch/3.3.94012/Update/RomFS/    data/…
   ```

2. 准备工作区。这一步检查工具、改写游戏程序、把游戏的着色器翻译成 Metal。第一次较久，之后已做过的会跳过。

   ```
   ./setup.sh
   source ~/dm-work/build/cache/dm/venv/bin/activate     # 之后的命令都在 setup 准备好的 Python 环境里跑；换过 DM_ROOT 的话把 ~/dm-work 换成它
   ```

3. 填好签名信息，出 App：

   ```
   cp dm/ios/local.env.example dm/ios/local.env     # 填 DM_TEAM_ID 与 DM_BUNDLE_ID；免费 Apple ID 另填 DM_FREE_ACCOUNT=1 与 DM_IOS_UDID，构建时手机连着
   cd dm/ios && ./run.sh build    # 缺省同时面向 iPhone 与 iPad；只要 iPhone：DM_DEVICE_FAMILY=1 ./run.sh build
   ```

装到手机上第一次打开，App 会要「游戏资源文件夹」——就是游戏文件里的 18 个资源档案，怎么放见 [docs/GAME_FILES.zh-CN.md](docs/GAME_FILES.zh-CN.md) 的「手机上要放的那个游戏资源文件夹」一节。

`./setup.sh check` 是体检：逐项报告这台电脑、工具、游戏文件、签名配置的状态，缺的每一项都给出去哪拿和下一步命令，不做任何改动。手上是一整个游戏包（`.xci` / `.nsp`）时，`./setup.sh <游戏包> <prod.keys>` 会先把游戏文件取出来放到位再接着准备（要先装 hactool）；本体与更新是分开的两个包时两个都给：`./setup.sh <本体> <更新> <prod.keys>`。每次更新到新的提交之后都要再跑一遍 `./setup.sh`：它会按当前源码重出改写产物与着色器库（已是最新的步骤会跳过）。它还会改写仓库里三个随工具指纹变化的文件（`dm/gfx/tools/dmsh_chain.lock`、`dm/gfx/nvn/dmsh_chain.h`、`dm/gfx/nvn/c1_full.tsv`），这是预期的，不要提交它们。

### 在 Mac 上直接玩

同一份 `./setup.sh` 做完之后，再跑一条命令就能出一个原生的 macOS App，双击启动，键盘、鼠标、手柄都能用，不需要开发者账号：

```bash
source ~/dm-work/build/cache/dm/venv/bin/activate
dm/tools/mac_app.sh                  # macOS 26 及以上：产出 ~/dm-work/out/macapp/D2R Mobile.app
DM_MAC_M3=1 dm/tools/mac_app.sh      # macOS 15 – 25：产出 D2R Mobile M3.app
```

界面用原版的手柄版界面。键盘：空格确认、Esc 返回、回车、`=` 键开菜单 / 新角色，W A S D 移动，其余手柄键各有对应。鼠标：点怪、NPC、物件会走过去交互，底部的技能格、药水格、按键提示、面板里的按钮和页签、建角时的职业、小地图都能点；点空地会走过去、按住一直走，点怪是攻击，物品的双击和拖放也认鼠标。用键盘时屏上的按键提示直接显示键盘键名。存档在这台 Mac 上（要 iCloud 同步需付费开发者账号、带 `DM_MAC_ICLOUD=1` 构建，见 [docs/MAC.zh-CN.md](docs/MAC.zh-CN.md)），可以从 iPhone / iPad 手工导入。键位表、建角怎么按、鼠标能做什么、导入步骤和已知不足，见 [docs/MAC.zh-CN.md](docs/MAC.zh-CN.md)。键盘、实体手柄这几项还未经真人操作，你试过的话，请告诉我们结果。

### 安卓

不用 Mac、不用 adb、不用自己编 APK，Windows / Linux / Mac 电脑都行（目前在 Mac 上走通）。完整步骤、要装的工具和出错时怎么办见 [docs/ANDROID.zh-CN.md](docs/ANDROID.zh-CN.md)。

1. 准备游戏文件，和苹果版相同（[docs/GAME_FILES.zh-CN.md](docs/GAME_FILES.zh-CN.md)）。
2. 在电脑上做导入包：

   ```
   python3 dm/tools/d2rm_android.py <游戏文件的 Update 目录> <输出目录>
   ```

3. 用 USB 把做出来的 `android` 文件夹和游戏资源 `data` 文件夹拷到手机的 `Download/S2X/D2R Mobile/`。
4. 从[发布页](https://github.com/jhaizhou-ops/d2r-mobile/releases)下载 `D2RMobile-android.apk` 装上，打开后允许「所有文件访问」，App 自己导入并进游戏。

源码要与 APK 同一个发布版本；换新版本时 APK 和导入包一起换，存档保留。想自己从源码编 APK 的，见 [dm/android/README.zh-CN.md](dm/android/README.zh-CN.md)。

### 鸿蒙

不用自己编应用。要有华为开发者账号和 DevEco Studio（用它带的签名工具与 `hdc`，也能自动生成调试证书、登记手机）。完整步骤、命令和出错时怎么办见 [docs/HARMONYOS.zh-CN.md](docs/HARMONYOS.zh-CN.md)。

1. 准备游戏文件，和苹果版相同（[docs/GAME_FILES.zh-CN.md](docs/GAME_FILES.zh-CN.md)）。
2. 从[发布页](https://github.com/jhaizhou-ops/d2r-mobile/releases)下载未签名壳 `D2RMobile-harmony-shell-unsigned.hap`，用自己的调试证书和 profile 重签（`hap-sign-tool sign-app`），再 `hdc install -r` 装到手机。
3. 在电脑上做运行包：

   ```
   python3 dm/tools/d2rm_android.py --target ohos <游戏文件的 Update 目录> <输出目录>
   ```

4. 在手机上建「D2R Mobile」文件夹，`data/` 放游戏资源、`dm/` 放上一步做出的运行包，打开应用点「导入」选这个文件夹。

源码要与壳是同一个发布版本；换新版本时用同一套签名重签新壳覆盖安装，存档保留。这几步由作者在 Mate 90 Pro Max 上走通。

### 没有 Mac：壳 + 做包工具

从本仓库的[发布页](https://github.com/jhaizhou-ops/d2r-mobile/releases)下载我们预先做好的、不含游戏内容的「壳」安装包（`D2RMobile-shell-build-input.zip`；iOS 18 – 25 用 `D2RMobile-shell-ios18-build-input.zip`），加上你自己的游戏文件，在 Windows 或 Linux 上做出安装包，再用自签工具签名装机。壳是做安装包的原料，不能直接装来玩（直接装上去只会弹框说明、不会进游戏）；换新版本时要用新版的壳重新做一次安装包。只有走这条路时，因为做包的电脑上没有苹果的着色器编译器，手机**第一次启动**要花约 7 分钟把着色器编完（一次性，带进度条）；用 Xcode 构建的包没有这一步。步骤与每一步的验证现状见 [docs/NO_XCODE.zh-CN.md](docs/NO_XCODE.zh-CN.md)。

## 已知限制

| 项 | 现状 |
|---|---|
| 联机 | 不在范围内，完全离线 |
| 安卓版 | 几处 iOS 触屏细节（空技能格菜单、加点浮层、商店拖动跟手图）没做完，见上面「安卓版」 |
| `.nsp` / `.xci` 两种游戏包 | 工具只核对主程序的版本，不区分包的格式；我们自己用 `.xci` 走过全程，有网友反馈 `.nsp` 格式的游戏包也完美兼容 |
| 用自签工具（Sideloadly、AltStore 等）签名装机 | 没验过，欢迎开 Issue 告诉我们结果 |
| Linux 上做包 | 没验过（Windows 与 Mac 上验过） |
| 没升到 iOS 26 / macOS 26 的设备 | 可以玩，用旧接口版（最低 iOS 18.0 / macOS 15.0）：[docs/OLDER_SYSTEMS.zh-CN.md](docs/OLDER_SYSTEMS.zh-CN.md)；完整的设备表见上面「支持哪些设备」 |
| A16 及更早的机型（iPhone 14 系列、iPhone 15 / 15 Plus 等） | 可以玩，要多做一份老机型贴图包并带着它构建 App：[docs/LEGACY_DEVICES.zh-CN.md](docs/LEGACY_DEVICES.zh-CN.md)。App 提示「这台设备要多做一步」（旧版本显示的是「暂不支持本机型」）就是缺这一步 |
| 物品注释里的「一句点评」与「旧译名对照」 | 两张内容表不随仓库提供，可自备，见 `dm/ios/tools/annot/README.zh-CN.md` |

## 参与与反馈

- 遇到问题请开 Issue（有模板）；能附上暂停菜单里「分享诊断日志」导出的文件最好。
- 没验过的那几项，走通或走不通都值得告诉我们。
- 想改代码：先跑通上面的测试入口，每次改动都要过回归闸门。

**往别的平台走：** 这套做法不限于 iPhone 和 iPad。Apple 芯片的 Mac 已经有了原生版本（见上面「在 Mac 上直接玩」），用的是同一份游戏程序和同一个宿主；Apple TV 也已有社区移植（开发者预览，见设备表）。安卓也已经走通了：v2.0 起有了社区移植的安卓版（见上面「安卓版」），用的是同一份宿主，只把图形层换成了 Vulkan；鸿蒙版也来了（见上面「鸿蒙版」），和安卓共用同一套 Vulkan 引擎。

**往别的游戏走：** 已经有人拿同一份宿主去试别的 Switch 游戏。宿主里有一些「iOS 上缺省就开」的行为是为这一个游戏写的，换游戏会先撞到它们，动手前先关掉或挪走：

- `dm/host/hle_oe.c`：三维渲染比例在手机上缺省 0.75（安卓 App 设成 0.85），`scale3d_tick` 按这个游戏渲染器里的偏移去改写——换一个游戏，那就是个野指针。
- `dm/host/hle_fs.c`：首次启动预置共享仓库（`DM_STASH_SEED`）与触屏版缺省设置（`DM_TOUCH_DEFAULTS`），iOS 上缺省开。
- `dm/host/main.c`：存档落盘节流改的是游戏程序里一个固定地址上的常数；`argv[0]` 写死成 `"D2R"`。
- `dm/host/hle_time.c`：固定时刻的测试开关认的是游戏程序里的一个固定地址。
- `dm/host/front_mac.m` 的 `front_game_res`：底座 / 掌机两档分辨率写死成 1600×900 / 1280×720。
- `dm/host/dm_cloudsync.c`：按 `.d2s` 认角色目录。
- `dm/host/dm_cursor.c`、`dm/host/dm_world.c`：整个文件都是这个游戏专属的。

更干净的做法是把这些缺省值挪进各游戏自己的配置，宿主里不带游戏专属的缺省；欢迎朝这个方向提合并请求。

## 各部分的说明

| 说明 | 讲什么 |
|---|---|
| [dm/README.zh-CN.md](dm/README.zh-CN.md) | 整套东西怎么工作、目录、常用命令、宿主各文件 |
| [dm/gfx/README.zh-CN.md](dm/gfx/README.zh-CN.md) | 图形层与着色器翻译链 |
| [dm/ios/README.zh-CN.md](dm/ios/README.zh-CN.md) | iOS 外壳、出包与冒烟 |
| [dm/verify/README.zh-CN.md](dm/verify/README.zh-CN.md) | 验证工具各自验什么、需要什么前提 |
| [docs/GAME_FILES.zh-CN.md](docs/GAME_FILES.zh-CN.md) | 游戏文件：要哪些、怎么从自己的主机取、放到哪 |
| [docs/DEPENDENCIES.zh-CN.md](docs/DEPENDENCIES.zh-CN.md) | 依赖清单与第三方许可证 |
| [docs/NO_XCODE.zh-CN.md](docs/NO_XCODE.zh-CN.md) | 不用 Xcode、不用 Mac 的做法 |
| [docs/MAC.zh-CN.md](docs/MAC.zh-CN.md) | 在 Mac 上玩：构建 macOS App、键位、已知不足 |
| [docs/LEGACY_DEVICES.zh-CN.md](docs/LEGACY_DEVICES.zh-CN.md) | 老机型（A16 及更早）：怎么做贴图包、怎么放进手机 |
| [docs/OLDER_SYSTEMS.zh-CN.md](docs/OLDER_SYSTEMS.zh-CN.md) | 老系统（iOS 18 – 25、macOS 15 – 25）：旧接口版怎么出、和老机型贴图包怎么组合 |
| [docs/qa-rift-pet-life.zh-CN.md](docs/qa-rift-pet-life.zh-CN.md) | 大秘境随从生命的回归清单（哪些跑过、哪些还没人跑，欢迎补） |
| [docs/DERIVED.zh-CN.md](docs/DERIVED.zh-CN.md) | 仓库里与游戏有关的东西：有什么、没有什么、为什么 |
| [docs/ANDROID.zh-CN.md](docs/ANDROID.zh-CN.md) | 在安卓手机上玩：装 APK、做导入包、换新版本、出错时怎么办 |
| [docs/HARMONYOS.zh-CN.md](docs/HARMONYOS.zh-CN.md) | 在鸿蒙手机上玩：重签未签名壳、做运行包、导入、出错时怎么办 |
| [dm/harmony/README.zh-CN.md](dm/harmony/README.zh-CN.md) | 鸿蒙版：源码结构、构建命令、缺省设置与实测记录 |
| [dm/android/README.zh-CN.md](dm/android/README.zh-CN.md) | 安卓版：源码结构、构建、要放进手机的文件、验收清单 |
| [dm/gfx/vulkan/INTEGRATION.md](dm/gfx/vulkan/INTEGRATION.md) | Vulkan 图形层怎么接到共用的图形接口上 |
| [docs/ANDROID_COLLABORATION.zh-CN.md](docs/ANDROID_COLLABORATION.zh-CN.md) | 安卓 / 鸿蒙协作：仓库分工、怎么参与、实测状态与待办；每一轮的开发笔记在 [docs/android-notes/](docs/android-notes/) |

## 声明

**你必须拥有正版游戏，包括「术士君临」资料片。** 这是一个独立的非商业项目，与暴雪娱乐、任天堂没有关联，也未获其认可或赞助。Diablo 与 Blizzard Entertainment 是暴雪娱乐的商标，Nintendo Switch 是任天堂的商标。请只配合你自己拥有的游戏使用。

## 致谢

**v2.0 的安卓版来自三位社区作者，特别感谢：**

- **[@yyan160](https://github.com/yyan160)**（Yuechuan Yang）：安卓移植本身（[#113](https://github.com/jhaizhou-ops/d2r-mobile/pull/113)）——安卓 App、JNI 宿主、触屏覆盖层、Vulkan 呈现、在真机上逐项测量的一整轮性能优化（Redmi K50 Ultra 的营地从 7.7 帧做到中位 60 帧），以及让共用宿主在苹果和安卓上都能编译运行的那批改动。审查里提的每个问题都在分支上逐条改好了。
- **[@biglawine](https://github.com/biglawine)**：鸿蒙移植（[#114](https://github.com/jhaizhou-ops/d2r-mobile/pull/114)）和它的 NVN→Vulkan 回放引擎——安卓版的图形层就是从这里来的；还搭起了安卓 / 鸿蒙两端合作开发用的仓库，并为真机验证生成了着色器包。
- **[@vickwv](https://github.com/vickwv)**：另一条独立的安卓移植（[#112](https://github.com/jhaizhou-ops/d2r-mobile/pull/112)）。它的思路在安卓版上逐项实测过，其中 3D 画面加亮的做法被采纳。

这个项目建立在下面这些开源工作之上，谢谢各位作者和维护者。

- **Ryujinx**（Ryubing 1.3.2，MIT）：`dm/third_party/ryujinx` 原样内置了它的着色器翻译库（Ryujinx.Graphics.Shader、Spv.Generator、Ryujinx.Common 三个项目，未修改），用来把 Switch 原版着色器翻译成 SPIR-V。开发过程中，我们还用打了补丁的 Ryujinx 跑原版游戏，作为画面和游戏状态的对照参考（做法见 [dm/verify/README.zh-CN.md](dm/verify/README.zh-CN.md)；构建和驱动它的脚本不在本仓库里）。
- **deko3d**（devkitPro，zlib）：`dm/gfx/nvn/nvn_tex.c` 里的贴图排布尺寸算法移植自它。
- **nvn.h**（h1k421，MIT）：图形接口声明 `dm/gfx/nvn/include/nvn.h`。
- **libdeflate**（Eric Biggers，MIT）：解压游戏数据。
- **bcdec**（iOrange，MIT 或 Unlicense）：在不支持 BC 贴图格式的设备上解压 BC 贴图。
- **FLIP**（NVIDIA，BSD 3-Clause）：画质验证里的画面差异度量。
- **离线修复补丁**（LFS Mod Offline Fix）：`dm/tools/patch_nso.py` 里让游戏离线运行的 7 处改写取自这个社区补丁。它的首发处和作者我们没有确切记录，知道的请开 Issue 告诉我们。
- 构建与验证用到的工具：SPIRV-Cross（把 SPIR-V 转成 Metal 着色语言）、XcodeGen、.NET、Capstone 和 Unicorn（改写前后的反汇编与等价核对）、Pillow、numpy、lz4、astcenc（老机型补充包）、hactool（从游戏包取文件）、libimobiledevice、LLVM。版本和地址见 [docs/DEPENDENCIES.zh-CN.md](docs/DEPENDENCIES.zh-CN.md)。
- 社区贡献：Joe Hu 报告并定位了多处秘境问题，还提出了验证矩阵；seedds 在另一款游戏的移植中发现并定位了渲染目标视图格式的问题（#36）。他们在相应提交里署名为共同作者。

## 许可证

MIT，见 [LICENSE](LICENSE)。第三方代码各自的许可证在其目录内，见 [docs/DEPENDENCIES.zh-CN.md](docs/DEPENDENCIES.zh-CN.md)。

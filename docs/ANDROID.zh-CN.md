# 在安卓手机上玩

安卓版的做法和 iOS 的「壳」一样：我们在发布页放一个**不含任何游戏内容的 APK**，你用自己的游戏文件在电脑上做一个**导入包**，拷进手机，App 打开时自己导入。不用 adb，不用 Android Studio，也不用自己编 APK。

English: [ANDROID.md](ANDROID.md)

## USB 安装器（实验性）

仓库提供两个 Python 入口，供已授权的 USB 安卓设备使用。在包含自己基础版和更新版 `.nsp` 或 `.xci` 及 `prod.keys` 的文件夹运行，或显式指定路径：

```
python3 /path/to/repository/install-android-source.py --keys /path/to/prod.keys --packages /path/to/base.nsp /path/to/update.nsp
python3 /path/to/repository/install-android-release.py --keys /path/to/prod.keys --packages /path/to/base.nsp /path/to/update.nsp
```

Windows 上用 `py -3` 替代 `python3`。源码命令需要 Git 工作树，将当前文件构建为本地调试签名 APK。发布版命令每次选择一次最新稳定官方版本，并按 GitHub 的 SHA-256 资源摘要校验 APK 和壳 zip；`--apk` 和 `--shell` 可指定本地匹配文件。发布页附带的安装器包则使用内附源码，并固定发布 ID、标签、源码提交及资源摘要。

脚本需要 Python 3.11 或更新版本。确认后，它可以下载固定 SHA-256 的安卓 Platform Tools 和 Gradle、按固定提交构建 hactool、必要时下载固定 SHA-512 的 .NET 10 SDK、在本次运行的虚拟环境中安装固定版本 Python 包，并通过已有的安卓 SDK 管理器安装缺少的 SDK 组件。构建 hactool 需要 Git、make 和 GCC。Vulkan 着色器工具、JDK、安卓 SDK 命令行工具以及没有匹配预编壳工具时所需的 clang 目前须另行安装。需要其他 .NET SDK 版本的发布版也须另行安装对应版本。源码构建须设置 `ANDROID_HOME` 并将工具加入 `PATH`；`--adb`、`--hactool`、`--gradle` 和 `--shell` 可指定工具或文件。工具会检查，但不是所有外部指定的二进制都固定版本，因此不保证构建逐字节相同。

安装器检查设备授权、安卓版本、ABI、报告的 Vulkan 版本，以及主机和设备的估算空闲空间。估算较保守，但不能覆盖并发写入或所有文件系统。已有 `Download/S2X/D2R Mobile` 文件夹绝不会被覆盖：使用前请自行移动或备份。脚本不会卸载 App 或清除存档；签名密钥不同时安卓可能拒绝更新。传输后会校验文件哈希，但手机仍须授权 USB 和 App 的所有文件访问权限。打开 App 并等待导入后，再确认清理设备上的导入包。

每次运行在当前目录 `.d2r-installer-work` 下创建新目录（`--workdir` 可修改父目录）。删除运行文件前会询问，包括失败时；临时密钥副本在提取后立即删除。本地生成的调试签名密钥保留在 `~/.d2r-mobile/android`，以便以后更新时保留存档。Windows、Linux 及不间断的完整安装流程尚未验证；macOS 源码构建、导入包生成及 Flip 2 USB 部署已测试，传输因 USB 断连而需要重试，并已在设备上确认首次导入。

非官方本地测试包可以含调试签名 APK、匹配的源码快照、上游壳工具和 `install-android-bundle.py`。该入口使用内附 APK，不选择官方发布版。清单可检查文件意外变化，但不能认证发布者；测试者仍需自备游戏包和密钥。测试包不是官方发布物，也不能覆盖不同密钥签名的 APK。测试包打包工具需要 Git 工作树，且拒绝源码快照中未被该工作树跟踪的文件。

发布维护者：`.github/workflows/android-installer-release.yml` 在稳定版发布时打包标签对应的已跟踪源码，并上传 `D2RMobile-android-installer.zip`。必须先附上匹配的 APK 和壳 zip；若工作流运行时尚未提供，请附上后重跑。重跑接受完全相同的已有安装包，但拒绝替换不同的资源。

**先看现状：**

| 这一步 | 现状 |
|---|---|
| 电脑上做导入包 | 在 Mac 上走通：从头做约 5 分钟（Apple 芯片的 Mac，着色器翻译占一半多），导入包约 670 MB。Windows / Linux 上还没验过，欢迎开 Issue 告诉我们结果 |
| 导入包里的着色器 | 6,927 个游戏着色器包与移植作者真机测试用的那套逐字节相同 |
| 装 APK、导入、进局 | vivo X200 Ultra（Android 16）上走通：授权、导入、建角、进局、各面板、NPC 对话 |
| 帧率 | 移植作者实测：Redmi K50 Ultra（骁龙 8+ 一代）营地与战斗中位 60 帧；OnePlus 13 能玩 |

## 手机要求

- ARM64，Android 12（API 31）及以上，显卡支持 Vulkan 1.1
- 约 7 GB 空间：游戏资源约 5.6 GB，导入后的内容约 0.7 GB（导入完可以删掉手机上的导入包，省回 0.7 GB）

## 你需要准备的

- 你自己购买的游戏的文件：Switch 版 1.0.34.0 或 1.0.35.0的 `ExeFS` 与 `RomFS`，见 [GAME_FILES.zh-CN.md](GAME_FILES.zh-CN.md)
- 这个仓库的源码，**与 APK 是同一个发布版本**（App 会核对，不一致会直说）
- Python 3.9 以上，以及这几个包：`python3 -m pip install pillow numpy lz4 capstone`（DEPENDENCIES.md 里的 `unicorn` 只给开发者核对改写代码用，做导入包用不到）
- .NET SDK（编着色器翻译工具）：<https://dotnet.microsoft.com/download>。**Windows 和 Apple 芯片的 Mac 上可以不装**：从**同一个**发布版本再下载 `D2RMobile-shell-build-input.zip`，用 `--shell` 交给工具（见第一步），它就改用里面预编的翻译工具。
- `clang`：编界面素材脚本要用的一个小贴图库（Windows 上要装 LLVM 和 Visual Studio 的 C++ 工具）。**用 `--shell` 时同样不用装**（Windows 和 Apple 芯片的 Mac）：工具改用 zip 里预编的库。
- Vulkan SDK 里的 `spirv-opt`、`spirv-val`、`glslc`：Windows / Linux 装 [LunarG Vulkan SDK](https://vulkan.lunarg.com/)；macOS `brew install spirv-tools shaderc`。`spirv-opt` 要新到支持 `--trim-capabilities`（工具会检查）；安卓 NDK 自带的那份太旧，别让它排在 `PATH` 前面。`glslc` 也可以用安卓 NDK 里的
- 约 2 GB 磁盘空间：缓存与中间产物约 0.9 GB（放在 `DM_ROOT`，缺省 `~/dm-work`），做出的导入包约 0.7 GB

缺什么，工具一开头会逐项列出来、告诉你去哪拿。

## 第一步：在电脑上做导入包

在仓库根目录：

```
python3 dm/tools/d2rm_android.py <游戏文件目录> <输出目录>
```

不装 .NET SDK（Windows 或 Apple 芯片的 Mac）时，加上发布页的壳 zip：

```
python3 dm/tools/d2rm_android.py --shell <D2RMobile-shell-build-input.zip 的路径> <游戏文件目录> <输出目录>
```

工具只从这个 zip 的 `Tools/` 里取预编的着色器翻译工具和贴图库，所以 .NET SDK 和 clang 都不用装；zip 必须与源码是同一个发布版本（产物代号对不上工具会停下）。

`<游戏文件目录>` 是 Switch 版 3.3.94012 的 `Update` 目录（里面有 `ExeFS` 和 `RomFS`）。它会改写游戏程序（安卓目标）、取出并翻译全部着色器、生成触屏覆盖层与几张数据表，最后写出 `<输出目录>/android/`：

```
android/out/          改写后的游戏程序与配套表
android/shaders/      Vulkan 着色器包（6,931 个）
android/overlay/      触屏覆盖层、界面素材
android/overlay_variants/  「物品注释与旧译名」打开时用的覆盖层（自定义页，重启后生效）
android/derived.tsv   几张从游戏文件生成的数据表
android/pack_info.txt 这份导入包是给哪个版本做的
```

做过的步骤再跑会跳过。这个文件夹里有游戏内容，请只自己用，不要分发。

**可选：预热种子。** 游戏第一次到一个地方时，手机要现编那里用到的 GPU 管线，第一场战斗会卡一下。预热种子（`vk-pipeline-list.seed`，别的手机已经见过的管线清单）让 App 在启动期间先把它们编好。有种子的话，做包时带上：

```
python3 dm/tools/d2rm_android.py --warm-seed <种子文件> <游戏文件目录> <输出目录>
```

种子文件放在仓库外。它只在 App 首次启动时读，所以对刚装好的 App 有用；已经玩过的手机用自己记下的清单，重新导入也一样。

## 第二步：把文件拷进手机

用 USB 连电脑（手机选「文件传输」），在手机存储的 `Download` 里建 `S2X/D2R Mobile/`，放两样东西：

```
Download/S2X/D2R Mobile/android/   第一步做出来的 android 文件夹，整个拷过去
Download/S2X/D2R Mobile/data/      游戏资源：你游戏文件 RomFS/data 里的 18 个 .data 档案和 .build.config
```

`data` 里要的 18 个档案见 [GAME_FILES.zh-CN.md](GAME_FILES.zh-CN.md) 的「手机上要放的那个游戏资源文件夹」；另外别漏了 `.build.config`（点开头的隐藏文件，电脑上常看不见；存成不带点的 `build.config` 也认）。有 `.data.holes` 文件的话一起拷，不拷也行。

## 第三步：装 APK、打开

1. 从[发布页](https://github.com/jhaizhou-ops/d2r-mobile/releases)下载 `D2RMobile-android.apk`，拷进手机，在「文件管理」里点它安装。手机可能先要你允许「安装未知应用」，也可能弹安全检测页，按提示确认即可。
2. 打开 App。它要「所有文件访问」权限才能读 `Download` 里的游戏资源：点屏幕进系统设置，打开后返回。
3. App 发现 `android` 导入包，会带进度条把它导入到自己的内部目录（第一次一两分钟，留在这个页面），然后进游戏。

导入完，手机上的 `android` 文件夹可以删掉；`data` 文件夹要留着，游戏一直从那里读资源。

## 换新版本

每个新版本都要两样一起换：**下载新版 APK**，**用同一版本的源码重做第一步**，把新的 `android` 文件夹拷进手机覆盖旧的。新 APK 直接覆盖安装，存档保留；打开时 App 发现新的导入包会自动重新导入。`data` 文件夹不用动。

APK 与导入包不是同一版本时，App 会提示「导入包与这版 App 不配套」，照提示重做导入包即可。

## 存档与卸载

存档在 App 的内部目录里。**卸载 App 会把存档一起删掉**。以下情况要先卸载才能装我们发布的 APK，装之前请先想办法备份存档：

- 手机上装着移植作者早先签名的版本（同一个包名、签名不同）
- 你自己从源码编过 APK（签名是你电脑上的钥匙）

反过来也一样：一直用我们发布的 APK 升级，存档就一直在。

### 备份与搬存档

两件事都通过游戏文件夹 `Download/S2X/D2R Mobile/`，在 App 启动时生效，所以先把 App 彻底关掉（在最近任务里划掉）：

- **备份**：在游戏文件夹里放一个名为 `export` 的空文件，打开 App。存档会拷到那里的 `save-export/<日期-时间>/`，`export` 文件随后删掉。把这个文件夹拷到稳妥的地方。
- **恢复，或从别的手机搬过来**：把存档放进游戏文件夹里一个名为 `save-import` 的文件夹，打开 App。这个文件夹可以是某次导出的 `save-export/<日期-时间>/` 改名而来，也可以直接是里面的存档：每个角色一个文件夹，里面是 `<角色名>.d2s` 与配套文件。里面的角色是**加进来**，手机上已有的一样不换：和手机上已有角色同名的不导，游戏设置只在手机上还没有时才导。共享仓库手机上没有就整个拷进来；已经有了就在游戏里**合并**：下次打开储藏箱时，备份里有、手机仓库里没有的物品放进背包（自己拖进仓库；背包满了就腾出位置再开箱继续拿），备份的金币加进共享仓库。普通与专家模式（Hardcore）的共享仓库分开并，各自在下次有这一类角色打开储藏箱时并。同一份备份的共享仓库只并一次；这台手机自己导出的备份导回来时，共享仓库不并（不然金币会再加一遍，备份之后从仓库拿出的物品也会多出一份），从别的手机搬来的才并。编年史里存的物品在角色文件夹旁边的 `<仓库名>.swvault` 文件里，它跟着共享仓库走：手机上没有就拷进来，已经有了就同样合并，备份里有、手机上没有的编年史物品放进背包。之前导入后编年史里的物品没了的话，把旧导出里的这个文件（普通模式 `ModernSharedStashSoftCoreV2.swvault`，专家模式 `ModernSharedStashHardCoreV2.swvault`）单独放进一个空的 `save-import` 文件夹再打开 App：手机上没有这个文件时会拷进来。极乐世界角色导进来还是极乐世界角色：角色文件夹旁边的极乐世界名单（`sw_elysium.txt`）对导进来的角色照备份设，手机上别的角色不变。导完 `save-import` 改名为 `save-import.done-<日期-时间>`，下次不会再导。

屏幕上会有一条提示说明导了哪些、哪些因为已有而没导。`save-import` 里认不出存档时什么都不改，文件夹改名为 `save-import.rejected-<日期-时间>`；只有 `Settings/` 的也算存档（手机上还没有游戏设置时导进来）。导到一半停下（比如手机空间不够）时，这一次已经加进来的角色会再删掉，存档和导入之前完全一样，`save-import` 不改名，下次打开再导。手机上已有的角色想换成另一份，先在游戏里删掉手机上那个再导。

## 遇到问题

| 提示 | 怎么办 |
|---|---|
| 需要「所有文件访问」权限 | 点屏幕进设置打开，再回到 App |
| 未找到游戏资源 | `data` 文件夹不在 `Download/S2X/D2R Mobile/data`，或里面没有 `.data` 档案 |
| 缺少 .build.config | 把游戏文件 `RomFS/data` 里的 `.build.config` 也拷进 `data` |
| 还没有导入游戏内容 | `android` 文件夹不在 `Download/S2X/D2R Mobile/android`，或没拷全 |
| 导入包与这版 App 不配套 | 用与 APK 同一版本的源码重做第一步 |
| 导入没有完成 | 多半是手机空间不够，腾出约 1 GB 再打开 |

在游戏里遇到问题要反馈时，打开暂停菜单点 **分享诊断日志**：App 打出一个文本文件，里面是机型、安卓版本、App 版本，以及游戏本局与上一局的日志，然后弹出安卓的分享面板，发出去或存下来都行。文件里没有存档、账号或位置。贴出来之前先看一眼。

想自己从源码编 APK、或了解安卓版的源码结构，见 [dm/android/README.zh-CN.md](../dm/android/README.zh-CN.md)。

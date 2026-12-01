#!/usr/bin/env python3
# 安卓版的导入包：用你自己的游戏文件，在电脑上做出发布页那个安卓 App（不含任何游戏内容）缺的全部东西，放进一个文件夹，拷进手机，App 打开时自己导入。
#   做出来的是 <输出目录>/android/：out/（改写后的游戏程序与配套表）、shaders/（Vulkan 着色器包）、overlay/（触屏覆盖层与界面素材）、
#   overlay_variants/（「物品注释与旧译名」等走覆盖层的开关打开时用的覆盖层）、
#   derived.tsv（几张从游戏文件生成的数据表）、pack_info.txt（做给哪一版 App）。游戏文件只在本机读，不上传；这个文件夹里有游戏内容，请只自己用，不要分发。
# 用法：d2rm_android.py [--warm-seed <预热种子>] [--shell <壳 zip>] <游戏文件目录> <输出目录>
#   游戏文件目录 = Switch 版 3.3.94012 的 Update 目录，里面有 ExeFS/{main,sdk} 与 RomFS/data/…（怎么从自己的游戏导出）
#   工作目录（缓存与中间产物）：环境变量 DM_ROOT，缺省 ~/dm-work；每一步做过就跳过
#   --warm-seed <文件>：把预热种子放进包里的 shaders/（不给就不带；种子放在仓库外，免得被提交）。首次启动、还没有自己的管线列表时，引擎按种子先建好
#     别的设备见过的管线，第一次进战斗不卡；见 dm/android/README.zh-CN.md「着色器包」一节。种子在读参数时就先核一遍（在不在、格式对不对）
#   --shell <壳 zip>：发布页同一版本的 D2RMobile-shell-build-input.zip。用里面这个平台预编的着色器翻译工具与贴图解排布库（Windows、Apple 芯片 Mac 有），就不用装 .NET SDK 和 clang；
#     只取 zip 顶层 Tools/ 里的工具，壳的产物代号必须与这份源码一致
# 之后：把 android 文件夹整个拷到手机的 Download/S2X/D2R Mobile/ 下（和放游戏资源的 data 文件夹并排），打开 App 就会导入；导入完可以删掉这份。
# 需要：Python 3.9+ 与 pillow numpy lz4 capstone；.NET SDK（编着色器翻译工具；给了 --shell 或 DM_XLATE_PREBUILT 就不用）；clang（编贴图解排布库；给了 --shell 或 DM_DESWIZZLE_LIB 就不用）；
#   Vulkan SDK 里的 spirv-opt、spirv-val、glslc
#   （Mac：brew install spirv-tools shaderc；Windows / Linux：LunarG Vulkan SDK；glslc 也可以用安卓 NDK 里的）。缺什么本工具开头会逐项报。
# 它做的事与 d2rm_pack.py（iOS 壳）同一套：改写游戏程序换成安卓目标，着色器翻成 Vulkan 用的包（dm/gfx/tools/dmsh_vk.py）而不是 Metal 库。
# 鸿蒙：d2rm_android.py --target ohos <游戏文件目录> <输出目录>，写出 <输出目录>/harmony/dm/：改写目标换成鸿蒙（out/ 与安卓不能共用），着色器包与安卓同一份，
#   另加 ui-art/（技能键标签 lbl_* 与技能剪影 sil_*，各 9 张，取自底栏素材生成器的输出）；把 dm 文件夹拷进手机上和游戏资源 data 并排的「D2R Mobile」文件夹，应用导入时选它。
# The Android import pack: from your own game files, make on a computer everything the Android App on the release page (which contains no game content) lacks, put it in one folder, copy it to the phone, and the App imports it when opened.
#   The result is <output directory>/android/: out/ (the rewritten game program and its tables), shaders/ (Vulkan shader bundles), overlay/ (touch overlay and UI art),
#   overlay_variants/ (the overlays used when switches that go through the overlay, such as "item notes and old names", are on),
#   derived.tsv (a few data tables generated from the game files), pack_info.txt (which App release it is for). Game files are only read on this machine, never uploaded; this folder contains game content, keep it to yourself and do not distribute it.
# Usage: d2rm_android.py [--warm-seed <seed file>] [--shell <shell zip>] <game files directory> <output directory>
#   game files directory = the Update directory of the Switch version 3.3.94012, with ExeFS/{main,sdk} and RomFS/data/... (how to export them from your own game: docs/GAME_FILES)
#   working directory (caches and intermediate products): environment variable DM_ROOT, default ~/dm-work; each step that is done is skipped
#   --warm-seed <file>: put the warm-up seed into the pack's shaders/ (none without the option; keep seeds outside the repository so they are not committed). On a first launch,
#     before the engine has a pipeline list of its own, it builds the pipelines other devices saw from the seed, so the first fight does not stutter; see "Shader bundles" in
#     dm/android/README.md. The seed is checked as soon as the arguments are read (that it exists and parses)
#   --shell <shell zip>: D2RMobile-shell-build-input.zip from the release page of the same version. Its prebuilt shader translator and texture deswizzle library for this platform
#     (Windows and Apple-silicon Macs have them) are used, so neither the .NET SDK nor clang is needed; only the tools in the zip's top-level Tools/ are used, and the shell's product code must match this source
# Then: copy the whole android folder to Download/S2X/D2R Mobile/ on the phone (next to the data folder with the game resources); opening the App imports it, and afterwards this copy can be deleted.
# Needs: Python 3.9+ with pillow numpy lz4 capstone; the .NET SDK (to build the shader translation tool; not needed with --shell or DM_XLATE_PREBUILT); clang (to build the texture
#   deswizzle library; not needed with --shell or DM_DESWIZZLE_LIB); spirv-opt, spirv-val and glslc from the Vulkan SDK
#   (Mac: brew install spirv-tools shaderc; Windows / Linux: the LunarG Vulkan SDK; glslc can also come from the Android NDK). The tool lists anything missing at the start.
# It does the same as d2rm_pack.py (the iOS shell): the game program is rewritten for the Android target, and the shaders become the bundles Vulkan uses (dm/gfx/tools/dmsh_vk.py) instead of a Metal library.
# HarmonyOS: d2rm_android.py --target ohos <game files directory> <output directory> writes <output directory>/harmony/dm/: the game program is rewritten for HarmonyOS (out/ cannot be shared with Android), the shader bundles are the same as Android's,
#   plus ui-art/ (9 skill-button labels lbl_* and 9 skill silhouettes sil_*, taken from the bottom-bar art generator's output); copy the dm folder into a "D2R Mobile" folder on the phone next to the data folder with the game resources, and pick that folder when the app asks to import.
import hashlib, os, shutil, struct, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); DM = os.path.dirname(HERE); IOS = os.path.join(DM, 'ios'); GT = os.path.join(DM, 'gfx', 'tools')
sys.path.insert(0, HERE); from d2rm_pack import ROOT, PY, MODS, say, die, run, step, game_layout, place_xlate, xlate_ready, xlate_prebuilt, read_shell, plat, place_deswizzle   # 共用 iOS 壳工具的执行与跳步框架（含 Windows 换行处理） | the run-and-skip framework shared with the iOS shell tool (including the Windows line-ending handling)


# 有预编的着色器翻译工具（--shell 给的壳 zip 里这个平台的那份，或环境变量 DM_XLATE_PREBUILT）就不用 .NET SDK：
# 发布页的壳 zip 里带 NativeAOT 单文件版（Windows 的是 Tools/dmsh_xlate/win-x64/dmsh_xlate.exe），Windows 上不必装 .NET、也不必配 NuGet 源（#243）
# With a prebuilt shader translator (this platform's copy in the shell zip given with --shell, or DM_XLATE_PREBUILT) the .NET SDK is not needed:
# the release page's shell zip carries NativeAOT single files (on Windows Tools/dmsh_xlate/win-x64/dmsh_xlate.exe), so Windows needs neither .NET nor a NuGet source (#243)
def check_env(game, z=None):
    bad = []
    for m in ('PIL', 'numpy', 'lz4', 'capstone'):
        try: __import__(m)
        except Exception: bad.append('Python 包 %s：%s -m pip install pillow numpy lz4 capstone' % (m, PY))
    dotnet = None
    if not xlate_prebuilt(z):
        dotnet = shutil.which('dotnet') or (os.path.expanduser('~/.dotnet/dotnet') if os.path.exists(os.path.expanduser('~/.dotnet/dotnet')) else None)
        if not dotnet: bad.append('.NET SDK（dotnet）：https://dotnet.microsoft.com/download' + ('' if z else '；或者用 --shell 给出同一发布版的壳 zip（发布页的 D2RMobile-shell-build-input.zip），改用里面预编的翻译工具'))
    # 贴图解排布库：界面素材脚本（romfs_art.py 等）读游戏贴图要用。壳里有这个平台的预编版（Tools/deswizzle/<平台>/）就用它；
    # 没有就由脚本当场用 clang 编（Windows 上 clang 还要 VS 的 C++ 工具，#243），所以在这里先查 clang，免得做到一半才失败
    # Texture deswizzle library: the interface-art scripts (romfs_art.py and others) need it to read the game's textures. The shell's prebuilt copy for this platform
    # (Tools/deswizzle/<platform>/) is used when there is one; otherwise the scripts build it with clang on the spot (on Windows clang also needs the VS C++ tools, #243),
    # so clang is checked here rather than failing halfway through
    have_dsw = place_deswizzle(z) if z else bool(os.environ.get('DM_DESWIZZLE_LIB'))
    if not have_dsw and not shutil.which('clang'): bad.append('clang（界面素材脚本现编贴图解排布库用）：https://releases.llvm.org/' + ('' if z else '；或者用 --shell 给出同一发布版的壳 zip，改用里面预编的库'))
    for t in ('spirv-opt', 'spirv-val'):
        if not shutil.which(t): bad.append('%s：Vulkan SDK（https://vulkan.lunarg.com/），Mac 上 brew install spirv-tools' % t)
    if shutil.which('spirv-opt') and b'--trim-capabilities' not in subprocess.run(['spirv-opt', '--help'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout:
        bad.append('spirv-opt 版本太旧（%s，没有 --trim-capabilities）：换新版 Vulkan SDK 的（spirv-opt --help 里要有这一项）；安卓 NDK 自带的那份也太旧，别让它排在 PATH 前面' % shutil.which('spirv-opt'))
    sys.path.insert(0, GT); import pack_builtin_queries
    try: pack_builtin_queries.find_glslc(None)
    except SystemExit: bad.append('glslc：Vulkan SDK 或安卓 NDK 里都有（Mac 上 brew install shaderc），也可以用环境变量 GLSLC 指过去')
    for f in ('ExeFS/main', 'ExeFS/sdk', 'RomFS/data/build_manifest.psv'):
        if not os.path.isfile(os.path.join(game, f)): bad.append('游戏文件 %s（在 %s 下没找到）' % (f, game))
    if bad: die('还缺 %d 项：\n  - %s' % (len(bad), '\n  - '.join(bad)))
    if dotnet and not os.environ.get('DOTNET_ROOT'):   # 翻译工具启动时自己找 .NET 运行时，理由见 d2rm_pack.check_env | the translation tool finds the .NET runtime itself at startup; see d2rm_pack.check_env for why
        import re
        r = subprocess.run([dotnet, '--list-runtimes'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        m = re.search(r'^Microsoft\.NETCore\.App \S+ \[(.*)[/\\]shared[/\\]Microsoft\.NETCore\.App\]', r.stdout.decode('utf-8', 'replace'), re.M)
        if m: os.environ['DOTNET_ROOT'] = m.group(1)
    return dotnet


# --shell：打开壳 zip，只取顶层 Tools/ 里的预编工具（目前用的是着色器翻译工具），装进手机的东西不从壳里拿。
# 壳与源码必须是同一个发布版：产物代号对不上就停（与 d2rm_pack.py 同一条规矩），免得用别的版本的翻译工具翻出对不上的着色器。
# --shell: open the shell zip and use only the prebuilt tools in its top-level Tools/ (for now the shader translator); nothing that goes onto the phone comes from the shell.
# Shell and source must be from the same release: a different product code stops here (the same rule as d2rm_pack.py), so a translator from another release cannot make mismatched shaders.
def open_shell_tools(shell, P):
    if not os.path.isfile(shell): die('没有这个壳文件：%s' % shell)
    z, _, _, info, _ = read_shell(shell)
    if info.get('PRODUCT') != P: die('壳与这份源码不是同一版：壳的产物代号是 %s，这份源码是 %s。请用与源码同一个发布版本的壳 zip' % (info.get('PRODUCT'), P))
    if not xlate_prebuilt(z): say('壳里没有 %s 的预编着色器翻译工具，照旧用 .NET SDK 编' % plat())
    return z


def warm_seed_records(data):
    """预热种子的记录数与着色器键：每条记录 = 'XLPW'、阶段数、各阶段的着色器键、管线键字数、管线键（引擎 warm::start 读的格式）；格式不对抛 ValueError
    | The warm-up seed's record count and shader keys: each record = 'XLPW', stage count, the stages' shader keys, pipeline-key word count, pipeline key (the format the engine's warm::start reads); ValueError when malformed"""
    i, records, keys = 0, 0, set()
    while i < len(data):
        if i + 8 > len(data) or struct.unpack_from('<I', data, i)[0] != 0x57504c58: raise ValueError('第 %d 字节不是一条记录的开头' % i)
        stages, = struct.unpack_from('<I', data, i + 4); i += 8
        if stages > 5: raise ValueError('一条记录有 %d 个阶段' % stages)
        for _ in range(stages):
            if i + 4 > len(data): raise ValueError('记录不完整')
            n, = struct.unpack_from('<I', data, i); i += 4
            if n > 256 or i + n > len(data): raise ValueError('着色器键长 %d' % n)
            keys.add(data[i:i + n].decode('ascii', 'replace')); i += n
        if i + 4 > len(data): raise ValueError('记录不完整')
        count, = struct.unpack_from('<I', data, i); i += 4
        if count > 4096 or i + 4 * count > len(data): raise ValueError('管线键 %d 字' % count)
        i += 4 * count; records += 1
    return records, keys


def warm_seed_load(path):
    """读参数时就核预热种子：文件在、格式对、不是空的，不对就退出（免得翻译完着色器、两分钟后才失败）；返回 (路径, 内容, 记录数, 着色器键)，没给种子返回 None
    | Check the warm-up seed as soon as the arguments are read: the file exists, parses and is not empty, otherwise exit (rather than failing two minutes in,
    after the shader translation); returns (path, data, record count, shader keys), None without a seed"""
    if not path: return None
    if not os.path.isfile(path): die('没有这个预热种子：%s' % path)
    data = open(path, 'rb').read()
    try: records, keys = warm_seed_records(data)
    except ValueError as e: die('预热种子 %s 读不了：%s' % (path, e))
    if not records: die('预热种子 %s 是空的' % path)
    return path, data, records, keys


def warm_seed(seed, shaders):
    """把核过的预热种子（warm_seed_load 的结果）放进包的 shaders/（引擎首次启动读 shaders/vk-pipeline-list.seed）；着色器键要和这套包对得上。
    返回记进 pack_info.txt 的指纹，没有种子返回 None
    | Put the checked warm-up seed (what warm_seed_load returned) into the pack's shaders/ (the engine reads shaders/vk-pipeline-list.seed on a first launch);
    its shader keys must match this bundle set. Returns the fingerprint for pack_info.txt, None without a seed"""
    if not seed: return None
    path, data, records, keys = seed
    have = {f[:-4] for f in os.listdir(shaders) if f.endswith('.xgs')}
    missing = sorted(keys - have)
    if len(missing) == len(keys): die('预热种子 %s 的 %d 个着色器键在这套包里一个都没有：它不是用这版着色器录的' % (path, len(keys)))
    if missing: say('预热种子里 %d 个着色器键不在这套包里（例如 %s）：那些管线预热时建不了，只是跳过' % (len(missing), missing[0]))
    shutil.copyfile(path, os.path.join(shaders, 'vk-pipeline-list.seed'))
    digest = hashlib.sha256(data).hexdigest()[:16]
    say('预热种子：%d 条管线、%d 个着色器（%s，来自 %s）' % (records, len(keys), digest, path))
    return digest


def main():
    args = sys.argv[1:]; T = 'android'; seed = None; shell = None
    while args and args[0].startswith('--') and len(args) >= 2:
        if args[0] == '--target': T = args[1]
        elif args[0] == '--warm-seed': seed = os.path.abspath(args[1])
        elif args[0] == '--shell': shell = os.path.abspath(args[1])
        else: break
        args = args[2:]
    if len(args) != 2 or T not in ('android', 'ohos'): sys.exit('用法：d2rm_android.py [--target ohos] [--warm-seed <预热种子>] [--shell <壳 zip>] <游戏文件目录> <输出目录>')
    seed = warm_seed_load(seed)
    game, dst = (os.path.abspath(x) for x in args)
    for st in (sys.stdout, sys.stderr):
        try: st.reconfigure(errors='replace')
        except Exception: pass
    if not os.path.isdir(game): die('没有这个游戏文件目录：%s' % game)
    game = game_layout(game)
    P = open(os.path.join(DM, 'PRODUCT')).readline().strip()
    z = open_shell_tools(shell, P) if shell else None
    dotnet = check_env(game, z)
    romfs = os.path.join(game, 'RomFS'); stage = os.path.join(ROOT, 'build', 'pack', T); shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
    final = os.path.join(dst, 'android') if T == 'android' else os.path.join(dst, 'harmony', 'dm')
    say('产物代号 %s；做好的文件夹放在 %s' % (P, final))

    # 一、改写游戏程序（安卓 / 鸿蒙目标）
    # 1. Rewrite the game program (Android / HarmonyOS target)
    out = os.path.join(ROOT, 'build', 'cache', 'dm', 'out', P + '-' + T); os.makedirs(out, exist_ok=True)
    def patch():
        for m in MODS: run([PY, os.path.join(HERE, 'patch_nso.py'), os.path.join(game, 'ExeFS', m), out, m], env={'DM_TARGET': T, 'DM_RULESET': 'touch-run-v4'},
                           log=os.path.join(out, m + '.patch.log'), what='改写 ' + m)
    # 做过的标准：产物齐，且产物记下的改写器指纹（build_src.sha256）就是这份源码的 patch_nso.py——改写器更新过（产物代号可能没变）就重做
    # Done means: the products are complete and the rewriter fingerprint they record (build_src.sha256) is this source's patch_nso.py -- redo it when the rewriter was updated (the product code may not have changed)
    src = hashlib.sha256(open(os.path.join(HERE, 'patch_nso.py'), 'rb').read()).hexdigest()
    def patched():
        try: rec = open(os.path.join(out, 'build_src.sha256')).read().split()[0]
        except (OSError, IndexError): return False
        return rec == src and all(os.path.isfile(os.path.join(out, m + '.patched.bin')) and os.path.isfile(os.path.join(out, m + '.gates.tsv')) for m in MODS)
    step('改写游戏程序', patched, patch)
    os.makedirs(os.path.join(stage, 'out'))
    for f in sorted(os.listdir(out)):
        if not f.endswith('.log'): shutil.copyfile(os.path.join(out, f), os.path.join(stage, 'out', f))

    # 二、界面素材、技能图标索引与几张数据表
    # 2. UI art, the skill icon index and a few data tables
    say('从游戏文件生成界面素材（输入没变会自己跳过）')
    run([PY, os.path.join(IOS, 'tools', 'gen_assets.py'), romfs], cwd=IOS, env={'DM_ROMFS_SRC': romfs}, log=os.path.join(stage, 'gen_assets.log'), what='生成界面素材')
    gen = os.path.join(stage, 'gen'); os.makedirs(gen)
    run([PY, os.path.join(IOS, 'tools', 'native_art', 'generate.py'), romfs, '--output-dir', gen], what='生成技能图标')
    for name, gen_py in (('dm_vault_tab.h', 'gen_vault_table.py'), ('dm_hud_exp.h', 'gen_hud_exp.py')):
        with open(os.path.join(gen, name), 'w', encoding='utf-8') as f: f.write(run([PY, os.path.join(IOS, 'tools', gen_py), romfs], what='生成 ' + name))
    sys.path.insert(0, os.path.join(IOS, 'tools')); import shell_stubs
    say('数据表：经验 %d、部位 %d、仓库条目 %d、套装 %d、技能索引 %d' % shell_stubs.data(None, os.path.join(stage, 'derived.tsv'), gen))

    # 三、覆盖层（触屏布局、界面底图）+ 技能图集与 HUD 小图，最后写清单（App 启动时逐文件核对）
    # 3. Overlay (touch layout, UI base art) + skill atlases and small HUD images, then write the manifest (the App checks it file by file at startup)
    say('生成覆盖层')
    # 安卓没有 iCloud（自定义页那一行只有 iOS / Mac 的 cloud_ios.m 读）：DM_OVERLAY_NO_ICLOUD=1 让 touch_layout.py 不出这一行
    # Android has no iCloud (only iOS / Mac cloud_ios.m reads that Custom page row): DM_OVERLAY_NO_ICLOUD=1 makes touch_layout.py leave the row out
    run([PY, os.path.join(IOS, 'tools', 'gen_romfs_overlay.py'), romfs, os.path.join(stage, 'overlay')], cwd=IOS, env=dict({'DM_ROMFS_SRC': romfs}, **({'DM_OVERLAY_NO_ICLOUD': '1'} if T == 'android' else {'DM_OVERLAY_KBD': '1'})), log=os.path.join(stage, 'gen_overlay.log'), what='生成覆盖层')
    sys.path.insert(0, os.path.join(DM, 'android', 'tools')); import stage_touch_assets
    hud = os.path.join(IOS, 'Gen', 'assets', 'NativeHUD', 'v4', 'hud_v4_ui')
    stage_touch_assets.stage(os.path.join(gen, 'TouchArt'), hud, os.path.join(stage, 'overlay'))
    if T == 'ohos':   # 鸿蒙前端从 ui-art/ 取技能键标签与技能剪影（剪影是彩色原图，银灰在绘制时做，同 iOS） | the HarmonyOS front end takes the skill-button labels and skill silhouettes from ui-art/ (the silhouettes are the colour originals; the silver is applied when drawing, as on iOS)
        os.makedirs(os.path.join(stage, 'ui-art'))
        for n in ['lbl_main.png'] + ['lbl_f%d.png' % i for i in range(1, 9)] + ['sil_dm_native_skill_%d.png' % i for i in range(9)]:
            if not os.path.isfile(os.path.join(hud, n)): die('底栏素材里缺 %s（%s）' % (n, hud))
            shutil.copyfile(os.path.join(hud, n), os.path.join(stage, 'ui-art', n))
        # 桌面服务卡片的职业头像 class_0..7.png（原版 HIREABLES 职业图标） | class portraits class_0..7.png for the home-screen card (the game's HIREABLES class icons)
        run([PY, os.path.join(IOS, 'tools', 'gen_class_portraits.py'), romfs, os.path.join(stage, 'ui-art')], what='生成职业头像')

    # 四、着色器：取包 → 翻译工具 → 翻成 Vulkan 用的包；再加 4 个查询核（项目手写，现编）
    # 4. Shaders: get the packages → translation tool → translate into the bundles Vulkan uses; then add the 4 query kernels (written by the project, compiled here)
    packs = os.path.join(ROOT, 'build', 'cache', 'dm', 'dmsh')
    def get_packs():
        os.makedirs(packs, exist_ok=True); e = {'DMX_ROOT': os.path.join(romfs, 'data')}
        for line in run([PY, os.path.join(HERE, 'dmx.py'), 'list', 'data:data/hd/shaders/*.bin'], env=e, what='列着色器包').splitlines():
            p = line.split('\t')[0]
            if p: run([PY, os.path.join(HERE, 'dmx.py'), 'get', p, os.path.join(packs, os.path.basename(p))], env=e, what='取着色器包 ' + p)
    step('取着色器包（162 个）', lambda: os.path.isdir(packs) and len(os.listdir(packs)) == 162, get_packs)
    xl = os.path.join(ROOT, 'build', 'gfx', 'dmsh_xlate'); exe = os.path.join(xl, 'dmsh_xlate.exe' if os.name == 'nt' else 'dmsh_xlate')
    step('编译着色器翻译工具', lambda: os.path.isfile(exe) and xlate_ready(xl, z),
         lambda: place_xlate(xl, z) or run([dotnet, 'publish', os.path.join(GT, 'dmsh_xlate'), '-c', 'Release', '-o', xl, '-v', 'quiet'], what='编译着色器翻译工具'))
    sh = os.path.join(stage, 'shaders'); t0 = time.time(); say('翻译全部着色器（约 2 分钟）')
    run([PY, os.path.join(GT, 'dmsh_vk.py'), packs, sh], env={'XLATE': exe, 'MAIN': os.path.join(game, 'ExeFS', 'main'), 'WORK': stage}, log=os.path.join(stage, 'shaders.log'), what='翻译着色器')
    q = os.path.join(stage, 'queries'); run([PY, os.path.join(GT, 'pack_builtin_queries.py'), '--output', q], what='编查询核')
    for f in os.listdir(q):
        if f.endswith('.xgs'): shutil.move(os.path.join(q, f), os.path.join(sh, f))
    n = len([f for f in os.listdir(sh) if f.endswith('.xgs')]); say('着色器 %d 个（%d 秒）' % (n, time.time() - t0))
    # 预热种子（可选）随着色器包走：首次启动在第一场战斗之前就建好种子里的管线（dm/android/README.zh-CN.md「着色器包」一节）
    # The warm-up seed (optional) travels with the shader bundles: a first launch builds its pipelines before the first fight ("Shader bundles" in dm/android/README.md)
    seed_digest = warm_seed(seed, sh)

    # 五、放到输出目录：先写在旁边，齐了再换上（中途失败不留半份）
    # 5. Put it in the output directory: write it alongside first and swap it in once complete (a failure halfway leaves no half copy)
    with open(os.path.join(stage, 'pack_info.txt'), 'w', encoding='utf-8', newline='\n') as f:
        f.write('PRODUCT=%s\nTARGET=%s\nMADE=%s\n' % (P, T, time.strftime('%Y-%m-%dT%H:%M:%S')))
        if seed_digest: f.write('WARM_SEED=%s\n' % seed_digest)
    part = final + '.part'
    shutil.rmtree(part, ignore_errors=True); os.makedirs(part)
    for x in ('out', 'shaders', 'overlay') + (('ui-art',) if T == 'ohos' else ()): shutil.copytree(os.path.join(stage, x), os.path.join(part, x))
    for x in ('derived.tsv', 'pack_info.txt'): shutil.copyfile(os.path.join(stage, x), os.path.join(part, x))
    # 走覆盖层的自定义开关（物品注释与旧译名，#191）：gen_romfs_overlay.py 在 overlay 旁边出了各开关组合的完整覆盖层，
    # 安卓 App 启动时按开关挑一份叠在 overlay 前面（jni_android.c）
    # Custom switches that go through the overlay (item notes and old translated names, #191): gen_romfs_overlay.py writes a complete overlay per
    # switch combination next to overlay; the Android App picks one by the switches at start and layers it in front of overlay (jni_android.c)
    if T == 'android' and os.path.isdir(os.path.join(stage, 'overlay_variants')): shutil.copytree(os.path.join(stage, 'overlay_variants'), os.path.join(part, 'overlay_variants'))
    shutil.rmtree(final, ignore_errors=True); os.replace(part, final)
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(final) for f in fs)
    if T == 'ohos': say('好了：%s（%.0f MB）。在手机上建一个「D2R Mobile」文件夹，把这个 dm 文件夹和游戏资源（%s 整个拷过去，叫 data）并排放进去，'
                        '打开应用按提示选「D2R Mobile」导入。这里面有游戏内容，请只自己用' % (final, size / 1048576, os.path.join(romfs, 'data')))
    else: say('好了：%s（%.0f MB）。把这个 android 文件夹整个拷到手机的 Download/S2X/D2R Mobile/ 下（游戏资源放在同一处的 data 文件夹：%s 整个拷过去），'
              '打开 App 会自己导入。这里面有游戏内容，请只自己用' % (final, size / 1048576, os.path.join(romfs, 'data')))


if __name__ == '__main__': main()

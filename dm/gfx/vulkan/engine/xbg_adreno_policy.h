// Adreno 740 / 750（骁龙 8 Gen 2 / 8 Gen 3）收下两个安卓着色器改写后生成的 SPIR-V，运行时却在驱动里出错：kgsl 报 GPU
// 页错误（gpu timeout ... status 00EF1087），驱动丢掉设备，下一次提交返回 VK_ERROR_DEVICE_LOST（-4），启动约两秒、主菜单
// 出现之前就崩（#141）。两个改写本来是给 Adreno 730 写的，730 与 830 上都能跑，所以只在 740–799 这一族上缺省关掉，
// 标记文件仍可显式打开（见 xbg_game_initialize 里的两个开关）。
// Adreno 740 / 750 (Snapdragon 8 Gen 2 / 8 Gen 3) accept the SPIR-V of the two Android shader rewrites and then fault in the
// driver: kgsl reports a GPU page fault (gpu timeout ... status 00EF1087), the driver drops the device, and the next submit
// fails with VK_ERROR_DEVICE_LOST (-4) about two seconds into the boot, before the main menu (#141). Both rewrites were written
// for Adreno 730, which runs them, as does Adreno 830, so they default off on the 740-799 family only; an explicit marker file
// still turns either one on (see the two switches in xbg_game_initialize).
#pragma once
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

// 设备名形如 "Adreno (TM) 740"：取 "Adreno" 之后的第一段数字。不是三段数字（例如 "Adreno X1-85"）时当作认不出来。
// Device names look like "Adreno (TM) 740": take the first run of digits after "Adreno". Anything that is not three digits
// (for example "Adreno X1-85") counts as unrecognized.
inline int xbg_adreno_model(const char *device_name){
    if(!device_name)return 0;
    const char *at=strstr(device_name,"Adreno");
    if(!at)at=strstr(device_name,"adreno");
    if(!at)return 0;
    at+=6;
    while(*at && (*at<'0' || *at>'9'))++at;
    int model=0,digits=0;
    while(*at>='0' && *at<='9' && digits<4){model=model*10+(*at-'0');++at;++digits;}
    return digits==3?model:0;
}

// 有的机器设备名里没有三位型号（#298：Retroid Pocket G2 报 "Adreno (TM) 22"，设备号却是 0x43030b00，与 735 相同，崩溃也与 #169
// 的 735 一模一样）。这时按设备号认：表里只放各问题报告里实际见过的设备号。设备名认得出来时永远以名字为准。
// Some devices carry no three-digit model in the name (#298: the Retroid Pocket G2 reports "Adreno (TM) 22" with device ID
// 0x43030b00, the same as the 735, and crashes exactly as the 735 in #169 does). Then the device ID decides; the table holds only
// IDs actually seen in the issue reports. A name that parses always wins.
inline int xbg_adreno_model_by_id(uint32_t device_id){
    switch(device_id){
    case 0x06050002u: return 650;
    case 0x06060001u: return 660;
    case 0x07030002u: return 730;
    case 0x43020000u: return 720;
    case 0x43020100u: return 722;
    case 0x43030b00u: return 735;
    case 0x43051401u: return 750;
    case 0x44050001u: return 830;
    default: return 0;
    }
}
inline int xbg_adreno_model_of(const char *device_name,uint32_t device_id){
    const int model=xbg_adreno_model(device_name);
    return model?model:xbg_adreno_model_by_id(device_id);
}

// 厂商 0x5143 是高通；740–799 这一族和 Adreno 720 缺省关掉这两个改写。720（骁龙 7 Gen 3，设备号 0x43020000）与 735、750
// 是同一代芯片（设备号最高字节都是 0x43），跑这两个改写时主菜单第一帧就 VK_ERROR_DEVICE_LOST（#263），与 740 当初（#141）
// 一样。同一代的 735 开着这两个改写、加上内联后能正常玩（#169），所以只加 720，不按设备号整代关掉。
// Vendor 0x5143 is Qualcomm; the 740-799 family and the Adreno 720 default both rewrites off. The 720 (Snapdragon 7 Gen 3,
// device ID 0x43020000) is the same chip generation as the 735 and 750 (0x43 in the top byte of the device ID), and with these
// rewrites it hits VK_ERROR_DEVICE_LOST on the main menu's first frame (#263), as the 740 did (#141). The 735 of the same
// generation runs fine with both rewrites on once its helpers are inlined (#169), so only the 720 is added rather than the
// whole generation by device ID.
inline bool xbg_adreno_rewrites_fault(uint32_t vendor_id,const char *device_name,uint32_t device_id=0){
    if(vendor_id!=0x5143)return false;
    const int model=xbg_adreno_model_of(device_name,device_id);
    return (model>=740 && model<800) || model==720;
}

// 与其它 gfx 开关相同的优先顺序：标记文件优先（只有明确的 0 关闭），其次是机型判断，最后才看环境变量。安卓端
// jni_android.c 对所有机型都设 DM_GFX_*_=1，所以机型判断必须排在环境变量前面，否则这两个缺省会失效。
// The same precedence as the other gfx switches: an existing marker wins (only an explicit 0 turns it off), then the device
// family, and the environment last. The Android JNI sets DM_GFX_* to 1 on every phone, so the device check has to come before
// the environment or these defaults would never take effect.
inline bool xbg_adreno_rewrite_option(bool marker_present,int marker,const char *environment,bool driver_faults){
    if(marker_present)return marker!='0';
    if(driver_faults)return false;
    return environment && atoi(environment)!=0;
}

// Adreno 750–799 这一族（骁龙 8 Gen 3 等）的高通着色器编译器 libllvm-qgl.so，遇到「子组指令写在被调用的
// 辅助函数里」的着色器会在建管线时段错误（addr=0x48，#123、#153、#166 与一份私下反馈，三星与小米共四台机器）。这一族上引擎
// 载入这种着色器时先把辅助函数内联进入口（导入包不变）；标记文件 gfx-inline 可显式开关（1 / 0）。
// The Qualcomm shader compiler of the Adreno 750-799 family (Snapdragon 8 Gen 3 and others; libllvm-qgl.so) segfaults while building a pipeline from a shader
// whose subgroup instructions sit in a called helper function (addr=0x48; #123, #153, #166 and one private report: four
// Samsung and Xiaomi phones). On this family the engine inlines the helpers into the entry point when it loads such a shader
// (the import pack is unchanged); the marker file gfx-inline turns it on or off explicitly (1 / 0).
// 骁龙 8s Gen 3 的 Adreno 735 是 750 那一代（设备号 0x43030b00），编译器同样在 098a126f92bf533a 上段错误（addr=0x48，#169：
// 报告者把内联放宽到 735 后能玩），所以 735 也内联。
// The Snapdragon 8s Gen 3's Adreno 735 is the 750's generation (device ID 0x43030b00), and its compiler segfaults on
// 098a126f92bf533a in the same way (addr=0x48, #169: the reporter extended the inlining to the 735 and the game ran), so the
// 735 is inlined too.
// Adreno 6xx 的旧驱动也有这个编译器问题：098a126f92bf533a 不内联时建管线段错误，被记进 gfx-pipe-skip，烟火处成了白色 / 彩色
// 方块（Galaxy Z Fold 3 的 660，#266 #265；Retroid Pocket 5 的 650 实测内联后能编，#243），所以 6xx 也内联。
// Old Adreno 6xx drivers have the same compiler problem: without inlining, 098a126f92bf533a crashes while its pipeline is built,
// lands in gfx-pipe-skip, and fire and smoke show white / coloured squares (the Galaxy Z Fold 3's 660, #266 #265; on a Retroid
// Pocket 5's 650 it compiles once inlined, #243), so the 6xx are inlined too.
inline bool xbg_adreno_compiler_needs_inline(uint32_t vendor_id,const char *device_name,uint32_t device_id=0){
    if(vendor_id!=0x5143)return false;
    const int model=xbg_adreno_model_of(device_name,device_id);
    return (model>=600 && model<700) || model==735 || (model>=750 && model<800);
}
// 片元阶段不支持子组的高通驱动（Adreno 650 的旧驱动，#243 #155：supportedStages 只有计算阶段）也要内联：流体计算着色器
// 098a126f92bf533a 不内联时，libllvm-qgl.so 在建管线时同样段错误（addr=0x48，Retroid Pocket 5 实测），内联后能编。
// 片元着色器在这类驱动上先做 quad 改写再内联（xbg_game.cpp），所以内联不会挡住片元那边的改写。
// Qualcomm drivers without fragment-stage subgroups (old Adreno 650 drivers, #243 #155: supportedStages holds only compute)
// need the inlining too: without it, the fluid compute shader 098a126f92bf533a crashes libllvm-qgl.so while its pipeline is
// built (addr=0x48, seen on a Retroid Pocket 5), and inlined it compiles. On such drivers fragment shaders get the quad rewrite
// before the inlining (xbg_game.cpp), so the inlining does not get in the way of the fragment rewrite.
inline bool xbg_adreno_inline_default(uint32_t vendor_id,const char *device_name,bool fragment_subgroups,uint32_t device_id=0){
    return xbg_adreno_compiler_needs_inline(vendor_id,device_name,device_id) || (vendor_id==0x5143 && !fragment_subgroups);
}
// 内联缺省是这一版才打开的机型（6xx、735，以及片元阶段不支持子组的高通驱动）：它们 gfx-pipe-skip 里没带内联记号的条目是在
// 没内联时记的，读到时重试一次。750–799 自 v2.0.2 起就内联，它们的条目本来就是内联时记的，不重试（否则更新后要再崩两次才重新记上）。
// Models whose inlining default is new in this version (6xx, 735, and Qualcomm drivers without fragment-stage subgroups): their
// gfx-pipe-skip entries without the inlining tag were recorded without inlining, so they are retried once. The 750-799 have been
// inlined since v2.0.2, so their entries were recorded with inlining anyway and are not retried (otherwise they would crash twice
// more after the update before being recorded again).
inline bool xbg_adreno_inline_is_new(uint32_t vendor_id,const char *device_name,uint32_t device_id=0,bool fragment_subgroups=true){
    if(vendor_id!=0x5143)return false;
    const int model=xbg_adreno_model_of(device_name,device_id);
    return (model>=600 && model<700) || model==735 || (!fragment_subgroups && !(model>=750 && model<800));
}

// Adreno 8xx：计算派发会多跑范围之外的调用（#256：830 上局部尺寸 8×4×1、y 方向工作组数为奇数时多一行工作组；#261 的 825 症状
// 相同），计算着色器载入时在入口加派发范围检查（xbg_spirv_dispatch.cpp）。标记文件 gfx-dispatch-guard 可显式开关（1 / 0）。
// Adreno 8xx: a compute dispatch also runs invocations outside its range (#256: on the 830, one extra row of work groups for
// local size 8x4x1 and an odd y group count; the 825 in #261 shows the same symptom), so compute shaders get the dispatch-range
// check at their entry when they load (xbg_spirv_dispatch.cpp). The marker file gfx-dispatch-guard turns it on or off
// explicitly (1 / 0).
// 另加 Adreno 722（#320，Retroid Pocket Duo）：营地画面上方出现与 #256 一样的硬边黑块。它跑的驱动与 830 同一支
// （0x80320049，830 上见过 0x8032004a / 0x80320050，Vulkan 1.3.284），这个检查在那一支上验证过；在 Redmi 的 730 旧驱动
// 0x8026705f（Vulkan 1.1）上强开这个检查，整个 3D 画面全黑。所以 722 只在驱动不早于 0x8032 这一支时打开，不按 7xx 整代打开。
// The Adreno 722 is added as well (#320, Retroid Pocket Duo): the same hard-edged black blocks as #256 at the top of the camp
// screen. It runs the same driver branch as the 830 (0x80320049; the 830s seen had 0x8032004a / 0x80320050, Vulkan 1.3.284),
// where this check is proven. Forcing the check on the Redmi's 730 with its older driver 0x8026705f (Vulkan 1.1) turned the
// whole 3D scene black. So the 722 gets it only with a driver from the 0x8032 branch or later, and the 7xx family as a whole
// is not switched on.
inline bool xbg_adreno_dispatch_overruns(uint32_t vendor_id,const char *device_name,uint32_t device_id=0,uint32_t driver_version=0){
    if(vendor_id!=0x5143)return false;
    const int model=xbg_adreno_model_of(device_name,device_id);
    return (model>=800 && model<900) || (model==722 && driver_version>=0x80320000u);
}

// 优先顺序：标记文件（只有明确的 0 关闭），其次机型判断（这一族缺省开），最后环境变量 DM_GFX_DISPATCH_GUARD（别的机型想开时用）。
// Precedence: an existing marker (only an explicit 0 turns it off), then the device family (on by default there), and the
// environment variable DM_GFX_DISPATCH_GUARD last (for turning it on elsewhere).
inline bool xbg_adreno_dispatch_guard_option(bool marker_present,int marker,const char *environment,bool driver_overruns){
    if(marker_present)return marker!='0';
    if(driver_overruns)return true;
    return environment && atoi(environment)!=0;
}

// 老 Adreno 6xx 驱动的选票上限（#265 #266 #307）：计算着色器的 ballot 多于 4 条时建管线失败（-13，Adreno 650 的 512.502 驱动实测），
// 流体着色器 098a126f92bf533a 有 8 条，火与烟成了方块。载入时把线程束聚合追加的选票换成每车道一位（xbg_spirv_ballot.cpp）。
// 标记文件 gfx-ballot-self 可显式开关（1 / 0），优先顺序同上面的派发范围检查；环境变量 DM_GFX_BALLOT_SELF 给别的机型打开。
// Old Adreno 6xx drivers' ballot limit (#265 #266 #307): building a compute pipeline with more than 4 ballots fails (-13,
// measured on the Adreno 650's 512.502 driver), and the fluid shader 098a126f92bf533a has 8, so fire and smoke turn into
// squares. At load the ballots of warp-aggregated appends become each lane's own bit (xbg_spirv_ballot.cpp). The marker file
// gfx-ballot-self turns it on or off explicitly (1 / 0), with the same precedence as the dispatch-range check above; the
// environment variable DM_GFX_BALLOT_SELF turns it on for other models.
inline bool xbg_adreno_ballot_limit(uint32_t vendor_id,const char *device_name,uint32_t device_id=0){
    if(vendor_id!=0x5143)return false;
    const int model=xbg_adreno_model_of(device_name,device_id);
    return model>=600 && model<700;
}
inline bool xbg_adreno_ballot_self_option(bool marker_present,int marker,const char *environment,bool ballot_limit){
    return xbg_adreno_dispatch_guard_option(marker_present,marker,environment,ballot_limit);
}

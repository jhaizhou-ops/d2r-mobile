// 直接调用生产的 Adreno 机型判断与开关优先级；只做字符串/整数运算，不需要 Vulkan 或 GPU。
// Call the production Adreno family check and switch precedence directly; string and integer work only, no Vulkan or GPU.
#include "../xbg_adreno_policy.h"
#include <stdio.h>

static int failures;
#define CHECK(expression) do { if(!(expression)){printf("FAIL line %d: %s\n",__LINE__,#expression);++failures;} } while(0)

int main(){
    // 设备名解析：只认 "Adreno" 之后的三位数字，认不出来算 0。
    // Device-name parsing: only three digits after "Adreno" count; anything else is 0.
    CHECK(xbg_adreno_model(nullptr)==0);
    CHECK(xbg_adreno_model("")==0);
    CHECK(xbg_adreno_model("Adreno")==0);
    CHECK(xbg_adreno_model("Adreno (TM) 730")==730);
    CHECK(xbg_adreno_model("Adreno (TM) 740")==740);
    CHECK(xbg_adreno_model("Adreno 750")==750);
    CHECK(xbg_adreno_model("adreno 740")==740);
    CHECK(xbg_adreno_model("Adreno (TM) 830")==830);
    CHECK(xbg_adreno_model("Adreno 642L")==642);
    CHECK(xbg_adreno_model("Adreno 740 (v2)")==740);
    CHECK(xbg_adreno_model("Adreno X1-85")==0);
    CHECK(xbg_adreno_model("Adreno 7400")==0);
    CHECK(xbg_adreno_model("Mali-G715")==0);

    // 设备名认不出型号时按设备号（#298：Retroid Pocket G2 报 "Adreno (TM) 22"，设备号同 735）；认得出名字时名字为准。
    // When the name gives no model, the device ID decides (#298: the Retroid Pocket G2 reports "Adreno (TM) 22" with the 735's
    // device ID); a name that parses always wins.
    CHECK(xbg_adreno_model_by_id(0x43030b00)==735);
    CHECK(xbg_adreno_model_by_id(0x43020000)==720);
    CHECK(xbg_adreno_model_by_id(0x12345678)==0);
    CHECK(xbg_adreno_model_of("Adreno (TM) 22",0x43030b00)==735);
    CHECK(xbg_adreno_model_of("Adreno (TM) 22",0x12345678)==0);
    CHECK(xbg_adreno_model_of("Adreno (TM) 730",0x43030b00)==730);
    CHECK(xbg_adreno_model_of(nullptr,0x43051401)==750);
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 22",0x43030b00));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 22",0x43030b00));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 22",0x12345678));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 22"));
    CHECK(xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 22",0x43020000));
    CHECK(!xbg_adreno_compiler_needs_inline(0x1234,"Adreno (TM) 22",0x43030b00));
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 8",0x44050001));
    // 6xx 的内联与重试同样按设备号认（#298 的做法用到 #287）。
    // The 6xx inlining and retry are recognised by device ID as well (#298's fallback applied to #287).
    CHECK(xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 22",0x43030b00));
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno",0x06050002));
    CHECK(xbg_adreno_inline_is_new(0x5143,"Adreno",0x06060001));
    CHECK(!xbg_adreno_inline_is_new(0x5143,"Adreno",0x43051401));

    // 只有高通 740–799 这一族缺省关掉两个改写。
    // Only Qualcomm's 740-799 family defaults both rewrites off.
    CHECK(xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 740"));
    CHECK(xbg_adreno_rewrites_fault(0x5143,"Adreno 750"));
    CHECK(xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 799"));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 730"));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 735"));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 830"));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,nullptr));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,"Adreno X1-85"));
    CHECK(!xbg_adreno_rewrites_fault(0x10002,"Adreno (TM) 740"));
    CHECK(!xbg_adreno_rewrites_fault(0,"Adreno 750"));

    // 载入时内联辅助函数的只有高通 750–799（编译器崩的那一族）；740 只关改写。
    // Only Qualcomm's 750-799 family (whose compiler crashes) inlines the helpers at load; 740 only has the rewrites off.
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 750"));
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno 799"));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 740"));
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 735"));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 730"));

    // Adreno 720 也缺省关掉两个改写（#263）；同一代的 735 不关（#169 开着能玩），只内联。
    // The Adreno 720 also defaults both rewrites off (#263); the 735 of the same generation does not (it ran fine with them on in
    // #169), it is only inlined.
    CHECK(xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 720"));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 725"));
    CHECK(!xbg_adreno_rewrites_fault(0x5143,"Adreno (TM) 732"));
    CHECK(!xbg_adreno_rewrites_fault(0x13b5,"Mali-G720"));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 720"));

    // 6xx 也内联（#266 的 660、#243 的 650）；这一版新打开内联的机型（6xx、735）重试没内联时记的跳过条目，750–799 不重试。
    // The 6xx are inlined too (#266's 660, #243's 650); models whose inlining is new in this version (6xx, 735) retry skip entries
    // recorded without inlining, the 750-799 do not.
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 660"));
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 650"));
    CHECK(xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 618"));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 540"));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 730"));
    CHECK(xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 660"));
    CHECK(xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 735"));
    CHECK(!xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 750"));
    CHECK(!xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 730"));
    CHECK(!xbg_adreno_inline_is_new(0x13b5,"Mali-G610"));

    // 内联的缺省：上面那些机型（6xx、735、750–799），加上片元阶段不支持子组的高通驱动（Adreno 650 旧驱动，#243）；别家不管。
    // The inlining default: the models above (6xx, 735, 750-799), plus Qualcomm drivers without fragment-stage subgroups (old
    // Adreno 650 drivers, #243); other vendors are left alone.
    CHECK(xbg_adreno_inline_default(0x5143,"Adreno (TM) 750",true));
    CHECK(xbg_adreno_inline_default(0x5143,"Adreno (TM) 650",false));
    CHECK(xbg_adreno_inline_default(0x5143,"Adreno (TM) 650",true));
    CHECK(!xbg_adreno_inline_default(0x5143,"Adreno (TM) 730",true));
    CHECK(xbg_adreno_inline_default(0x5143,"Adreno (TM) 730",false));
    CHECK(!xbg_adreno_inline_default(0x13b5,"Mali-G925-Immortalis MC12",false));
    CHECK(!xbg_adreno_inline_default(0x144d,"Samsung Xclipse 940",false));
    CHECK(xbg_adreno_inline_default(0x5143,"Adreno (TM) 22",true,0x43030b00u));
    // 片元阶段不支持子组的高通驱动也算这一版新打开内联，旧条目重试一次；750–799 照旧不重试，别家不管。
    // Qualcomm drivers without fragment-stage subgroups also count as newly inlined, so old entries are retried once; the 750-799
    // still are not, and other vendors are left alone.
    CHECK(xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 730",0,false));
    CHECK(!xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 730",0,true));
    CHECK(!xbg_adreno_inline_is_new(0x5143,"Adreno (TM) 750",0,false));
    CHECK(!xbg_adreno_inline_is_new(0x13b5,"Mali-G610",0,false));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,"Adreno (TM) 830"));
    CHECK(!xbg_adreno_compiler_needs_inline(0x5143,nullptr));
    CHECK(!xbg_adreno_compiler_needs_inline(0x10002,"Adreno 750"));

    // 优先级：标记文件 > 机型判断 > 环境变量。
    // Precedence: marker file > device family > environment.
    CHECK(xbg_adreno_rewrite_option(true,'1',nullptr,false));
    CHECK(xbg_adreno_rewrite_option(true,'1',"0",false));
    CHECK(xbg_adreno_rewrite_option(true,'1',nullptr,true));
    CHECK(xbg_adreno_rewrite_option(true,'1',"0",true));
    CHECK(!xbg_adreno_rewrite_option(true,'0',"1",false));
    CHECK(!xbg_adreno_rewrite_option(true,'0',"1",true));
    CHECK(xbg_adreno_rewrite_option(true,EOF,"0",false)); // 空标记文件读回 EOF，与其它开关一样当作开 | an empty marker reads EOF, on like the other switches
    CHECK(xbg_adreno_rewrite_option(false,-1,"1",false));
    CHECK(!xbg_adreno_rewrite_option(false,-1,"1",true));
    CHECK(!xbg_adreno_rewrite_option(false,-1,nullptr,true));
    CHECK(!xbg_adreno_rewrite_option(false,-1,"0",false));
    CHECK(!xbg_adreno_rewrite_option(false,-1,nullptr,false));
    CHECK(xbg_adreno_rewrite_option(false,-1,"2",false));

    // 派发范围检查：高通 8xx 与 722 缺省开。
    // The dispatch-range check: on by default on Qualcomm's 8xx and the 722.
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 830"));
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 800"));
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno 840"));
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 899"));
    // 另加 722（#320），只在 0x8032 这一支驱动上；没报型号时按设备号认；它两边的 720、730 不变
    // The 722 is added (#320), only with a driver from the 0x8032 branch; recognised by device ID when the name has no model;
    // the 720 and 730 on either side are unchanged
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 722",0x43020100,0x80320049));
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 22",0x43020100,0x80320049));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 722",0x43020100,0x8026705f));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 722"));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 720",0x43020000,0x80320049));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 730",0x07030002,0x80320049));
    CHECK(xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 830",0x44050001,0x8026705f));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 720"));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 730"));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 750"));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno (TM) 799"));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,"Adreno X1-85"));
    CHECK(!xbg_adreno_dispatch_overruns(0x5143,nullptr));
    CHECK(!xbg_adreno_dispatch_overruns(0x10002,"Adreno (TM) 830"));
    CHECK(!xbg_adreno_dispatch_overruns(0x13b5,"Mali-G715"));

    // 优先级：标记文件 > 机型判断 > 环境变量。
    // Precedence: marker file > device family > environment.
    CHECK(xbg_adreno_dispatch_guard_option(true,'1',nullptr,false));
    CHECK(xbg_adreno_dispatch_guard_option(true,'1',"0",false));
    CHECK(xbg_adreno_dispatch_guard_option(true,EOF,nullptr,false));
    CHECK(!xbg_adreno_dispatch_guard_option(true,'0',"1",true));
    CHECK(!xbg_adreno_dispatch_guard_option(true,'0',nullptr,true));
    CHECK(xbg_adreno_dispatch_guard_option(false,-1,nullptr,true));
    CHECK(xbg_adreno_dispatch_guard_option(false,-1,"0",true));
    CHECK(xbg_adreno_dispatch_guard_option(false,-1,"1",false));
    CHECK(!xbg_adreno_dispatch_guard_option(false,-1,"0",false));
    CHECK(!xbg_adreno_dispatch_guard_option(false,-1,nullptr,false));

    // 选票上限：只有 6xx（#265 #266 #307：650、660、619），按名字或按设备号；7xx、8xx、别的厂商不算。标记文件优先。
    // Ballot limit: only the 6xx (#265 #266 #307: 650, 660, 619), by name or by device id; not 7xx, 8xx or other vendors. The marker file wins.
    CHECK(xbg_adreno_ballot_limit(0x5143,"Adreno (TM) 650"));
    CHECK(xbg_adreno_ballot_limit(0x5143,"Adreno (TM) 660"));
    CHECK(xbg_adreno_ballot_limit(0x5143,"Adreno (TM) 619"));
    CHECK(xbg_adreno_ballot_limit(0x5143,"Adreno (TM) 6",0x06050002));
    CHECK(!xbg_adreno_ballot_limit(0x5143,"Adreno (TM) 730"));
    CHECK(!xbg_adreno_ballot_limit(0x5143,"Adreno (TM) 735"));
    CHECK(!xbg_adreno_ballot_limit(0x5143,"Adreno (TM) 830"));
    CHECK(!xbg_adreno_ballot_limit(0x13b5,"Mali-G615"));
    CHECK(!xbg_adreno_ballot_limit(0x5143,nullptr));
    CHECK(xbg_adreno_ballot_self_option(false,-1,nullptr,true));
    CHECK(!xbg_adreno_ballot_self_option(true,'0',nullptr,true));
    CHECK(xbg_adreno_ballot_self_option(true,'1',nullptr,false));
    CHECK(xbg_adreno_ballot_self_option(false,-1,"1",false));
    CHECK(!xbg_adreno_ballot_self_option(false,-1,nullptr,false));

    if(failures){printf("FAIL %d check(s)\n",failures);return 1;}
    printf("PASS Adreno policy: 720 and 740-799 default off, 6xx, 735 and 750-799 inline helpers (6xx and 735 retry old skips), 8xx and 722 dispatch guard, 6xx ballots to lane bits, other vendors unchanged, marker file still wins\n");
    return 0;
}

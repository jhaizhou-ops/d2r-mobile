// 老 Adreno 6xx 驱动的选票上限（#265 #266 #307）。流体计算着色器 098a126f92bf533a 有 8 条 ballot(true)；Adreno 650 的
// 512.502 驱动建这条管线时返回 -13，留下任意 1–4 条就能建（@NaceurBouhamed 在手机上逐条试过），于是火与烟成了白色 / 彩色方块。
// 这 8 条全是线程束聚合追加：mask = ballot(true).x；首领 = FindUMsb(mask)；首领对工作组计数器原子加 bitCount(mask)；洗牌把
// 旧值广播给本线程束；每个车道的位置 = 旧值 + bitCount(低于自己的车道掩码 & mask)。把 mask 换成只含本车道的一位后，每个车道
// 都是自己的首领：各自原子加 1，洗牌取回自己的旧值，低于自己的计数为 0。每个车道照样拿到一个独占的位置，只是原子加从每线程束
// 一次变成每车道一次、位置先后可能不同；模块里不再有选票指令。
// 必须在 warp32 改写之前做（xbg_game.cpp warp_rewrite）：子组宽于 32 道时 warp32 把车道号读成 id & 31、低于自己的掩码取本线程束
// 那一字、洗牌限在本线程束，这里新加的车道号读取同样被它改写，于是首领判断、掩码与洗牌都还对得上；warp32 不改时调用方丢掉本改写。
// Old Adreno 6xx drivers' ballot limit (#265 #266 #307). The fluid compute shader 098a126f92bf533a has 8 ballot(true); the
// Adreno 650's 512.502 driver returns -13 when its pipeline is built, and builds it with any 1-4 of them left (@NaceurBouhamed
// tried them one by one on the phone), so fire and smoke turn into white / coloured squares.
// All 8 are warp-aggregated appends: mask = ballot(true).x; leader = FindUMsb(mask); the leader atomically adds bitCount(mask)
// to a workgroup counter; a shuffle broadcasts the old value inside the warp; each lane's slot = old value + bitCount(mask of
// lanes below it & mask). With mask holding only the lane's own bit, every lane is its own leader: each adds 1 atomically, the
// shuffle hands back its own old value, and the count of lanes below is 0. Every lane still gets a slot of its own, with one
// atomic add per lane instead of one per warp and possibly a different order; no ballot instruction is left in the module.
// It must run before the warp32 rewrite (xbg_game.cpp warp_rewrite): on subgroups wider than 32 lanes warp32 reads the lane
// id as id & 31, takes the lower-lanes mask from the lane's own warp word and keeps shuffles inside the warp, and it rewrites
// the lane-id read added here the same way, so the leader test, the mask and the shuffle still agree; when warp32 does not
// apply, the caller drops this rewrite.
#include "xbg_spirv_ballot.h"

namespace {
enum : uint32_t {
    OpName = 5, OpEntryPoint = 15, OpTypeInt = 21, OpTypeVector = 23, OpTypePointer = 32, OpConstantTrue = 41, OpConstant = 43,
    OpFunction = 54, OpVariable = 59, OpLoad = 61, OpDecorate = 71, OpCompositeConstruct = 80, OpCompositeExtract = 81,
    OpShiftLeftLogical = 196, OpBitwiseAnd = 199, OpGroupNonUniformBallot = 339,
    ModelGLCompute = 5, DecBuiltIn = 11, StorageInput = 1, BuiltInSubgroupLocalInvocationId = 41,
};
inline uint32_t inst(uint32_t op, uint32_t words) { return (words << 16) | op; }
}

size_t xbg_spirv_ballot_self(const uint32_t *in, size_t n, std::vector<uint32_t> &out, size_t min_ballots) {
    out.clear();
    if (!in || n < 5 || in[0] != 0x07230203u) return 0;
    const uint32_t bound = in[3];
    // 第一遍：入口、车道号变量、类型、常量与全部选票。
    // Pass 1: entry points, the lane-id variable, types, constants and every ballot.
    std::vector<uint8_t> is_true(bound, 0);
    std::vector<uint32_t> ptr_pointee(bound, 0), ptr_class(bound, 0);
    uint32_t lane_decorated = 0, lane_var = 0, t_uint = 0, t_v4uint = 0, c0 = 0, c1 = 0, c31 = 0;
    size_t entries = 0, compute_entries = 0, first_func = 0, ballots = 0;
    std::vector<size_t> sites;
    for (size_t i = 5; i < n;) {
        const uint32_t wc = in[i] >> 16, op = in[i] & 0xffff;
        if (!wc || i + wc > n) return 0;
        if (op == OpEntryPoint && wc >= 3) { ++entries; if (in[i + 1] == ModelGLCompute) ++compute_entries; }
        else if (op == OpDecorate && wc == 4 && in[i + 2] == DecBuiltIn && in[i + 3] == BuiltInSubgroupLocalInvocationId) lane_decorated = in[i + 1];
        else if (op == OpTypeInt && wc == 4 && in[i + 2] == 32 && in[i + 3] == 0 && !t_uint) t_uint = in[i + 1];
        else if (op == OpTypeVector && wc == 4 && t_uint && in[i + 2] == t_uint && in[i + 3] == 4 && !t_v4uint) t_v4uint = in[i + 1];
        else if (op == OpTypePointer && wc == 4 && in[i + 1] < bound) { ptr_class[in[i + 1]] = in[i + 2]; ptr_pointee[in[i + 1]] = in[i + 3]; }
        else if (op == OpConstantTrue && wc == 3 && in[i + 2] < bound) is_true[in[i + 2]] = 1;
        else if (op == OpConstant && wc == 4 && t_uint && in[i + 1] == t_uint) {
            if (in[i + 3] == 0 && !c0) c0 = in[i + 2];
            else if (in[i + 3] == 1 && !c1) c1 = in[i + 2];
            else if (in[i + 3] == 31 && !c31) c31 = in[i + 2];
        }
        else if (op == OpVariable && wc >= 4 && in[i + 2] == lane_decorated && in[i + 3] == StorageInput && in[i + 1] < bound &&
                 ptr_class[in[i + 1]] == StorageInput && ptr_pointee[in[i + 1]] == t_uint && t_uint) lane_var = in[i + 2];
        else if (op == OpFunction && !first_func) first_func = i;
        else if (op == OpGroupNonUniformBallot) {
            ++ballots;
            if (wc != 5 || !t_v4uint || in[i + 1] != t_v4uint || in[i + 4] >= bound || !is_true[in[i + 4]]) return 0;
            sites.push_back(i);
        }
        i += wc;
    }
    if (!entries || compute_entries != entries || !first_func || !lane_var || ballots <= min_ballots || sites.size() != ballots) return 0;
    // 第二遍：每条选票的结果只许被「取第 0 字」读，或出现在调试名里；别的用法一律不改模块。字面量碰巧等于这个 id 也算别的用法（保守）。
    // Pass 2: each ballot result may only be read by "extract word 0", or named in debug info; any other use leaves the module
    // unchanged. A literal that happens to equal the id counts as another use too (conservative).
    std::vector<uint8_t> is_ballot(bound, 0);
    for (size_t s : sites) is_ballot[in[s + 2]] = 1;
    for (size_t i = 5; i < n;) {
        const uint32_t wc = in[i] >> 16, op = in[i] & 0xffff;
        const bool defining = op == OpGroupNonUniformBallot;
        for (uint32_t w = 1; w < wc; ++w) {
            if (in[i + w] >= bound || !is_ballot[in[i + w]]) continue;
            if (defining && w == 2) continue;
            if (op == OpName && w == 1) continue;
            if (op == OpCompositeExtract && wc == 5 && w == 3 && in[i + 4] == 0) continue;
            return 0;
        }
        i += wc;
    }
    // 新 id：缺的常量各一个，每条选票三个（读车道号、& 31、移位）。
    // New ids: one for each missing constant, three per ballot (lane-id load, & 31, shift).
    uint32_t next = bound;
    std::vector<uint32_t> consts;
    auto need = [&](uint32_t &id, uint32_t value) { if (!id) { id = next++; consts.insert(consts.end(), {inst(OpConstant, 4), t_uint, id, value}); } };
    need(c0, 0); need(c1, 1); need(c31, 31);
    out.reserve(n + consts.size() + sites.size() * 16);
    out.insert(out.end(), in, in + 5);
    size_t site = 0;
    for (size_t i = 5; i < n;) {
        const uint32_t wc = in[i] >> 16;
        if (i == first_func) out.insert(out.end(), consts.begin(), consts.end());
        if (site < sites.size() && i == sites[site]) {
            const uint32_t result = in[i + 2], lane = next++, low = next++, bit = next++;
            out.insert(out.end(), {inst(OpLoad, 4), t_uint, lane, lane_var});
            out.insert(out.end(), {inst(OpBitwiseAnd, 5), t_uint, low, lane, c31});
            out.insert(out.end(), {inst(OpShiftLeftLogical, 5), t_uint, bit, c1, low});
            out.insert(out.end(), {inst(OpCompositeConstruct, 7), t_v4uint, result, bit, c0, c0, c0});
            ++site;
        } else out.insert(out.end(), in + i, in + i + wc);
        i += wc;
    }
    out[3] = next;
    return sites.size();
}

// 线程束聚合追加里的选票换成每个车道自己的一位：模块不再有子组选票指令（见 xbg_spirv_ballot.cpp）
// The ballots of warp-aggregated appends become each lane's own bit, so the module has no subgroup ballot left (see
// xbg_spirv_ballot.cpp)
#pragma once
#include <cstddef>
#include <cstdint>
#include <vector>

// 计算模块里 OpGroupNonUniformBallot 多于 min_ballots 条、且每条都是 ballot(true)、结果只经 OpCompositeExtract 取第 0 字时，
// 把每条换成 (1 << (车道号 & 31), 0, 0, 0)，车道号从模块自己的 SubgroupLocalInvocationId 变量读。返回换掉的条数（out 为新模块）；
// 返回 0 表示模块原样使用（out 为空）：不是计算模块、选票不多于 min_ballots、有别的用法的选票、或没有车道号变量。
// In a compute module with more than min_ballots OpGroupNonUniformBallot, all of them ballot(true) and each result read only
// through OpCompositeExtract of word 0, replaces each with (1 << (lane & 31), 0, 0, 0), the lane read from the module's own
// SubgroupLocalInvocationId variable. Returns the number replaced (out holds the new module); 0 means the module is used
// unchanged (out is empty): not a compute module, no more than min_ballots ballots, a ballot used any other way, or no
// lane-id variable.
size_t xbg_spirv_ballot_self(const uint32_t *words, size_t count, std::vector<uint32_t> &out, size_t min_ballots = 4);

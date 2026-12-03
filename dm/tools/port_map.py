#!/usr/bin/env python3
# 两版游戏主程序之间的地址平移表：旧版（已适配的版本）里的任何地址 → 新版里的同一处。
# 用法：port_map.py <旧 main（NSO）> <新 main（NSO）> <输出 .tsv> [人工条目 .tsv] [C 头文件]
# 做法（不看源码、只比两份机器码）：
#   代码段：每条指令把与位置有关的立即数（b / bl / b.cond / cbz / tbz / adr / adrp）遮掉；两版里各只出现一次的 8 条指令窗口当锚点，
#           同一平移量的相邻锚点连成一段，再向两头逐条比到第一条不同的指令为止。段内每条指令遮掉后都相同，PC 相对跳转的目标也都换算核过。
#   只读数据 / 数据 / bss：从已对上的代码里取「adrp + add / ldr / str」算出的地址，两版同一组指令各算一个，得到一对（旧地址, 新地址）；
#           同一平移量连成段。段只在两头都有引用的范围内成立；两段之间没有引用的空隙不认（查表落在空隙里就是「没对上」）。
# 输出每行：种类（text / data）、旧起点、旧终点（不含）、平移量、证据数（代码段 = 指令条数，数据段 = 引用对数），十六进制。
# Address translation table between two builds of the game's main program: any address in the old (already supported) build -> the same place in the new one.
# Usage: port_map.py <old main (NSO)> <new main (NSO)> <output .tsv> [hand-checked entries .tsv] [C header]
# Method (no source, only the two machine codes): code is compared instruction by instruction with position-dependent immediates masked (b / bl / b.cond /
# cbz / tbz / adr / adrp); 8-instruction windows that occur once in each build are anchors, neighbouring anchors with the same shift form a run, extended
# both ways to the first differing instruction, and PC-relative targets inside a run are checked through the map. Read-only data / data / bss pairs come
# from "adrp + add / ldr / str" in matched code, computed in both builds; equal shifts form runs, valid only between references at both ends.
import struct, sys, collections
import numpy as np
import lz4.block

def load(path):
    d = open(path, 'rb').read(); assert d[:4] == b'NSO0', path
    flags = struct.unpack_from('<I', d, 0xc)[0]; segs = [struct.unpack_from('<III', d, 0x10 + i * 0x10) for i in range(3)]
    bss = struct.unpack_from('<I', d, 0x3c)[0]; csz = struct.unpack_from('<III', d, 0x60)
    img = bytearray(segs[2][1] + segs[2][2] + bss)
    for i, (fo, mo, sz) in enumerate(segs):
        raw = d[fo:fo + csz[i]]
        if flags >> i & 1: raw = lz4.block.decompress(raw, uncompressed_size=sz)
        img[mo:mo + sz] = raw
    return bytes(img), segs, bss, d[0x40:0x50].hex()

def words(img, n): return np.frombuffer(img[:n & ~3], dtype='<u4').copy()

def masked(w):
    m = w.copy()
    b_bl = ((w >> 26) & 0x1f) == 0x05; m[b_bl] &= 0xfc000000                     # b / bl
    adr = (w & 0x1f000000) == 0x10000000; m[adr] &= 0x9f00001f                     # adr / adrp
    bc = (w & 0xff000010) == 0x54000000; m[bc] &= 0xff00001f                       # b.cond
    cb = (w & 0x7e000000) == 0x34000000; m[cb] &= 0xff00001f                       # cbz / cbnz
    tb = (w & 0x7e000000) == 0x36000000; m[tb] &= 0xfff8001f                       # tbz / tbnz
    ldl = (w & 0x3b000000) == 0x18000000; m[ldl] &= 0xff00001f                     # ldr (literal)
    # adrp 之后 3 条内、以它的目的寄存器为基址的 add（立即数）/ ldr / str（无符号偏移）：低 12 位是页内偏移，数据挪了就变，遮掉
    # within 3 instructions after an adrp, add (immediate) / ldr / str (unsigned offset) based on its destination: the low 12 bits are the in-page offset
    isadrp = (w & 0x9f000000) == 0x90000000; rd = w & 31; base = (w >> 5) & 31
    addi = (w & 0x7f800000) == 0x11000000; lsu = (w & 0x3b000000) == 0x39000000
    comp = np.zeros(len(w), dtype=bool)
    for k in (1, 2, 3):
        hit = np.zeros(len(w), dtype=bool); hit[k:] = isadrp[:-k] & (rd[:-k] == base[k:]); comp |= hit
    m[comp & (addi | lsu)] &= 0xffc003ff
    return m

def pcrel_target(w, pc):
    w = int(w)
    if (w >> 26) & 0x1f == 0x05: o = w & 0x3ffffff; o -= (o & 0x2000000) << 1; return pc + o * 4
    if w & 0xff000010 == 0x54000000 or w & 0x7e000000 == 0x34000000 or w & 0x3b000000 == 0x18000000:
        o = (w >> 5) & 0x7ffff; o -= (o & 0x40000) << 1; return pc + o * 4
    if w & 0x7e000000 == 0x36000000: o = (w >> 5) & 0x3fff; o -= (o & 0x2000) << 1; return pc + o * 4
    if w & 0x9f000000 == 0x10000000: o = ((w >> 3) & 0x1ffffc) | ((w >> 29) & 3); o -= (o & 0x100000) << 1; return pc + o
    if w & 0x9f000000 == 0x90000000: o = ((w >> 3) & 0x1ffffc) | ((w >> 29) & 3); o -= (o & 0x100000) << 1; return (pc & ~0xfff) + (o << 12)
    return None

def text_runs(ma, mb, K=8):
    # 锚点：两边各只出现一次的 K 条窗口 | anchors: K-word windows unique in both builds
    def keys(m):
        h = np.zeros(len(m) - K + 1, dtype=np.uint64)
        for i in range(K): h = h * np.uint64(1000003) ^ m[i:len(m) - K + 1 + i].astype(np.uint64)
        return h
    ka, kb = keys(ma), keys(mb)
    ua, ia, ca = np.unique(ka, return_index=True, return_counts=True); ub, ib, cb = np.unique(kb, return_index=True, return_counts=True)
    ua, ia = ua[ca == 1], ia[ca == 1]; ub, ib = ub[cb == 1], ib[cb == 1]
    common, xa, xb = np.intersect1d(ua, ub, return_indices=True)
    A = sorted(zip(ia[xa].tolist(), ib[xb].tolist()))
    runs = []; covered = np.zeros(len(ma), dtype=bool)
    for a, b in A:
        if covered[a]: continue
        s, t = a, b
        while s > 0 and t > 0 and not covered[s - 1] and ma[s - 1] == mb[t - 1]: s -= 1; t -= 1
        e, u = a, b
        while e < len(ma) and u < len(mb) and ma[e] == mb[u]: e += 1; u += 1
        covered[s:e] = True; runs.append((s, e, t - s))
    runs.sort(); return runs

def lis_filter(runs):
    # 只留前后顺序一致的段：按旧起点排好，取新起点递增、长度加权最大的一条链；乱序的段多是相同代码被错配到别处
    # keep only runs in a consistent order: weighted longest chain with increasing new starts; out-of-order runs are mostly identical code matched elsewhere
    n = len(runs); best = [0] * n; prev = [-1] * n
    import bisect
    keys = []; vals = []   # 按新终点排的 (新终点, 最优值, 下标)，单调栈 | (new end, best value, index), monotone
    for k, (s, e, d) in enumerate(runs):
        ns = s + d; w = e - s
        p = bisect.bisect_right(keys, ns) - 1
        best[k] = w + (vals[p][0] if p >= 0 else 0); prev[k] = vals[p][1] if p >= 0 else -1
        ne = e + d; q = bisect.bisect_left(keys, ne)
        if q > 0 and vals[q - 1][0] >= best[k]: continue
        while q < len(keys) and vals[q][0] <= best[k]: del keys[q]; del vals[q]
        keys.insert(q, ne); vals.insert(q, (best[k], k))
    k = max(range(n), key=lambda x: best[x]); keep = set()
    while k >= 0: keep.add(k); k = prev[k]
    return [runs[k] for k in sorted(keep)]

def ldst_scale(v):
    sc = v >> 30
    if v & 0x04000000 and (v >> 23) & 1 and sc == 0: sc = 4   # 128 位 SIMD | 128-bit SIMD
    return sc

def main():
    old, new, out = sys.argv[1:4]
    ia, sa, bssa, bida = load(old); ib, sb, bssb, bidb = load(new)
    ta, tb = sa[0][2], sb[0][2]
    wa, wb = words(ia, ta), words(ib, tb)
    ma, mb = masked(wa), masked(wb)
    runs = lis_filter(text_runs(ma, mb)); n0 = len(runs)
    # 段内 PC 相对目标核对：按表换算后须等于新版的目标；对不上的指令处把段切开，短于 4 条的碎段丢掉；反复到没有对不上的
    # check PC-relative targets inside runs: through the map they must equal the new build's; cut runs at mismatches, drop pieces under 4 instructions; repeat
    for rnd in range(6):
        starts = np.array([r[0] for r in runs]); ends = np.array([r[1] for r in runs]); dels = np.array([r[2] for r in runs])
        def tmap(a):
            i = a // 4; k = np.searchsorted(starts, i, side='right') - 1
            if k < 0 or i >= ends[k]: return None
            return a + int(dels[k]) * 4
        cut = []; bad = 0
        for s, e, d in runs:
            last = s
            for i in range(s, e):
                w0 = int(wa[i]); t0 = pcrel_target(w0, i * 4)
                if t0 is None or t0 >= ta: continue
                n1 = tmap(t0)
                if n1 is None or n1 == pcrel_target(int(wb[i + d]), (i + d) * 4): continue
                bad += 1
                if i - last >= 4: cut.append((last, i, d))
                last = i + 1
            if e - last >= 4: cut.append((last, e, d))
        runs = cut
        if not bad: break
    starts = np.array([r[0] for r in runs]); ends = np.array([r[1] for r in runs]); dels = np.array([r[2] for r in runs])
    # 数据引用对：adrp + add / ldr / str 两版各算一个地址 | data reference pairs
    pairs = collections.Counter()
    for s, e, d in runs:
        for i in range(s, e):
            w0 = int(wa[i])
            if w0 & 0x9f000000 != 0x90000000: continue
            t0 = pcrel_target(w0, i * 4); t1 = pcrel_target(int(wb[i + d]), (i + d) * 4); rd = w0 & 31
            for j in (1, 2, 3):
                if i + j >= e: break
                v0, v1 = int(wa[i + j]), int(wb[i + d + j])
                if (v0 >> 5) & 31 != rd: continue
                if v0 & 0x7f800000 == 0x11000000: o0 = (v0 >> 10) & 0xfff; o1 = (v1 >> 10) & 0xfff
                elif v0 & 0x3b000000 == 0x39000000: sc = ldst_scale(v0); o0 = ((v0 >> 10) & 0xfff) << sc; o1 = ((v1 >> 10) & 0xfff) << sc
                else: continue
                pairs[(t0 + o0, (t1 + o1) - (t0 + o0))] += 1; break
    pts = sorted(pairs.items()); druns = []
    for (a, d), n in pts:
        if druns and druns[-1][2] == d: druns[-1][1] = a + 1; druns[-1][3] += n
        else: druns.append([a, a + 1, d, n])
    cover = int((ends - starts).sum()) * 4
    with open(out, 'w') as f:
        f.write('# port_map %s -> %s\n# kind\told_start\told_end\tdelta\tevidence\n' % (bida, bidb))
        for s, e, d in runs: f.write('text\t%x\t%x\t%x\t%d\n' % (s * 4, e * 4, d * 4 & 0xffffffffffffffff, e - s))
        for a, e, d, n in druns: f.write('data\t%x\t%x\t%x\t%d\n' % (a, e, d & 0xffffffffffffffff, n))
    # 人工核过的条目（落在两段之间的空隙里、自动对位没覆盖到的地址）：每行 旧地址 新地址 说明 | hand-checked entries (addresses in gaps between runs)
    manual = []
    if len(sys.argv) > 4:
        for l in open(sys.argv[4], encoding='utf-8'):
            if l.startswith('#') or not l.strip(): continue
            f = l.rstrip('\n').split('\t'); manual.append((int(f[0], 16), int(f[1], 16)))
    if len(sys.argv) > 5:   # C 头文件：宿主运行时换算地址用 | C header for the host's run-time translation
        with open(sys.argv[5], 'w') as h:
            h.write('// 由 dm/tools/port_map.py 生成，不要手改 | generated by dm/tools/port_map.py, do not edit\n')
            h.write('// 游戏主程序 %s → %s 的地址平移表：代码段（逐条指令对上的区间）、数据（两版同一组取址指令算出的地址对）、人工核过的条目\n' % (bida, bidb))
            h.write('// Address translation of the game main program %s -> %s: code runs, data reference runs, hand-checked entries\n' % (bida, bidb))
            h.write('#define DM_PORT_TEXT_END_OLD 0x%xu\n' % ta)
            h.write('static const uint32_t dm_port_text[][3] = {\n')
            for s_, e_, d_ in runs: h.write('{0x%x,0x%x,0x%x},' % (s_ * 4, e_ * 4, (d_ * 4) & 0xffffffff))
            h.write('};\nstatic const uint32_t dm_port_data[][3] = {\n')
            for a_, e_, d_, n_ in druns: h.write('{0x%x,0x%x,0x%x},' % (a_, e_, d_ & 0xffffffff))
            h.write('};\nstatic const uint32_t dm_port_manual[][2] = {\n')
            for o_, n_ in manual: h.write('{0x%x,0x%x},' % (o_, n_))
            h.write('{0,0}};\n')
    print('代码段：锚点连成 %d 段，顺序过滤与跳转核对后 %d 段，覆盖 %.2f%%（%d / %d 字节），最后一轮对不上 %d 条（共 %d 轮）' % (n0, len(runs), 100.0 * cover / ta, cover, ta, bad, rnd + 1))
    print('数据：%d 对引用，连成 %d 段' % (len(pts), len(druns)))

if __name__ == '__main__': main()

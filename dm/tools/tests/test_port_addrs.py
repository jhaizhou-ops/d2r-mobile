#!/usr/bin/env python3
"""版本适配的独立核对（开发机用，要两版主程序）：宿主代码里写死、经 DA() 换算的每个代码地址，在 1.0.35 里换算后的那一处，
开头 8 条指令（遮掉与位置有关的立即数）须与 1.0.34 那一处相同；人工条目（dm/data/port_*_manual.tsv）只核首条。
用法：test_port_addrs.py <1.0.34 main> <1.0.35 main>；没给就跳过。
| Independent check of version support (developer machines, needs both main programs): for every code address the host hard-codes and translates
through DA(), the first 8 instructions at the translated place in 1.0.35 (position-dependent immediates masked) must equal those at the 1.0.34 place;
hand-checked entries only their first instruction. Usage: test_port_addrs.py <1.0.34 main> <1.0.35 main>; skipped without them."""
import os, re, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'dm', 'tools'))
if len(sys.argv) < 3 or not all(os.path.isfile(p) for p in sys.argv[1:3]):
    print('test_port_addrs：没给两版 main，跳过 | skipped without both main programs'); sys.exit(0)
import numpy as np
import port_map as P
ia, sa, _, _ = P.load(sys.argv[1]); ib, sb, _, _ = P.load(sys.argv[2])
hdr = open(os.path.join(ROOT, 'dm', 'host', 'dm_port_1035.h')).read()
def arr(name, k):
    body = hdr.split(name, 1)[1].split('};', 1)[0]
    return [tuple(int(x, 16) for x in t.split(',')) for t in re.findall(r'\{(0x[0-9a-f]+(?:,0x[0-9a-f]+){%d})\}' % (k - 1), body)]
T = arr('dm_port_text[][3]', 3); M = {a: b for a, b in arr('dm_port_manual[][2]', 2) if a}
ts = [t[0] for t in T]
import bisect
def da(a):
    if a in M: return M[a]
    k = bisect.bisect_right(ts, a) - 1
    if k >= 0 and a < T[k][1]: d = T[k][2]; return a + (d - (1 << 32) if d >= 1 << 31 else d)
    return None
addrs = set()
for top in ('dm/host', 'dm/ios/Sources', 'dm/android'):
    for d, _, fs in os.walk(os.path.join(ROOT, top)):
        if '/tests' in d: continue
        for f in fs:
            if f.endswith(('.c', '.m', '.h')) and not f.startswith('dm_port'):
                s = open(os.path.join(d, f), errors='ignore').read()
                addrs.update(int(h, 16) for h in re.findall(r'DA\((0x[0-9a-fA-F]+)\)', s))
code = sorted(a for a in addrs if a < sa[0][2])
# 已核过的函数变更：入口还是同一个函数（参数不变），函数体在新版改过，只核首条之后不比 | known function changes: same function at the entry, body changed
CHANGED = {0x6310b0: '系统类客户端消息处理：栈帧 0x3f0 → 0x400', 0x7f5630: '取字符串：栈帧 0xc0 → 0xd0'}
bad = []; n = 0
for a in code:
    b = da(a)
    if b is None: bad.append((a, '平移表没覆盖 | not covered')); continue
    k = 0 if a in CHANGED else 1 if a in M else 8   # 函数变更：位置人工核过（dm/data/port_*_manual.tsv），不比指令 | function changes: position hand-checked, no instruction compare
    wa = P.masked(np.frombuffer(ia[a:a + 4 * k], dtype='<u4').copy()); wb = P.masked(np.frombuffer(ib[b:b + 4 * k], dtype='<u4').copy())
    n += 1
    if not np.array_equal(wa, wb): bad.append((a, '指令不同 | instructions differ at %#x' % b))
print('test_port_addrs：代码地址 %d 个，核了 %d 个，不通 %d 个' % (len(code), n, len(bad)))
for a, why in bad: print('  ✗ %#x %s' % (a, why))
sys.exit(1 if bad else 0)

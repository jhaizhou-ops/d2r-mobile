#!/usr/bin/env python3
"""已适配的游戏版本与地址换算（改写器 patch_nso.py 与结构核对 structck.py 共用；宿主侧是 dm/host/dm_port.c）。
规则和宿主里写死的地址都按 1.0.34 登记；别的已适配版本经平移表（dm/host/dm_port_<版本>.h，port_map.py 生成）换到新版的同一处。
| Supported game versions and address translation (shared by patch_nso.py and structck.py; the host side is dm/host/dm_port.c).
Rules and host addresses are registered at 1.0.34; other supported versions go through the map (dm/host/dm_port_<version>.h, made by port_map.py)."""
import os, re, bisect
RULE_BUILD = 'db0507f36b84200ac05f75d76ed5026f'                     # 1.0.34.0 的 main 构建号 | build id of 1.0.34.0 main
PORTS = {'721f42ea94fe5f6f1af00ba3836032a8': (35, '1.0.35.0', 'dm_port_1035.h')}
OLD_TEXT_END, OLD_IMG_END = 0x1b786a0, 0x2125bf0 + 0x10ee410       # 1.0.34 的代码段末、映像末（含 bss） | 1.0.34 code end, image end (with bss)

def game_rev(build_id):
    """34 = 规则所在版本；35… = 已适配；0 = 不支持 | 34 = the rule build; 35... = supported; 0 = unsupported"""
    return 34 if build_id == RULE_BUILD else PORTS[build_id][0] if build_id in PORTS else 0

def translator(build_id):
    """返回 A(a)：1.0.34 的 main 偏移 → 该版本的同一处；平移表没覆盖时返回 None。规则版本原样返回。
    | returns A(a): 1.0.34 main offset -> the same place in that build; None when the map does not cover it. Identity for the rule build."""
    if build_id not in PORTS: return lambda a: a
    hdr = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'host', PORTS[build_id][2])).read()
    def arr(name, k):
        body = hdr.split(name, 1)[1].split('};', 1)[0]
        return [tuple(int(x, 16) for x in t.split(',')) for t in re.findall(r'\{(0x[0-9a-f]+(?:,0x[0-9a-f]+){%d})\}' % (k - 1), body)]
    pt, pd, pm = arr('dm_port_text[][3]', 3), arr('dm_port_data[][3]', 3), dict(x for x in arr('dm_port_manual[][2]', 2) if x[0])
    pts, pds = [x[0] for x in pt], [x[0] for x in pd]
    sx = lambda x: x - (1 << 32) if x >= 1 << 31 else x
    def A(a):
        if a in pm: return pm[a]
        if a >= OLD_IMG_END: return a                                 # 补丁区（改写自己加的） | the patch area (added by the rewrite)
        t, ts, between = (pt, pts, False) if a < OLD_TEXT_END else (pd, pds, True)
        k = bisect.bisect_right(ts, a) - 1
        if k >= 0 and a < t[k][1]: return a + sx(t[k][2])
        if between and 0 <= k < len(t) - 1 and t[k][2] == t[k + 1][2]: return a + sx(t[k][2])   # 数据段：同平移量两段之间的空隙也认 | data: a gap between two runs with the same shift counts
        return None
    return A

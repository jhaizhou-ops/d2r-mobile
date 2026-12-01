#include "romfs_validate.h"
#include "dm_i18n.h"
#include <dirent.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

static int count_files(const char *root) {
    DIR *d = opendir(root); if (!d) return -1;
    int n = 0; struct dirent *e;
    while ((e = readdir(d))) {
        if (!strcmp(e->d_name, ".") || !strcmp(e->d_name, "..")) continue;
        char p[4096]; snprintf(p, sizeof p, "%s/%s", root, e->d_name);
        struct stat st; if (stat(p, &st)) { closedir(d); return -1; }
        n += S_ISDIR(st.st_mode) ? count_files(p) : 1;
        if (n < 0) { closedir(d); return -1; }
    }
    closedir(d); return n;
}

#define NEED_N DM_ROMFS_NEED_N
// 第 i 个必需文件此刻的状态：0 齐了，1 没有，2 字节数不对（have / want 写出现有与应有），3 区段表不对。dir = 直接放着档案文件的那个目录
// Current state of the i-th required file: 0 complete, 1 missing, 2 wrong byte count (have / want receive the actual and expected sizes), 3 wrong extent
// table. dir = the directory that directly contains the archive files
static int need_state(const char *dir, size_t i, long long *have, long long *want) {
    char p[4096]; snprintf(p, sizeof p, "%s/%s", dir, dm_romfs_need[i]); struct stat st; *have = 0; *want = dm_romfs_size[i];
    if (stat(p, &st) || !S_ISREG(st.st_mode)) return 1;
    char hp[4200]; snprintf(hp, sizeof hp, "%s.holes", p); FILE *hf = fopen(hp, "r");
    if (hf) { long long lsz = -1, o, l; if (fscanf(hf, "size %lld", &lsz) != 1 || lsz != dm_romfs_size[i]) { fclose(hf); return 3; }
        while (fscanf(hf, "%lld %lld", &o, &l) == 2) *want -= l; fclose(hf); }
    *have = (long long)st.st_size; return *have == *want ? 0 : 2;
}
static void human(long long b, char *o, size_t n) { if (b < 1000000) snprintf(o, n, dm_ui("dmRvBytes"), b); else if (b < 1000000000) snprintf(o, n, "%.0f MB", b / 1048576.0); else snprintf(o, n, "%.2f GB", b / 1073741824.0); }
// 给玩家看的完整清单（资源界面用）：已有几个 / 共几个，缺的、没拷完的逐个列出（带应有大小），不是只报第一个。返回缺 / 不全的个数
// The full list shown to the player (for the resources screen): how many present / how many in total, with each missing or incompletely copied file listed one by one (with its expected size), not just the first one. Returns the number missing / incomplete
int dm_romfs_report(const char *dir, char *out, size_t out_n) {
    int bad = 0, ok = 0; char miss[1200] = "", part[800] = ""; long long have, want;
    for (size_t i = 0; i < NEED_N; i++) { int st = need_state(dir, i, &have, &want); char a[40], b[40]; human(want, a, sizeof a); human(have, b, sizeof b);
        if (!st) { ok++; continue; } bad++;
        if (st == 1) { if (strlen(miss) < sizeof miss - 80) snprintf(miss + strlen(miss), sizeof miss - strlen(miss), dm_ui("dmRvItem"), *miss ? dm_ui("dmRvSep") : "", dm_romfs_need[i], a); }
        else if (strlen(part) < sizeof part - 100) snprintf(part + strlen(part), sizeof part - strlen(part), dm_ui("dmRvItem2"), *part ? dm_ui("dmRvSep") : "", dm_romfs_need[i], st == 3 ? dm_ui("dmRvHolesBad") : b, a); }
    if (!bad) { snprintf(out, out_n, dm_ui("dmRvAllOk"), ok); return 0; }
    snprintf(out, out_n, dm_ui("dmRvReport"), ok, (int)NEED_N, *miss ? dm_ui("dmRvMissing") : "", miss, *miss ? dm_ui("dmRvPeriod") : "", *part ? dm_ui("dmRvPartial") : "", part, *part ? dm_ui("dmRvPeriod") : "");
    return bad;
}
int dm_romfs_validate(const char *dir, char *why, size_t why_n) {
    for (size_t i = 0; i < NEED_N; i++) { long long have, want; int st = need_state(dir, i, &have, &want);
        if (st == 1) { snprintf(why, why_n, dm_ui("dmRvNoFile"), dm_romfs_need[i]); return 0; }
        if (st == 3) { snprintf(why, why_n, dm_ui("dmRvHoles"), dm_romfs_need[i]); return 0; }
        if (st == 2) { snprintf(why, why_n, dm_ui("dmRvShort"), dm_romfs_need[i], have, want); return 0; }
    }
    snprintf(why, why_n, "档案 %d 个齐、字节数对；目录里共 %d 个文件", (int)NEED_N, count_files(dir));   // 通过时 why 供启动日志记一行 | On success, why gives the startup log one line to record
    return 1;
}

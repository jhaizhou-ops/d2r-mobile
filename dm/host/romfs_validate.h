#ifndef DM_ROMFS_VALIDATE_H
#define DM_ROMFS_VALIDATE_H
#include <stddef.h>
int dm_romfs_validate(const char *dir, char *why, size_t why_n);   // dir = 直接放着档案文件（NN-XXXXXXXX.data）的那个目录；只核档案文件在不在、字节数对不对 | dir = the directory that directly contains the archive files (NN-XXXXXXXX.data); only checks whether the archive files exist and whether their byte counts are right
int dm_romfs_report(const char *dir, char *out, size_t out_n);   // 给玩家看的完整清单：已有几个 / 共几个、缺哪些（带应有大小）、哪些没拷完；返回缺 / 不全的个数 | The full list shown to the player: how many present / how many in total, which are missing (with expected size), which are incompletely copied; returns the number missing / incomplete
// 两张表放在头文件里：这里的核对和手机上做导入包时的文件清单（dump_reader.c）共用一份
// Both tables live in the header: the check here and the file list for building the import pack on the phone (dump_reader.c) share one copy
// （unused：iOS / tvOS 的 main.m 也包含这个头但不用这两张表，免得报未使用）
// (unused: the iOS / tvOS main.m include this header too without using the tables, so no unused-variable warning)
// 基底资源要核的只有档案文件（起产品 RomFS 只带简中：06–16 共 11 种语言的配音档案已删；开发机推的完整一份照样通过）。
// 配置文件（.build.config）不在这里：游戏读的是 App 里覆盖层自带的那份（出包时生成、缺了出包失败，见 ios/run.sh），基底里有没有、对不对都不影响；
// 密钥（build_key.txt）与各张清单（*.psv）是提取工具的产物，游戏不读。它们在任何一条路上都不是进不了游戏的原因，也不出现在给玩家的话里。
// Only the archive files of the base resources need checking (the product RomFS now ships Simplified Chinese only: the voice archives of the 11
// languages 06 to 16 have been removed; a full copy pushed from a development machine still passes).
// The config file (.build.config) is not checked here: the game reads the copy bundled in the App's overlay (generated at packaging time, packaging
// fails if it is missing, see ios/run.sh), so whether the base has one, or a correct one, makes no difference;
// the key (build_key.txt) and the manifests (*.psv) are products of the extraction tool and the game does not read them. On no path are they the reason
// the game cannot be entered, and they never appear in messages shown to the player.
__attribute__((unused)) static const char *const dm_romfs_need[] = {
    "00-00000001.data", "00-00000002.data", "00-00000003.data", "00-00000004.data", "00-00000005.data", "00-00000006.data",
    "01-00000001.data", "01-00000002.data", "02-00000001.data", "02-00000002.data", "03-00000001.data", "03-00000002.data",
    "04-00000001.data", "04-00000002.data", "05-00000001.data", "05-00000002.data", "17-00000001.data", "17-00000002.data"};
// 字节数也核：玩家从「文件」拖进来可能只拷了一半。本构建各文件的原始字节数固定（也就认出了是不是这个版本的资源）；带「.holes」区段表的剔零档案
// （hle_fs.c）= 原始字节数减去表里各零段长度，表首行的 size 须等于原始字节数。
// Byte counts are checked too: a player dragging files in from the Files app may have copied only half. The original byte count of each file is fixed
// for this build (which also tells whether the resources are of this version); for a zero-stripped archive with a ".holes" extent table
// (hle_fs.c), size = original byte count minus the lengths of the zero-filled ranges in the table, and the size on the table's first line must equal the
// original byte count.
__attribute__((unused)) static const long long dm_romfs_size[] = {
    1073741824, 1073741821, 1026342790, 3664822, 391990840, 3794407,
    344377972, 37189352, 368762692, 23206186, 251620752, 55071917,
    118831405, 8915855, 478931036, 92048235, 204495617, 4496514};
#define DM_ROMFS_NEED_N (sizeof dm_romfs_need / sizeof *dm_romfs_need)
#endif

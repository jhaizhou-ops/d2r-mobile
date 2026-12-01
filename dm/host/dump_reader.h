// 手机上读玩家自己的 .nsp（#310，实现见 dump_reader.c）。用法：
//   1. 界面每选一个文件调 pb_probe 认它是什么（prod.keys / 本体 / 更新 / 追加内容 / 别的包）；
//   2. 三样齐了调 pb_open(本体 fd, 更新 fd, 密钥文件内容, pb_contract_game()) 打开；
//   3. 按清单的单元逐个 pb_extract（exefs、meta、每个资源档案各一个单元，便于进度与断点）；
//   4. 别的线程可随时 pb_cancel，最后 pb_close。
// 移植自 @N1v0k 的 D2R-Rakanishu（MIT）。
// Reading the player's own .nsp files on the phone (#310, implemented in dump_reader.c). Usage:
//   1. the UI calls pb_probe for every file the player picks, to tell what it is (prod.keys / base / update / add-on / another package);
//   2. once all three are there, pb_open(base fd, update fd, key file contents, pb_contract_game()) opens them;
//   3. pb_extract runs once per unit of the list (exefs, meta and one unit per resource archive, for progress and resuming);
//   4. another thread may call pb_cancel at any time; pb_close at the end.
// Ported from @N1v0k's D2R-Rakanishu (MIT).
#ifndef DM_DUMP_READER_H
#define DM_DUMP_READER_H
#include <stddef.h>
#include <stdint.h>

// 出错时：id = 类别（界面按它挑提示语），detail = 一句细节（多半是文件名或密钥名，给日志看）
// On error: id = the category (the UI picks its message by it), detail = a short detail (usually a file or key name, for the log)
typedef struct {
    char id[16];
    char detail[96];
} pb_error;

enum { PB_TARGET_EXEFS = 0, PB_TARGET_DATA = 1 };

// 清单上的一个文件：所属单元、写到 ExeFS 还是 data、文件名、字节数、SHA-256（小写十六进制）
// One file of the list: its unit, whether it goes to ExeFS or data, the file name, the byte count and the SHA-256 (lowercase hex)
typedef struct {
    const char *unit;
    int target;
    const char *name;
    uint64_t size;
    const char *sha256;
} pb_file;

// 清单：标题 ID 与文件表；owned_* 只在 pb_contract_parse 读文本时分配
// The list: the title ID and the file table; owned_* are only allocated when pb_contract_parse reads a text list
typedef struct {
    uint64_t title;
    size_t n;
    const pb_file *files;
    pb_file *owned_files;
    char *owned_text;
} pb_contract;

// 本版（Switch 3.3.94012）的清单：程序 3 个、元数据 6 个、资源档案 18 个
// This version's list (Switch 3.3.94012): 3 program files, 6 metadata files and 18 resource archives
const pb_contract *pb_contract_game(void);

int pb_contract_parse(const char *text, size_t len, pb_contract *c, pb_error *e);
void pb_contract_free(pb_contract *c);

enum { PB_KIND_KEYS = 0, PB_KIND_PACKAGE = 1, PB_KIND_BASE = 2, PB_KIND_UPDATE = 3, PB_KIND_ADDON = 4 };

// 认一个文件。fd 只读、length = 文件字节数；keys 为空时只能认出 prod.keys 与「是个包」，给了密钥才分本体 / 更新 / 追加内容。
// identity 写 64 位十六进制的指纹（包头与长度的 SHA-256），同一文件再选一次可认出来。返回 0 成功
// Identify one file. fd is read-only and length = the file's byte count; without keys only prod.keys and "a package" can be told, and with keys
// base / update / add-on are told apart. identity receives a 64-digit hex fingerprint (SHA-256 of the package header and length), so the same file
// is recognised when picked again. Returns 0 on success
int pb_probe(int fd, uint64_t length, const uint8_t *keys, size_t keys_len, const pb_contract *c, int *kind, char identity[65], pb_error *e);

typedef struct pb_reader pb_reader;

// 打开本体与更新（两个 fd 也可以是同一个合并的包）；keys = prod.keys 的内容，解析出的那份在函数返回前清零（调用方自己的缓冲由调用方清）。
// 失败返回 NULL，原因在 e
// Open the base and the update (both fds may be the same merged package); keys = the contents of prod.keys. The parsed copy is wiped before the
// function returns (the caller wipes its own buffer). Returns NULL on failure, with the reason in e
pb_reader *pb_open(int base_fd, int update_fd, const uint8_t *keys, size_t keys_len, const pb_contract *c, pb_error *e);

// 进度回调：unit_bytes = 本单元已写字节数（约每 1 MB 一次），file = 正在写的文件名
// Progress callback: unit_bytes = bytes written so far in this unit (about every 1 MB), file = the name of the file being written
typedef void (*pb_progress)(void *ctx, uint64_t unit_bytes, const char *file);

// 写出一个单元的所有文件；每个文件先写「名字.part」，字节数与 SHA-256 都对上才改名。返回 0 成功
// Write out every file of one unit; each file is written to "name.part" first and renamed only when its byte count and SHA-256 match.
// Returns 0 on success
int pb_extract(pb_reader *r, const char *unit, const char *exefs_dir, const char *data_dir, pb_progress cb, void *ctx, pb_error *e);

// 让正在进行的 pb_extract 尽快以 PB-CANCEL 返回（任意线程可调）
// Make a running pb_extract return PB-CANCEL as soon as possible (callable from any thread)
void pb_cancel(pb_reader *r);

void pb_close(pb_reader *r);

#endif

// 手机上做导入包用的加解密小库（#310）：AES-128（单块、CTR、XTS 解密）与 SHA-256，可移植 C 实现；ARMv8 有 AES / SHA2 指令时
// （运行时按 HWCAP 判断）CTR 与 SHA-256 走硬件（rd_crypto_arm.c）。dump_reader.c 用它解玩家自己的 .nsp。
// 移植自 @N1v0k 的 D2R-Rakanishu（MIT，同意我们取用）。
// A small crypto library for building the import pack on the phone (#310): AES-128 (single block, CTR, XTS decryption) and SHA-256 in portable C;
// when ARMv8 has the AES / SHA2 instructions (checked at run time from HWCAP), CTR and SHA-256 use them (rd_crypto_arm.c). dump_reader.c uses it
// to read the player's own .nsp files. Ported from @N1v0k's D2R-Rakanishu (MIT, used with their consent).
#ifndef RD_CRYPTO_H
#define RD_CRYPTO_H

#include <stddef.h>
#include <stdint.h>

// 展开好的 AES-128 轮密钥：rk 是 11 轮 × 16 字节（硬件指令直接用），ek 是同一份按大端 32 位字排的（可移植加密用）
// An expanded AES-128 key schedule: rk holds 11 rounds x 16 bytes (used directly by the hardware instructions), ek the same schedule as big-endian
// 32-bit words (used by the portable encryption)
typedef struct {
    uint8_t rk[176];
    uint32_t ek[44];
} rd_aes128;

typedef struct {
    uint32_t h[8];
    uint64_t total;
    uint8_t buf[64];
    size_t used;
} rd_sha256_ctx;

// 第一次调用时选实现并跑自检（rd_crypto_selftest），之后直接返回结果：0 = 可用。dump_reader 每个入口都先问它
// On the first call, picks the implementation and runs the self test (rd_crypto_selftest), then returns the cached result: 0 = usable.
// Every dump_reader entry point asks it first
int rd_crypto_ready(void);
// 当前实现的名字（日志用）：armv8-aes+sha2 / portable 等
// Name of the implementation in use (for logs): armv8-aes+sha2, portable, and so on
const char *rd_crypto_impl(void);

// force_portable = 1 时不用硬件指令（单测拿两条路对照）
// force_portable = 1 turns the hardware instructions off (the unit test compares both paths)
void rd_crypto_init(int force_portable);
// 已知答案自检（FIPS-197、SP 800-38A CTR、SHA-256 两条），外加硬件与可移植两条路逐字节对照；返回失败条数
// Known-answer self test (FIPS-197, SP 800-38A CTR, two SHA-256 vectors), plus a byte-for-byte comparison of the hardware and portable paths;
// returns the number of failures
int rd_crypto_selftest(void);

void rd_aes128_setkey(rd_aes128 *k, const uint8_t key[16]);
void rd_aes128_encrypt_block(const rd_aes128 *k, const uint8_t in[16], uint8_t out[16]);
void rd_aes128_decrypt_block(const rd_aes128 *k, const uint8_t in[16], uint8_t out[16]);

// CTR 模式原地加 / 解密：计数器 = 高 8 字节 ctr_hi（按字节序原样）+ 低 8 字节大端块号，从 block_index 起，每 16 字节加一；len 不必是 16 的倍数
// In-place CTR encryption / decryption: counter = the 8 high bytes ctr_hi (as given) + the low 8 bytes as a big-endian block number, starting at
// block_index and incremented every 16 bytes; len need not be a multiple of 16
void rd_aes128_ctr(const rd_aes128 *k, const uint8_t ctr_hi[8], uint64_t block_index,
                   uint8_t *data, size_t len);

// XTS 原地解密一个扇区（unit = 扇区号，大端写进调整值的低 8 字节，Nintendo 的 NCA 头就是这么排的）；unit_size 按 16 字节一块
// In-place XTS decryption of one sector (unit = the sector number, written big-endian into the low 8 bytes of the tweak, which is how Nintendo's
// NCA header is laid out); unit_size is processed 16 bytes at a time
void rd_aes128_xts_decrypt(const rd_aes128 *kdata, const rd_aes128 *ktweak, uint64_t unit,
                           uint8_t *data, size_t unit_size);

void rd_sha256_init(rd_sha256_ctx *s);
void rd_sha256_update(rd_sha256_ctx *s, const void *data, size_t len);
void rd_sha256_final(rd_sha256_ctx *s, uint8_t out[32]);
void rd_sha256(const void *data, size_t len, uint8_t out[32]);

// 清零（volatile 写，编译器不会省掉）：密钥、标题密钥、解出的块用完都清
// Zero memory with volatile writes the compiler cannot drop: keys, title keys and decrypted blocks are wiped after use
void rd_wipe(void *p, size_t n);

// ARMv8 硬件路径（rd_crypto_arm.c，只在 aarch64 上编进来）
// The ARMv8 hardware paths (rd_crypto_arm.c, only compiled in on aarch64)
void rd_arm_ctr(const uint8_t rk[176], const uint8_t ctr_hi[8], uint64_t idx, uint8_t *d, size_t nblk);
void rd_arm_sha256_blocks(uint32_t h[8], const uint8_t *p, size_t nblk);

#endif

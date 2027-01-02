#!/bin/bash
# 为 Android arm64（API 31）构建只含 Matroska/WebM、VP8 与 NV12 输出所需模块的 FFmpeg 7.1.1 静态库。
# 与 ios/tools/build_ffmpeg_ios.sh 同版本、同最小模块。可在 Linux/WSL 上运行；默认面向本机
# WSL + Windows Android NDK 的 sysroot（用 WSL 自带 clang/lld/ar，链接时把 NDK 的 aarch64
# builtins 作为 libgcc.a 提供）。需要别的 NDK 路径时设 ANDROID_NDK_ROOT。
# 用法：dm/android/tools/build_ffmpeg_android.sh [输出根目录]
# 之后用 CMake 配置 Android native 构建：
#   -DDM_MOVIE_FFMPEG=1 -DDM_MOVIE_FFMPEG_PREFIX=<输出根目录>/out
set -euo pipefail
ROOT=${1:-${DM_ROOT:-$HOME/dm-work}/build/cache/dm/ffmpeg-android}
NDK=${ANDROID_NDK_ROOT:-$HOME/Android/Sdk/ndk/27.2.12479018}
SYSROOT=${ANDROID_NDK_SYSROOT:-$(find "$NDK/toolchains/llvm/prebuilt" -maxdepth 2 -type d -name sysroot 2>/dev/null | head -1)}
MIN_API=31
VERSION=7.1.1
ARCHIVE=ffmpeg-$VERSION.tar.xz
SHA256=733984395e0dbbe5c046abda2dc49a5544e7e0e1e2366bba849222ae9e3a03b1
URL=https://ffmpeg.org/releases/$ARCHIVE
SRC=$ROOT/src/ffmpeg-$VERSION
OUT=$ROOT/out
mkdir -p "$ROOT/src" "$OUT"
if [ -f "$OUT/lib/libavcodec.a" ] && [ -f "$OUT/include/libavcodec/avcodec.h" ]; then
  echo "FFmpeg Android already built: $OUT"
  exit 0
fi
if [ ! -f "$ROOT/src/$ARCHIVE" ]; then
  curl -L --fail --retry 3 "$URL" -o "$ROOT/src/$ARCHIVE"
fi
echo "$SHA256  $ROOT/src/$ARCHIVE" | sha256sum -c -
if [ ! -f "$SRC/configure" ]; then
  tar -xf "$ROOT/src/$ARCHIVE" -C "$ROOT/src"
fi
# WSL 的系统 clang 没有 Android aarch64 builtins；NDK 自带这份，用它满足链接时的 -lgcc。
BUILTINS=$(find "$NDK/toolchains/llvm/prebuilt" -path '*lib/clang/*/lib/linux/libclang_rt.builtins-aarch64-android.a' 2>/dev/null | head -1 || true)
EXTRA_LD=""
if [ -n "$BUILTINS" ]; then
  mkdir -p "$ROOT/toolchain-libs"
  cp -f "$BUILTINS" "$ROOT/toolchain-libs/libgcc.a"
  EXTRA_LD="-L$ROOT/toolchain-libs"
fi
AR=$(command -v llvm-ar || command -v ar)
NM=$(command -v llvm-nm || command -v nm)
RANLIB=$(command -v llvm-ranlib || command -v ranlib)
STRIP=$(command -v llvm-strip || command -v strip)
cd "$SRC"
./configure \
  --prefix="$OUT" \
  --target-os=android \
  --arch=aarch64 \
  --enable-cross-compile \
  --cc=clang \
  --ld=clang \
  --ar="$AR" \
  --nm="$NM" \
  --ranlib="$RANLIB" \
  --strip="$STRIP" \
  --extra-cflags="--target=aarch64-linux-android$MIN_API --sysroot=$SYSROOT -fPIC" \
  --extra-ldflags="--target=aarch64-linux-android$MIN_API --sysroot=$SYSROOT $EXTRA_LD" \
  --disable-everything \
  --disable-programs \
  --disable-doc \
  --disable-avdevice \
  --disable-avfilter \
  --disable-postproc \
  --disable-swresample \
  --disable-network \
  --disable-autodetect \
  --disable-zlib \
  --disable-iconv \
  --disable-debug \
  --disable-shared \
  --enable-static \
  --enable-avformat \
  --enable-avcodec \
  --enable-avutil \
  --enable-swscale \
  --enable-demuxer=matroska \
  --enable-decoder=vp8 \
  --enable-parser=vp8 \
  --enable-pthreads
make -j"$(nproc)"
make install
for library in libavformat libavcodec libswscale libavutil; do
  [ -f "$OUT/lib/$library.a" ] || { echo "missing $OUT/lib/$library.a" >&2; exit 1; }
done
echo "FFmpeg Android built: $OUT"
echo "  cmake -DDM_MOVIE_FFMPEG=1 -DDM_MOVIE_FFMPEG_PREFIX=$OUT"

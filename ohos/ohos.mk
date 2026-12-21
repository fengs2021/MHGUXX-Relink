# The OHOS (HarmonyOS / OpenHarmony) build's settings (Makefile, PLATFORM=ohos; the HAP: ohos/hap.mk). docs/PORT-OHOS.md.
#
#   make PLATFORM=ohos                the native libraries for a real phone / tablet (arm64-v8a)
#   make PLATFORM=ohos ohos-hap       ...and the unsigned HAP (needs hvigor, see ohos/hap.mk)
#
# Each ABI builds its libraries into build-ohos/lib/<abi>/ (objects in obj-ohos/<abi>/), and the HAP
# (build-ohos/MHGUXX-Relink-unsigned.hap) holds:
#   libSDL3.so      SDL 3 (its OpenHarmony backend starts the game: ArkTS EntryAbility -> napi -> dlopen libmain.so)
#   libmain.so      the runtime (SDL_main), with shaderc and FFmpeg linked in
#   libmhgugame.so  the recompiled game code, linked against libmain.so for the runtime's functions
#
# Needs the OpenHarmony SDK's native part (a versioned layout <sdk>/native/{llvm,sysroot,build/cmake,build-tools/cmake}),
# e.g. the DevEco Studio SDK copied to <root>/<ver>/... or the command-line SDK. SDL needs 3.5.2+ (its OpenHarmony
# backend: merged upstream 2026-09; 3.4.x has none).
OHOS_SDK ?= $(firstword $(wildcard /root/ohos-hms/sdk-hms-*/26.0.0))
ifeq ($(OHOS_SDK),)
$(error no OpenHarmony SDK: set OHOS_SDK= to a versioned SDK root (it must contain native/llvm, native/sysroot))
endif
ABI       ?= arm64-v8a
TRIPLE    := aarch64-unknown-linux-ohos
LLVM      := $(OHOS_SDK)/native/llvm/bin
SYSROOT   := $(OHOS_SDK)/native/sysroot
API       := 26

# (-fPIC: everything here goes into shared libraries)
CC        := $(LLVM)/clang --target=$(TRIPLE) --sysroot=$(SYSROOT) -fPIC
CXX       := $(LLVM)/clang++ --target=$(TRIPLE) --sysroot=$(SYSROOT) -fPIC -std=c++17
# (the OHOS clang's default C++ standard is older than the desktop clangs' (gnu++14): std::clamp and friends vanish
# from libc++'s <algorithm>. The runtime's .cpp rules carry no -std of their own; rules that do (c++20 ryusrv, FSR)
# pass it after $(CXX) and win)
# (the sysroot's libc is musl: execinfo's backtrace is there, unwind.h is not (linux.c's unwinder stays Android's))
OSFLAGS   := -D__OHOS__=1 -D__MUSL__=1

# APP_ID: the HAP's bundle name must match it (ohos/hap/ AppScope/app.json5; signing binds it too)
APP_ID    ?= ccchimneyyy.mhgu.relink

EXE       := $(B)/lib/$(ABI)/libmain.so
GAMELIB   := $(B)/lib/$(ABI)/libmhgugame.so
UPDATER   :=
# (GENFLAGS is in GAMELIB_ID: libmain.so and libmhgugame.so change together)
GENFLAGS  := $(GENFLAGS) -fPIC
# The renderer's entry points are its own (runtime/nvn/vulkan/vk_globals.c): the system loader. A chosen custom GPU
# driver (adrenotools) is Android's only; OHOS uses the system loader and its Vulkan (VK_OHOS_surface via SDL).
VK_DEFS   := -DVK_NO_PROTOTYPES -include runtime/nvn/vulkan/vk_globals.h
IMGUI_VK  := -DVK_NO_PROTOTYPES
IMGUI_VK_INC := -include runtime/nvn/vulkan/vk_globals.h
# (the main Makefile already adds runtime/platform/$(PLATFORM).c = ohos.c; linux.c is the OS layer beneath it,
# exactly as Android composes linux.c + android.c)
RT_SRC    += runtime/platform/linux.c
# (the main Makefile's GLIBC_CHECK is desktop-Linux's; nothing to check against musl)

# SDL3 as a shared library (SDL's OpenHarmony backend is the napi module the ArkTS side imports); shaderc static, as
# on Linux/Android. Both with the SDK's CMake toolchain and its ninja.
CMAKE_BIN := $(OHOS_SDK)/native/build-tools/cmake/bin/cmake
NINJA_BIN := $(OHOS_SDK)/native/build-tools/cmake/bin/ninja
CMAKE_BUILD = cd $(1) && MAKEFLAGS= "$(CMAKE_BIN)" -S src -B build -G Ninja -DCMAKE_BUILD_TYPE=Release \
                  -DCMAKE_MAKE_PROGRAM="$(NINJA_BIN)" \
                  -DCMAKE_TOOLCHAIN_FILE="$(OHOS_SDK)/native/build/cmake/ohos.toolchain.cmake" \
                  -DOHOS_ARCH=$(ABI) -DOHOS_STL=c++_static -DCMAKE_POSITION_INDEPENDENT_CODE=ON $(2) > configure.log 2>&1 \
                  || { tail -20 configure.log; exit 1; }; \
              MAKEFLAGS= "$(CMAKE_BIN)" --build build --parallel $$(nproc) $(3) > build.log 2>&1 || { tail -30 build.log; exit 1; }
SDL3      := bundled
SDL3_CONF := -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF
SDL3_NEED :=
SDL_DEPS  := $(SDL3_DIR)/lib/libSDL3.so
SDL_LIBS  := -L$(SDL3_DIR)/lib -lSDL3
$(SDL3_DIR)/lib/libSDL3.so: $(SDL3_DIR)/.built ;
LIB_INC   := -I$(SDL3_DIR)/include -I$(SHADERC_DIR)/include -I$(ZSTD_DIR)/include
# (the ohos.toolchain passes --gcc-toolchain=, which the OHOS clang reports as an unused argument for the ohos
# triple, and shaderc builds with -Werror: silence that one warning for it)
SHADERC_CONF += -DCMAKE_C_FLAGS=-Wno-unused-command-line-argument -DCMAKE_CXX_FLAGS=-Wno-unused-command-line-argument

# FFmpeg cross-compiled with the SDK's clang (its configure runs here, its test programs aren't run). No assembly, as
# on Android: plain C decodes the game's 960x540 movies easily. OHOS is musl/Linux: --target-os=linux.
FFMPEG_CC    = $(LLVM)/clang
FFMPEG_CONF += --enable-cross-compile --target-os=linux --arch=aarch64 \
               --extra-cflags="--target=$(TRIPLE) --sysroot=$(SYSROOT)" --extra-ldflags="--target=$(TRIPLE) --sysroot=$(SYSROOT)" --cxx=$(LLVM)/clang++ \
               --ar=$(LLVM)/llvm-ar --nm=$(LLVM)/llvm-nm --ranlib=$(LLVM)/llvm-ranlib --strip=$(LLVM)/llvm-strip \
               --host-cc=clang --enable-pic --disable-asm

# libmain.so: SDL dlopens it and calls its SDL_main (SDL's OpenHarmony main, src/main/openharmony). (--exclude-libs:
# shaderc and FFmpeg stay inside, as on Linux; musl has no separate libstdc++ to link.)
LDFLAGS   := -shared -Wl,-soname,libmain.so -Wl,--no-undefined -Wl,--exclude-libs,ALL $(SDL_LIBS) $(AV_LIBS) $(SHADERC_LIBS) $(ZSTD_LIBS) \
             -ldl -lm -lz
GAMELIB_LDFLAGS := -shared -Wl,-soname,libmhgugame.so -Wl,--no-undefined -L$(B)/lib/$(ABI) -lmain

# the HAP (needs the libraries above; hvigor + JDK, see the header)
include ohos/hap.mk

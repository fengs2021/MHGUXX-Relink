# OHOS / HarmonyOS 移植（PLATFORM=ohos）

把 dshgo 项目沉淀的鸿蒙出包经验迁移到 MHGUXX-Relink：用 SDL 3.5.2 的官方 OpenHarmony 后端 +
版本化 OpenHarmony SDK 在 Linux 交叉编译，hvigor 出 unsigned HAP，后续走离线签名装机。
对应 Android 侧的 docs/research/android.md；本文件记录 OHOS 侧的等价事实与踩坑。

## 架构

```
ArkTS (EntryAbility: sdl.provideArkTSObjects)
  └─ libSDL3.so (SDL OpenHarmony 后端 = napi 模块 + XComponent 'SDL_XComponent' 驱动)
       └─ dlopen libmain.so → SDL_main → 游戏 runtime（linux.c + ohos.c 平台层）
            └─ dlopen libmhgugame.so（`make gen` 从玩家自己的 dump 重编译出的游戏代码）
```

- 渲染：Vulkan。surface 由 SDL 建（`SDL_Vulkan_CreateSurface` → `VK_OHOS_surface` + XComponent 的
  OHNativeWindow），device.c 不需要动；`VK_NO_PROTOTYPES` 路径与 Android 相同。
- 触摸：SDL 多点触控 → host_input 的 android_* 路由（守卫已扩成 `|| defined(__OHOS__)`）。
- 音频：SDL 的 ohaudio 后端（OH_Audio，HarmonyOS 版 AAudio）。
- 手柄：SDL 的 OpenHarmony joystick 后端（蓝牙/USB 手柄）。
- 文件：SDL 相对路径 = HAP rawfile（`pipelines.list`、`bonus/system` 由 ohos.c 解包到沙箱）；
  绝对路径 = 普通文件系统（应用沙箱 `files/MHGUXX-Relink/files/` 是工作目录：config.ini、
  存档、mods、log.txt 都在这）。游戏 dump 放 `data/` 或用 config.ini 的 `GameFolder=` 指路。

## 构建（Linux，无需 DevEco GUI）

```
# 1) 版本化 OpenHarmony SDK：<root>/<ver>/{ets,js,native,toolchains,previewer}
#    本机现成：/root/ohos-hms/sdk-hms-*/26.0.0（dshgo/legado 项目沉淀的同一份）
export OHOS_SDK=/root/ohos-hms/sdk-hms-4052b12129c566db2033/26.0.0

# 2) 原生库（SDL3 shared + shaderc/FFmpeg 静态链入 + runtime）
make PLATFORM=ohos -j$(nproc)            # → build-ohos/lib/arm64-v8a/{libSDL3,libmain}.so

# 3) 游戏代码（可选，需要自己的 Switch dump）
make gen GAME=<dump目录>                  # → generated/（arm64，跨平台重编译）
make PLATFORM=ohos -j$(nproc)            # → + libmhgugame.so

# 4) unsigned HAP（hvigor 借 legado-harmonyos 的 6.26.8，或 HVIGOR_JS= 指定）
make PLATFORM=ohos ohos-hap              # → build-ohos/MHGUXX-Relink-unsigned.hap
```

### 关键事实（踩过的坑，勿重复试）

1. SDL 3.4 线**没有** OpenHarmony 后端（2026-09-15 才合入 main）：ohos 平台锁 preview-3.5.2
   （Makefile 里 `SDL3_URL_TAG` 按 `preview-`/`release-` 切 tag；SHA256 已写死）。
2. OHOS sysroot 有 `execinfo.h`（musl backtrace）但**没有** `unwind.h`：linux.c 的崩溃栈在
   OHOS 走 execinfo 路径，android 的 `_Unwind_Backtrace` 只留在 `__ANDROID__`。
3. `android_game_folder`/`android_offer_import` 等符号是「移动端平台契约」而非 Android 专有：
   ohos.c 实现同一套名字（offer_import v1 返回 false），linux.c/main.c 的守卫扩成
   `defined(__ANDROID__) || defined(__OHOS__)`（ohos/guard-patches.py，幂等可重跑）。
4. runtime 文件行尾混杂 CRLF/LF：改守卫必须保字节（脚本里 `newline=""`），否则 diff 爆炸。
5. FFmpeg 交叉：OHOS 是 musl，`--target-os=linux`（不是 android），clang 要带
   `--sysroot=<SDK>/native/sysroot`；同样 `--disable-asm`（configure 检查汇编器不带 --target 会挂）。
6. hvigor 必须用 `OHOS_BASE_SDK_HOME` 且 `env -u DEVECO_SDK_HOME`（两个都设报 00303217）；
   compileSdkVersion/targetSdkVersion 必须 = SDK 实际版本（26.0.0）；runtimeOS=OpenHarmony
   （HarmonyOS 要华为登录的 SDK）。legado 项目的同一套验证过。
7. 打包不放 CMake：原生库由 Makefile 构建后拷进 `ohos/hap/entry/libs/arm64-v8a/`，hvigor 自动打进
   HAP；ArkTS 只留 SDL 模板的 EntryAbility/Index（XComponent id 必须是 `SDL_XComponent`、
   libraryname `libSDL3.so`——SDL 后端按这个握手）。
8. hvigor 借 legado 的 node_modules 直接 `node .../hvigor.js` 跑，工程内不装依赖（250MB 别往
   drvfs 拷）。

## 签名与装机（复用 dshgo 离线签名链路）

- unsigned HAP → `scripts/sign-offline.sh <unsigned.hap> [signed.hap]`（keystore/证书链/profile
  三件套公钥配对校验，见 workspace docs/hapsign-offline.md）。
- **新 bundleName = 必须重新生成 profile**：本应用包名 `ccchimneyyy.mhgu.relink`（不能复用
  dsh 的 `ccchimneyyy.dsh.go` profile，bundle 不匹配；装上去也是覆盖 DSH 本体）。
  需要华为云登录签发新的 debug profile：
  `tools/HapSigner-bin/HapSigner.exe --profile --bundle-name ccchimneyyy.mhgu.relink --out mhgu.p7b --udid <设备udid>`
  （ACL 需要再加什么权限，等真机验证后补记。）三份材料放 HoKit 目录后由 sign-offline.sh 校验使用。
- 装机：`tools/hdc-oh/hdc.exe install -r mhgu-signed.hap`（保留数据；设备 hdc 连接同 dshgo）。

## v1 已知未做（按需再补）

- 文件选择器导入（android 的 SAF ImportActivity 等价物）：需要 ArkTS FilePicker + napi 回传路径，
  v1 用 hdc/共享目录 + GameFolder 代替。
- 自定义 GPU 驱动（adrenotools 是 Android 专有）：OHOS 用系统 loader。
- 电池温度、消息框（SDL OHOS 后端 ShowMessageBox 还是 NULL）、崩溃日志分享。
- 第二屏（MHGU_DUAL_SCREEN）。
- 真机验证：首启动、shader 编译（VK_OHOS_surface + libvulkan）、触摸、音频、双人联机。

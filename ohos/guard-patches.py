#!/usr/bin/env python3
"""Extend the Android mobile guards to OHOS (__OHOS__), exact-string replacements.

Every pair must match exactly once (except *_ALL ones); a mismatch aborts with
the file, so a repo rebase that moved the text can't silently produce a wrong
build. The OHOS contract = the android_* platform hooks in
runtime/platform/android.c implemented by runtime/platform/ohos.c.
"""
import sys

P: list[tuple[str, str, str, bool]] = [
    # ---- runtime/platform/linux.c -------------------------------------------------
    ("runtime/platform/linux.c",
     "#ifdef __ANDROID__\nconst char *android_home(void);  // runtime/platform/android.c\n",
     "#if defined(__ANDROID__) || defined(__OHOS__)\nconst char *android_home(void);  // runtime/platform/android.c, OHOS: ohos.c (the same contract)\n",
     False),
    ("runtime/platform/linux.c",
     "void android_mark_crash(void);   // (the next start offers to share the log)\n// (bionic has execinfo's backtrace() only from Android 13 on: the unwinder's)\n#include <unwind.h>\n",
     "void android_mark_crash(void);   // (the next start offers to share the log)\n#endif\n#ifdef __ANDROID__\n// (bionic has execinfo's backtrace() only from Android 13 on: the unwinder's; OHOS's musl has execinfo)\n#include <unwind.h>\n",
     False),
    ("runtime/platform/linux.c",
     "#ifdef __ANDROID__\n    // Android: not the synchronous way unless asked for (MHGU_WRITE_WATCH=sync / sync-old): the mprotect tracking below\n",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n    // Android/OHOS: not the synchronous way unless asked for (MHGU_WRITE_WATCH=sync / sync-old): the mprotect tracking below\n",
     False),
    ("runtime/platform/linux.c",
     "#if defined(__ANDROID__) && defined(HAVE_UFFD_WP)",
     "#if (defined(__ANDROID__) || defined(__OHOS__)) && defined(HAVE_UFFD_WP)",
     False),
    ("runtime/platform/linux.c",
     "#ifndef __ANDROID__\n    ww_init();  // (Android: ww_start_late, in plat_init)\n    wt_decide();\n#endif",
     "#if !defined(__ANDROID__) && !defined(__OHOS__)\n    ww_init();  // (Android/OHOS: ww_start_late, in plat_init)\n    wt_decide();\n#endif",
     False),
    ("runtime/platform/linux.c",
     "#ifdef __ANDROID__\n    // Android starts apps with umask 077: folders made here (save, mods, cheats...) would be the app's alone, and\n",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n    // Android starts apps with umask 077: folders made here (save, mods, cheats...) would be the app's alone, and\n",
     False),
    ("runtime/platform/linux.c",
     "    const char *home = getenv(\"MHGU_HOME\");\n#ifdef __ANDROID__\n    if (!home || !*home) home = android_home();\n#endif",
     "    const char *home = getenv(\"MHGU_HOME\");\n#if defined(__ANDROID__) || defined(__OHOS__)\n    if (!home || !*home) home = android_home();\n#endif",
     False),
    ("runtime/platform/linux.c",
     "#ifdef __ANDROID__\n    android_unpack_assets();  // (pipelines.list and bonus/system, which a PC release has beside the exe)\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n    android_unpack_assets();  // (pipelines.list and bonus/system, which a PC release has beside the exe)\n#endif",
     False),
    ("runtime/platform/linux.c",
     "bool plat_user_dir(char *buf, size_t size) {\n#ifdef __ANDROID__\n    snprintf(buf, size, \"%s\", android_home());  // (one folder for everything: the app's own)\n    return true;\n#endif",
     "bool plat_user_dir(char *buf, size_t size) {\n#if defined(__ANDROID__) || defined(__OHOS__)\n    snprintf(buf, size, \"%s\", android_home());  // (one folder for everything: the app's own)\n    return true;\n#endif",
     False),
    ("runtime/platform/linux.c",
     "    rt_log(\"\\n*** %s\\n\", msg);\n#ifdef __ANDROID__\n    android_error_box(msg);\n    return;\n#endif",
     "    rt_log(\"\\n*** %s\\n\", msg);\n#if defined(__ANDROID__) || defined(__OHOS__)\n    android_error_box(msg);\n    return;\n#endif",
     False),
    ("runtime/platform/linux.c",
     "#ifndef __ANDROID__\ntypedef struct {  // (Xlib's XErrorEvent)\n",
     "#if !defined(__ANDROID__) && !defined(__OHOS__)\ntypedef struct {  // (Xlib's XErrorEvent)\n",
     False),
    ("runtime/platform/linux.c",
     "void plat_x11_display(void *display) {\n#ifndef __ANDROID__\n",
     "void plat_x11_display(void *display) {\n#if !defined(__ANDROID__) && !defined(__OHOS__)\n",
     False),
    ("runtime/platform/linux.c",
     "void plat_fatal_notice(void) {\n#ifdef __ANDROID__\n    android_mark_crash();\n#endif",
     "void plat_fatal_notice(void) {\n#if defined(__ANDROID__) || defined(__OHOS__)\n    android_mark_crash();\n#endif",
     False),
    ("runtime/platform/linux.c",
     "#ifndef __ANDROID__\n    // In the loader while it opens the game code: a page of the file it couldn't read (cut short after the check in\n",
     "#if !defined(__ANDROID__) && !defined(__OHOS__)\n    // In the loader while it opens the game code: a page of the file it couldn't read (cut short after the check in\n",
     False),

    # ---- runtime/main.c -------------------------------------------------------------
    ("runtime/main.c",
     "#ifdef __ANDROID__\n#include <SDL3/SDL_main.h>  // (main becomes SDL_main, which SDL's Java activity calls in libmain.so)\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n#include <SDL3/SDL_main.h>  // (main becomes SDL_main: SDL's Java activity calls it in libmain.so, OHOS: SDL dlopens libmain.so)\n#endif",
     False),
    ("runtime/main.c",
     "#ifdef __ANDROID__\n#define DATA_FOLDER \"Android/data/io.github.morerokk.mhguxxrelink/files/data on this device\"\n#define DATA_SUB(s) \"data/\" s\n#else",
     "#ifdef __OHOS__\n#define DATA_FOLDER \"the app's data/ folder (GameFolder in config.ini can point elsewhere)\"\n#define DATA_SUB(s) \"data/\" s\n#elif defined(__ANDROID__)\n#define DATA_FOLDER \"Android/data/io.github.morerokk.mhguxxrelink/files/data on this device\"\n#define DATA_SUB(s) \"data/\" s\n#else",
     False),
    ("runtime/main.c",
     "#ifdef __ANDROID__\nbool android_offer_import(const char *msg, char *data, size_t size);  // (runtime/platform/android.c)\nvoid android_game_folder(char *out, size_t size);\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\nbool android_offer_import(const char *msg, char *data, size_t size);  // (runtime/platform/android.c, ohos.c)\nvoid android_game_folder(char *out, size_t size);\n#endif",
     False),
    ("runtime/main.c",
     "#ifdef __ANDROID__\n        android_game_folder(data, sizeof data);  // ([Android] GameFolder: the game files on a USB drive, an SD card...)\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n        android_game_folder(data, sizeof data);  // ([Android] GameFolder: the game files on a USB drive, an SD card...)\n#endif",
     False),
    ("runtime/main.c",
     "#ifdef __ANDROID__\n            if (android_offer_import(msg, data, sizeof data)) continue;  // (from a folder the player picked: check again)\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n            if (android_offer_import(msg, data, sizeof data)) continue;  // (from a folder the player picked: check again)\n#endif",
     False),
    ("runtime/main.c",
     "#ifndef __ANDROID__\n        engine_modules_make_dir();\n#endif",
     "#if !defined(__ANDROID__) && !defined(__OHOS__)\n        engine_modules_make_dir();\n#endif",
     False),
    ("runtime/main.c",
     "#if !defined(__ANDROID__) && !defined(MHGU_NULL_BACKEND)\n        backend_init();\n#endif",
     "#if !defined(__ANDROID__) && !defined(__OHOS__) && !defined(MHGU_NULL_BACKEND)\n        backend_init();\n#endif",
     False),
    ("runtime/main.c",
     "#ifndef __ANDROID__\n    engine_modules_init(MHGU_VERSION);  // (the ones engine_modules/enabled.txt lists: runtime/engine_module.c)\n#endif",
     "#if !defined(__ANDROID__) && !defined(__OHOS__)\n    engine_modules_init(MHGU_VERSION);  // (the ones engine_modules/enabled.txt lists: runtime/engine_module.c)\n#endif",
     False),

    # ---- runtime/cpu.h --------------------------------------------------------------
    ("runtime/cpu.h",
     "#ifdef __ANDROID__\n#define GUEST_BASE 0x1000000000ull",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n#define GUEST_BASE 0x1000000000ull",
     False),

    # ---- runtime/gamelib.c / gamelib.h ----------------------------------------------
    ("runtime/gamelib.c",
     "#ifdef __ANDROID__\n        snprintf(path, sizeof path, \"%s\", GAMELIB_NAME);  // (by name: the app's own libraries are on its linker's path)\n#else",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n        snprintf(path, sizeof path, \"%s\", GAMELIB_NAME);  // (by name: the app's own libraries are on its linker's path)\n#else",
     False),
    ("runtime/gamelib.c",
     "#ifndef __ANDROID__  // (Android: in the APK, which the system checked when it installed it)\n    check_file(path);\n#endif",
     "#if !defined(__ANDROID__) && !defined(__OHOS__)  // (Android/OHOS: inside the APK/HAP, checked when it was installed)\n    check_file(path);\n#endif",
     False),
    ("runtime/gamelib.h",
     "#elif defined(__ANDROID__)\n#define GAMELIB_NAME \"libmhgugame.so\"  // (in the APK's lib/<abi>/, which only takes lib*.so)",
     "#elif defined(__ANDROID__) || defined(__OHOS__)\n#define GAMELIB_NAME \"libmhgugame.so\"  // (in the APK's/HAP's libs/<abi>/, which only takes lib*.so)",
     False),

    # ---- runtime/config.c / config_store.c ------------------------------------------
    ("runtime/config.c",
     "#ifdef __ANDROID__\n#define BOLD_TEXT_DEFAULT 1\n",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n#define BOLD_TEXT_DEFAULT 1\n",
     False),
    ("runtime/config.c",
     "#ifdef __ANDROID__\n#define HDR_SCENE_DEFAULT 0\n",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n#define HDR_SCENE_DEFAULT 0\n",
     False),
    ("runtime/config.c",
     "#ifdef __ANDROID__\n#define TOUCH_ENABLE_DEFAULT 1\n",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n#define TOUCH_ENABLE_DEFAULT 1\n",
     False),
    ("runtime/config.c",
     "#ifdef __ANDROID__\n// [HDR] UnclampedScene's default became Off on Android (HDR_SCENE_DEFAULT).",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n// [HDR] UnclampedScene's default became Off on Android/OHOS (HDR_SCENE_DEFAULT).",
     False),
    ("runtime/config.c",
     "#ifdef __ANDROID__\n    migrate_hdr_scene(path);\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n    migrate_hdr_scene(path);\n#endif",
     True),
    ("runtime/config_store.c",
     "#ifdef __ANDROID__\nstatic SDL_AtomicInt live_hdr_scene = {0}, live_hdr_analysis;  // (config.c HDR_SCENE_DEFAULT)\n#else",
     "#if defined(__ANDROID__) || defined(__OHOS__)\nstatic SDL_AtomicInt live_hdr_scene = {0}, live_hdr_analysis;  // (config.c HDR_SCENE_DEFAULT)\n#else",
     False),

    # ---- runtime/host_input.c -------------------------------------------------------
    ("runtime/host_input.c",
     "#ifdef __ANDROID__\n// Touch on Android (runtime/touch.h, runtime/ui.c: SDL's touch -> mouse synthesis is off there): we route the finger\n",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n// Touch on Android/OHOS (runtime/touch.h, runtime/ui.c: SDL's touch -> mouse synthesis is off there): we route the finger\n",
     False),
    ("runtime/host_input.c",
     "#ifdef __ANDROID__\n    if (android_touch_event(e)) return;\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n    if (android_touch_event(e)) return;\n#endif",
     False),
    ("runtime/host_input.c",
     "#ifdef __ANDROID__\n        touch_route_reset();\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n        touch_route_reset();\n#endif",
     True),

    # ---- runtime/net/ldn.c ----------------------------------------------------------
    ("runtime/net/ldn.c",
     "#ifdef __ANDROID__\n    if (!n) k = \"public-phone\", n = strlen(k);\n#endif",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n    if (!n) k = \"public-phone\", n = strlen(k);\n#endif",
     False),

    # ---- runtime/nvn/vulkan/exec.c --------------------------------------------------
    ("runtime/nvn/vulkan/exec.c",
     "#ifdef __ANDROID__\n        snprintf(path, sizeof path, \"pipelines.list\");  // (the APK's copy, unpacked into the app's folder: android.c)\n#else",
     "#if defined(__ANDROID__) || defined(__OHOS__)\n        snprintf(path, sizeof path, \"pipelines.list\");  // (the APK's/HAP's copy, unpacked into the app's folder: android.c/ohos.c)\n#else",
     False),
]


def main() -> int:
    by_file: dict[str, list[tuple[str, str, bool]]] = {}
    for f, old, new, all_ in P:
        by_file.setdefault(f, []).append((old, new, all_))
    bad = []
    for f, pairs in by_file.items():
        src = open(f, encoding="utf-8", newline="").read()
        for old, new, all_ in pairs:
            eol = "\r\n" if "\r\n" in src else "\n"
            o, nw = old.replace("\n", eol), new.replace("\n", eol)
            n = src.count(o)
            if n == 0:
                if src.count(nw):
                    continue  # already applied (idempotent re-run)
                bad.append((f, old.splitlines()[0], "count=0"))
                continue
            if n > 1 and not all_:
                bad.append((f, old.splitlines()[0], f"count={n}"))
                continue
            src = src.replace(o, nw) if all_ else src.replace(o, nw, 1)
        if not bad:
            open(f, "w", encoding="utf-8", newline="").write(src)
            print(f"patched {f}")
    if bad:
        for f, first, why in bad:
            print(f"MISMATCH {f}: {first!r} ({why})", file=sys.stderr)
        return 1
    print("all guards extended")
    return 0


if __name__ == "__main__":
    sys.exit(main())

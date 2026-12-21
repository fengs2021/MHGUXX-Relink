// OHOS host bits beside runtime/platform/linux.c (the Makefile's PLATFORM=ohos, ohos/ohos.mk; docs/PORT-OHOS.md).
//
// The OHOS port of the Android layout (runtime/platform/android.c): the app's folder is its own sandbox files dir
// (SDL_GetPrefPath: /data/storage/el2/base/haps/entry/files/MHGUXX-Relink/files). The player puts the game's exefs /
// romfs in its data/ there (hdc file send to a shared folder plus GameFolder in config.ini, or a future picker), and
// the settings, saves, caches, mods, cheats and log.txt go beside them, as in the PC build's game folder. OHOS gives
// no app an environment to start with either, so the debug variables (MHGU_QUICKHUNT, MHGU_NO_BC...) come from
// env.txt in that folder: one NAME=value per line, # for comments.
//
// This file implements the android_* contract linux.c and main.c call on both mobile platforms. No JNI here: SDL3's
// OpenHarmony backend (SDL 3.5.2+) owns the ArkTS/NAPI side (the XComponent and the EntryAbility handshake), and
// relative SDL_LoadFile paths read the HAP's rawfile, where the HAP packs pipelines.list and bonus/system.
#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <sys/stat.h>
#include <unistd.h>

#include <SDL3/SDL.h>

#include "android_files.h"
#include "config.h"
#include "rt.h"

// ---- the app's folder

static const char *app_folder(void) {
    static char dir[1024];
    if (!dir[0]) {
        // (the sandbox files dir with our subtree: SDL_GetPrefPath works before SDL_Init, filesystem is init-free)
        char *p = SDL_GetPrefPath("MHGUXX-Relink", "files");
        snprintf(dir, sizeof dir, "%s", p ? p : "/data/local/tmp/MHGUXX-Relink");
        SDL_free(p);
        mkdir(dir, 0777);
    }
    return dir;
}

static char home_dir[1024];

const char *android_home(void) {
    if (home_dir[0]) return home_dir;
    snprintf(home_dir, sizeof home_dir, "%s", app_folder());
    return home_dir;
}

// (the player-chosen files folder is an Android SAF idea; OHOS's sandbox is the folder, always)
const char *android_files_folder(void) { return ""; }
const char *android_files_folder_problem(void) { return ""; }

static const char *ohos_path(const char *rel) {
    static char path[1100];
    snprintf(path, sizeof path, "%s/%s", android_home(), rel);
    return path;
}

// ---- env.txt (debug variables: one NAME=value per line, # comments)

void android_load_env(void) {
    char path[1100];
    snprintf(path, sizeof path, "%s", ohos_path("env.txt"));
    FILE *f = fopen(path, "r");
    if (!f) return;
    char line[1024];
    while (fgets(line, sizeof line, f)) {
        line[strcspn(line, "\r\n")] = 0;
        char *eq = strchr(line, '=');
        if (line[0] == '#' || !eq || eq == line) continue;
        *eq = 0;
        setenv(line, eq + 1, 1);
    }
    fclose(f);
}

// The files a PC release has beside the exe come in the HAP's rawfile (ohos/hap: entry/src/main/resources/rawfile):
// copied into the app's folder (the working directory by now) at every start, pipelines.list whenever it differs (a
// newer release's), bonus/system only when missing (the player may have put their own there). data/ made too, so the
// player sees where the game files go. Same shape as android.c's: a relative SDL_LoadFile path is a rawfile read.
static void unpack(const char *name, bool replace) {
    size_t n;
    void *asset = SDL_LoadFile(name, &n);  // (a relative path: from the HAP's rawfile)
    if (!asset) return;
    size_t m = 0;
    void *have = SDL_LoadFile_IO(SDL_IOFromFile(ohos_path(name), "rb"), &m, true);
    if (!have || (replace && (m != n || memcmp(have, asset, n)))) {
        char tmp[1100];
        snprintf(tmp, sizeof tmp, "%s.part", ohos_path(name));
        FILE *f = fopen(tmp, "wb");
        if (f) {
            bool ok = fwrite(asset, 1, n, f) == n;
            if (fclose(f) == 0 && ok) rename(tmp, ohos_path(name));
            else remove(tmp);
        }
    }
    SDL_free(have);
    SDL_free(asset);
}

void android_unpack_assets(void) {
    mkdir(ohos_path("data"), 0777);
    mkdir(ohos_path("bonus"), 0777);
    unpack("pipelines.list", true);
    unpack("bonus/system", false);
}

// The game stopped on an error (plat_fatal_notice): a marker the next start can mention. Only open/close: this can run
// in a fault handler.
void android_mark_crash(void) {
    int fd = open(ohos_path("last-run-crashed"), O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd >= 0) close(fd);
}

void android_error_box(const char *msg) {
    // SDL's OpenHarmony backend has no message box yet (SDL_openharmonyvideo.c's ShowMessageBox is NULL): the log
    // keeps it (linux.c's plat_error_box already rt_log'd), and hdc shell hilog shows it too.
    if (!SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "MHGUXX-Relink", msg, NULL))
        LOG("[ohos] box: %s\n", msg);
}

// ---- [Android] GameFolder (the same ini line: the game files elsewhere than the app's data/)
// main.c needs it before the settings can load (config_load wants the window system up), so this reads that one line
// of the ini.

void android_game_folder(char *out, size_t size) {
    char path[1100];
    config_path(path, sizeof path);
    FILE *f = fopen(path, "r");
    if (!f) return;
    char line[1400];
    while (fgets(line, sizeof line, f)) {
        char *s = line;
        while (*s == ' ' || *s == '\t') s++;
        if (strncasecmp(s, "GameFolder", 10)) continue;
        s += 10;
        while (*s == ' ' || *s == '\t') s++;
        if (*s++ != '=') continue;
        while (*s == ' ' || *s == '\t') s++;
        s[strcspn(s, ";#\r\n")] = 0;
        for (char *e = s + strlen(s); e > s && (e[-1] == ' ' || e[-1] == '\t'); ) *--e = 0;
        if (*s) snprintf(out, size, "%s", s);
        break;
    }
    fclose(f);
}

// ---- the import flows (android.c's SAF picker): none yet on OHOS. The stubs keep main.c's flow honest: the player
// puts the dump in data/ or sets GameFolder, and the first start's message says where. A future ArkTS picker copies
// into the sandbox through these.

void android_config_loaded(void) {}

bool android_offer_import(const char *msg, char *data, size_t size) {
    (void)msg; (void)data; (void)size;
    return false;
}

int android_take_picked(char *out, size_t size) {
    (void)out; (void)size;
    return 0;
}

// ---- the Android tab's remaining bits: OHOS has no custom-GPU-driver story yet, and the battery's temperature is
// not read yet (the FPS counter hides the row while it is INT_MIN).

void android_driver_label(char *out, size_t size) {
    snprintf(out, size, "");
}

int android_temperature(void) {
    return INT_MIN;
}

// The first start: folders only, no dialogs (Android asks where to keep the files; OHOS's sandbox is the answer).
void android_first_start(void) {
    mkdir(android_home(), 0777);
    mkdir(ohos_path("data"), 0777);
    mkdir(ohos_path("save"), 0777);
}

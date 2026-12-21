/* Prepare native Fontconfig metadata on the target filesystem. Verification
   uses a new process and only loads existing directory caches. */
#include <errno.h>
#include <fontconfig/fontconfig.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

#define CACHE_ROOT "/var/lo37-fc/"
#define BUNDLED "/mnt/libreoffice/share/fonts/truetype"

int main(int argc, char **argv) {
    FcConfig *config;
    FcStrSet *pending;
    FcStrList *dirs, *list;
    FcChar8 *dir;
    int build, seen = 0, fonts = 0, bundled = 0;
    if (argc != 2 || (strcmp(argv[1], "build") && strcmp(argv[1], "verify"))) return 2;
    build = !strcmp(argv[1], "build");
    config = FcConfigCreate();
    if (!config || !FcConfigParseAndLoad(config, (const FcChar8 *)"/mnt/fonts.conf", FcTrue))
        return 3;
    pending = FcStrSetCreate();
    dirs = FcConfigGetFontDirs(config);
    if (!pending || !dirs) return 4;
    while ((dir = FcStrListNext(dirs)) != NULL) {
        struct stat st;
        if (stat((const char *)dir, &st) != 0) {
            if (errno == ENOENT && !strcmp((const char *)dir, "/usr/openwin/lib/X11/fonts/TrueType"))
                continue;
            perror((const char *)dir);
            return 5;
        }
        if (!S_ISDIR(st.st_mode) || !FcStrSetAdd(pending,dir)) return 6;
    }
    FcStrListDone(dirs);
    /* Follow subdirectories in Fontconfig's own traversal order. */
    list = FcStrListCreate(pending);
    if (!list) return 7;
    while ((dir = FcStrListNext(list)) != NULL) {
        FcChar8 *file = NULL;
        FcCache *cache;
        int i, count;
        if (++seen > 4096) return 8;
        if (build) {
            cache = FcDirCacheRead(dir, FcFalse, config);
            if (!cache) {
                fprintf(stderr, "cannot scan %s\n",dir);
                return 9;
            }
            FcDirCacheUnload(cache);
        }
        cache = FcDirCacheLoad(dir, config, &file);
        if (!cache || !file || strncmp((const char *)file, CACHE_ROOT, sizeof(CACHE_ROOT)-1)
            || FcStrCmp(dir,FcCacheDir(cache))) {
            fprintf(stderr,"missing or stale system cache for %s\n",dir);
            return 10;
        }
        count = FcCacheNumFont(cache);
        if (!strcmp((const char *)dir,BUNDLED)) bundled = count;
        fonts += count;
        printf("dir251 %s %d %s\n",dir,count,file);
        for (i = 0; i < FcCacheNumSubdir(cache); ++i)
            if (!FcStrSetAdd(pending,FcCacheSubdir(cache,i))) return 11;
        FcStrFree(file);
        FcDirCacheUnload(cache);
    }
    FcStrListDone(list);
    FcStrSetDestroy(pending);
    FcConfigDestroy(config);
    if (bundled < 12 || fonts <= bundled) return 12;
    printf("cache251 %s %d %d %d\n",argv[1],seen,fonts,bundled);
    return 0;
}

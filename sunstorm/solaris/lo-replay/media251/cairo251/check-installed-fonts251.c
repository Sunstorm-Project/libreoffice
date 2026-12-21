/* SPDX-License-Identifier: MPL-2.0 */
#include <assert.h>
#include <dlfcn.h>
#include <fontconfig/fontconfig.h>
#include <stdio.h>
#include <string.h>

static void absent(void) {
    assert(!dlopen("libsstfontrules.so",RTLD_NOW|RTLD_NOLOAD));
}

static void dirs(FcStrList *list) {
    const FcChar8 *name;
    assert(list);
    while ((name = FcStrListNext(list))) puts((const char *)name);
    FcStrListDone(list);
}

static int parse(const char *data, int dump) {
    FcConfig *c=FcConfigCreate();
    assert(c);
    int ok=FcConfigParseAndLoadFromMemory(c,(const FcChar8 *)data,FcTrue);
    if (ok && dump) {
        dirs(FcConfigGetFontDirs(c));
        dirs(FcConfigGetCacheDirs(c));
    }
    FcConfigDestroy(c);
    absent();
    return ok;
}

int main(int argc, char **argv) {
    char data[4096];
    assert(argc==3);
    FILE *f=fopen(argv[1],"rb");
    assert(f);
    size_t n=fread(data,1,sizeof(data)-2,f);
    assert(n && feof(f));
    fclose(f);
    data[n]=0;
    int missing=!strcmp(argv[2],"missing");
    absent();
    assert(parse(data,1));
    assert(parse(data,1));
    data[n]=' ';
    data[n+1]=0;
    assert(parse(data,1)==!missing);
    assert(parse(data,1)==!missing);
    assert(parse("<fontconfig><dir>/tmp/a</dir><cachedir>/tmp/c</cachedir></fontconfig>",1)==!missing);
    assert(!parse("<fontconfig><dir></fontconfig>",0));
    data[n]=0;
    assert(parse(data,1));
    return 0;
}

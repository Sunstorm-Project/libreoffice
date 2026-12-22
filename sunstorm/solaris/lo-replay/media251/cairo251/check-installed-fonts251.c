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

static void check_local(const char *xml, int available) {
    static const char *families[]={"Symbol","Calibri","Cambria","Monaco","Liberation Sans"};
    FcConfig *c=FcConfigCreate();
    assert(c);
    int ok=FcConfigParseAndLoadFromMemory(c,(const FcChar8 *)xml,FcTrue);
    assert(ok==available);
    absent();
    if (ok) {
        for (unsigned i=0;i<sizeof families/sizeof families[0];++i) {
            FcPattern *p=FcPatternCreate();
            assert(p && FcPatternAddString(p,FC_FAMILY,(const FcChar8 *)families[i]));
            if (!i) {
                FcChar8 *alias=NULL;
                assert(FcConfigSubstitute(c,p,FcMatchPattern));
                assert(FcPatternGetString(p,FC_FAMILY,1,&alias)==FcResultMatch);
                assert(!strcmp((const char *)alias,"OpenSymbol"));
            } else {
                FcBool enabled=FcTrue;
                assert(FcPatternAddBool(p,FC_EMBEDDED_BITMAP,FcTrue));
                assert(FcConfigSubstitute(c,p,FcMatchFont));
                assert(FcPatternGetBool(p,FC_EMBEDDED_BITMAP,0,&enabled)==FcResultMatch);
                assert(enabled==(i==4));
            }
            FcPatternDestroy(p);
        }
    }
    FcConfigDestroy(c);
    absent();
}

int main(int argc, char **argv) {
    char data[4096];
    assert(argc==4);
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
    f=fopen(argv[3],"rb");
    assert(f);
    n=fread(data,1,sizeof(data)-2,f);
    assert(n && feof(f));
    fclose(f);
    data[n]=0;
    check_local(data,1);
    check_local(data,1);
    data[n]=' ';
    data[n+1]=0;
    check_local(data,!missing);
    check_local(data,!missing);
    data[n]=0;
    check_local(data,1);
    return 0;
}

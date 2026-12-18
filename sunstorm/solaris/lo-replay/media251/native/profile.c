/* Office test launcher requires LC_ALL=C, with absolute argv[0].
   Explicitly reject unsupported per-thread locale names. */
#include <locale.h>
#include <langinfo.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <pthread.h>
#include <limits.h>
typedef struct sst_locale *sst_locale_t;
struct sst_locale { unsigned char token; };
#define GLOBAL ((sst_locale_t)-1)
#define ALL_CATEGORIES 63
static int is_c(const char *s) {
    return s && (!strcmp(s,"C") || !strcmp(s,"POSIX"));
}
static int global_c(void) { return is_c(setlocale(LC_ALL,NULL)); }
sst_locale_t newlocale(int mask, const char *name, sst_locale_t base) {
    if(!name || (mask & ~ALL_CATEGORIES) || base==GLOBAL) {errno=EINVAL;return NULL;}
    if (!*name) {
        name=getenv("LC_ALL");
        if(!name || !*name) {errno=ENOENT;return NULL;}
    }
    if (!is_c(name) || !global_c()) {errno=ENOENT;return NULL;}
    if (base) return base;
    return calloc(1,sizeof(struct sst_locale));
}
sst_locale_t duplocale(sst_locale_t loc) {
    if(!loc) {errno=EINVAL;return NULL;}
    return newlocale(ALL_CATEGORIES,"C",NULL);
}
void freelocale(sst_locale_t loc) {
    if(loc!=GLOBAL)free(loc);
}
static pthread_once_t once=PTHREAD_ONCE_INIT;
static pthread_key_t key;
static int failed;
static void make_key(void) {failed=pthread_key_create(&key,NULL);}
sst_locale_t uselocale(sst_locale_t next) {
    int err=pthread_once(&once,make_key);
    if(err || failed){errno=err?err:failed;return NULL;}
    sst_locale_t old=pthread_getspecific(key);
    if(next){
        if(next!=GLOBAL && !global_c()){errno=EINVAL;return NULL;}
        err=pthread_setspecific(key,next);
        if(err){errno=err;return NULL;}
    }
    return old?old:GLOBAL;
}
char *nl_langinfo_l(nl_item item, sst_locale_t loc) {
    if(!loc || (loc!=GLOBAL && !global_c())) {errno=EINVAL;return NULL;}
    return nl_langinfo(item);
}
/* Solaris 2.5.1 lacks AT_SUN_EXECNAME. Capture the absolute invocation
   supplied to our launcher before any library-heavy application work. */
static char executable[PATH_MAX];
int sst251_invocation(const char *path) {
    if (!path || path[0]!='/' || strlen(path)>=sizeof executable) return EINVAL;
    if (executable[0]) return EBUSY;
    strcpy(executable,path);
    return 0;
}
const char *getexecname(void){return executable[0]?executable:NULL;}
#include <ctype.h>
int isspace_l(int c, sst_locale_t loc) {
    (void)loc;
    return c>=0 && c<=UCHAR_MAX && isspace(c);
}
#include <stdio.h>
int wctob(long c) {return (unsigned long)c <= UCHAR_MAX ? (int)c : EOF;}
/* XPG basename. curl passes a writable copy. */
char *basename(char *path) {
    static char dot[]=".";
    char *end;
    if(!path || !*path) return dot;
    end=path+strlen(path);
    while(end>path+1 && end[-1]=='/') *--end=0;
    if(end==path+1 && *path=='/') return path;
    while(end>path && end[-1]!='/') --end;
    return end;
}

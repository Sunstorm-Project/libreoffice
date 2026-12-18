#include <stdio.h>
#include <stdlib.h>
#include <locale.h>
#include <langinfo.h>
#include <string.h>
#include <errno.h>
#include <thread.h>
extern const char *getexecname(void);
extern int sst251_invocation(const char *);
extern int getentropy(void *,size_t);
extern int issetugid(void);
extern char *basename(char *);
extern int wctob(long);
#define T(x) do{if(!(x)){printf("profile fail %d errno %d\n",__LINE__,errno);return 1;}}while(0)
static void *worker(void *p){return uselocale(NULL)==LC_GLOBAL_LOCALE ? NULL:p;}
int main(int argc, char **argv) {
 char p[]="/tmp/dir/name///", root[]="///";
 T(!strcmp(basename(p),"name") && !strcmp(basename(root),"/") && !strcmp(basename(NULL),"."));
 T(wctob(255)==255 && wctob(-1)==EOF && wctob(256)==EOF);
 T(argc && !sst251_invocation(argv[0]) && !strcmp(getexecname(),argv[0]));
 T(!newlocale(LC_ALL_MASK,"unavailable",NULL) && errno==ENOENT);
 locale_t c=newlocale(LC_ALL_MASK,"C",NULL);
 T(c && uselocale(c)==LC_GLOBAL_LOCALE);
 T(!strcmp(nl_langinfo_l(RADIXCHAR,c),"."));
 thread_t tid; void *result=c;
 T(!thr_create(NULL,0,worker,c,0,&tid) && !thr_join(tid,NULL,&result) && !result);
 T(uselocale(NULL)==c);
 char *end=NULL; double v=strtod("  27.125end",&end);
 T(v==27.125 && !strcmp(end,"end"));
 T(uselocale(LC_GLOBAL_LOCALE)==c);
 freelocale(c);
 unsigned char temp[16];printf("secure=%d\n",issetugid());
 T(!getentropy(temp,sizeof temp));puts("provider OK");
 puts("profile, threads, decimal OK");
 return 0;
}

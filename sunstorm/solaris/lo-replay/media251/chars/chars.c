/* Diagnostic Solaris 7 ILP32 C/POSIX single-byte ABI only. */
#include <wchar.h>
#include <ctype.h>
#include <errno.h>
#include <string.h>
#include "tables.inc"
_Static_assert(sizeof(mbstate_t)==24 && sizeof(wchar_t)==4 && sizeof(wint_t)==4,"Solaris 7 SPARC");
size_t mbrtowc(wchar_t *wc,const char *s,size_t n,mbstate_t *state){
    if(s && !n)return (size_t)-2;
    if(state)memset(state,0,sizeof(*state));
    if(!s)return 0;
    unsigned char c=*s;
    if(wc)*wc=c;
    return c!=0;
}
size_t wcrtomb(char *s,wchar_t wc,mbstate_t *state){
    if(state)memset(state,0,sizeof(*state));
    if(!s)return 1;
    if((unsigned long)wc>255){errno=EILSEQ;return (size_t)-1;}
    *(unsigned char*)s=(unsigned char)wc;
    return 1;
}
wint_t btowc(int c){return (unsigned)c<=255?(wint_t)c:WEOF;}

#include <errno.h>
#include <wchar.h>
#include <ctype.h>
#include <string.h>
#include <stdio.h>
#undef printf
extern int printf(const char *,...);
#define CHECK(x) do { if(!(x)){printf("FAIL chars line %d\n",__LINE__);return 1;} } while(0)
int main(void){
 mbstate_t st={0},zero={0};
 CHECK(__ctype_mask[-1]==0&&__trans_lower[-1]==-1&&__trans_upper[-1]==-1);
 CHECK(btowc(EOF)==WEOF&&btowc(256)==WEOF);
 for(int i=0;i<=255;++i){
  wchar_t wc=300;
  char b=(char)i,c=0;
  CHECK(btowc(i)==(wint_t)i);
  CHECK(mbrtowc(&wc,&b,0,&st)==(size_t)-2&&wc==300);
  CHECK(mbrtowc(&wc,&b,1,&st)==(size_t)(i!=0)&&wc==i);
  CHECK(mbrtowc(NULL,&b,1,NULL)==(size_t)(i!=0));
  CHECK(wcrtomb(&c,wc,&st)==1&&b==c);
  CHECK(memcmp(&st,&zero,sizeof st)==0);
  CHECK(__trans_lower[i]==((i>='A'&&i<='Z')?i+32:i));
  CHECK(__trans_upper[i]==((i>='a'&&i<='z')?i-32:i));
  CHECK(!!(__ctype_mask[i]&0x8000)==(i>=32&&i<127));
 }
 char buf='x';wchar_t wc=42;
 CHECK(mbrtowc(&wc,NULL,0,&st)==0&&wc==42);
 CHECK(wcrtomb(NULL,256,&st)==1);
 errno=0;
 CHECK(wcrtomb(&buf,256,&st)==(size_t)-1&&errno==EILSEQ&&buf=='x');
 CHECK(wcrtomb(&buf,(wchar_t)-1,NULL)==(size_t)-1&&errno==EILSEQ);
 puts("PASS chars C locale 256 bytes, EOF, reset, invalid and incomplete input");
 return 0;
}

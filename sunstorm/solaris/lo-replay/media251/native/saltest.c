#include <sal/main.h>
#include <osl/mutex.h>
#include <osl/file.h>
#include <rtl/ustring.h>
#include <stdio.h>
#include <string.h>
extern int sst251_invocation(const char *);
#define CHECK(x) do{if(!(x)){printf("SAL fail %d\n",__LINE__);return 1;}}while(0)
int main(int argc,char **argv) {
 CHECK(!sst251_invocation(argv[0]));
 sal_detail_initialize(argc,argv);
 puts("SAL init OK");
 oslMutex m=osl_createMutex();
 CHECK(m && osl_acquireMutex(m) && osl_tryToAcquireMutex(m));
 CHECK(osl_releaseMutex(m) && osl_releaseMutex(m));
 osl_destroyMutex(m);
 rtl_uString *str=NULL;
 rtl_uString_newFromAscii(&str,"Writer");
 CHECK(str && str->length==6 && str->buffer[5]=='r');
 rtl_uString_release(str);
 puts("SAL mutex and string OK");
 oslFileHandle f=NULL;
 rtl_uString *url=NULL;
 CHECK(osl_createTempFile(NULL,&f,&url)==osl_File_E_None);
 sal_uInt64 count=0;char data[8]={0};
 CHECK(osl_writeFile(f,"calc",4,&count)==osl_File_E_None && count==4);
 CHECK(osl_setFilePos(f,osl_Pos_Absolut,0)==osl_File_E_None);
 CHECK(osl_readFile(f,data,4,&count)==osl_File_E_None && count==4 && !strcmp(data,"calc"));
 CHECK(osl_closeFile(f)==osl_File_E_None && osl_removeFile(url)==osl_File_E_None);
 rtl_uString_release(url);
 sal_detail_deinitialize();
 puts("SAL file and shutdown OK");
 return 0;
}

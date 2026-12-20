"""Compare the actual native wrapping routine with the former per-prefix loop."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess

src = Path(__file__).with_name('native-label251.inc').read_text()
function = src[src.index('static void wrap_text251'):src.index('static void wrap_label251')]
with TemporaryDirectory() as folder:
    path = Path(folder)/'wrap.c'
    path.write_text(r'''
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef int XFontStruct;
static long bytes;
static int XTextWidth(XFontStruct *font,const char *s,int n) {
    int width=0;
    bytes+=n;
    while(n--) width+=font[(unsigned char)*s++];
    return width;
}
static void reference(XFontStruct *font,char *line,int limit) {
    char *last=NULL,*p;
    for(p=line;*p;p++) {
        if(*p=='\n') {last=NULL;line=p+1;continue;}
        if(*p==' ') last=p;
        if(last && XTextWidth(font,line,p-line+1)>limit) {
            *last='\n';line=last+1;last=NULL;
        }
    }
}
''' + function + r'''
int main(void) {
    int font[256],i,j,n,limit;
    char src[1025],old[1025],newer[1025];
    long before=0,after=0;
    srand(211);
    for(i=0;i<10000;i++) {
        for(j=0;j<256;j++) font[j]=rand()%17-2;
        n=rand()%1025;
        limit=1+rand()%800;
        for(j=0;j<n;j++) {
            int k=rand()%20;
            src[j]=k==0?'\n':k<5?' ':(char)(33+rand()%223);
        }
        src[n]=0;
        bytes=0;
        reference(font,strcpy(old,src),limit);
        before+=bytes;
        bytes=0;
        wrap_text251(font,strcpy(newer,src),limit);
        after+=bytes;
        assert(!strcmp(old,newer) && bytes<=2*n);
    }
    printf("10000 labels, width input bytes %ld -> %ld\n",before,after);
}
''')
    subprocess.run(['cc','-O2','-fsanitize=address,undefined',path,'-o',path.with_suffix('')],check=True)
    subprocess.run([path.with_suffix('')],check=True)

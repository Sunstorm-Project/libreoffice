"""Check every generated toolbar icon against scalar nibble expansion."""
from pathlib import Path
import subprocess
import sys
import tempfile

header = Path(__file__).with_name('icon-pixmap251.h').read_text()
code = r'''
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include "icons251.h"
typedef unsigned long Pixmap;
typedef void *GC;
typedef void *Widget;
typedef int Screen;
typedef struct { unsigned short red,green,blue; int flags; unsigned long pixel; } XColor;
typedef struct { char *data; int bytes_per_line, bits_per_pixel; } XImage;
static int display, images, contexts, uploads, fail, next;
static Screen mock_screen;
#define None 0
#define XtScreen(w) (&mock_screen)
#define XtVaGetValues(w,k,p,end) (*(p)=191)
#define DoRed 1
#define DoGreen 2
#define DoBlue 4
#define XAllocColor(d,m,c) ((c)->pixel=++next*11,1)
#define WhitePixelOfScreen(s) 1
#define BlackPixelOfScreen(s) 0
#define RootWindowOfScreen(s) 1
#define DefaultDepthOfScreen(s) 8
#define XCreatePixmap(d,r,w,h,b) (100+uploads)
#define XCreateImage(d,v,b,f,x,p,w,h,a,l) make_image()
#define XCreateGC(d,r,v,p) (fail==2 ? NULL : (++contexts,(GC)&display))
#define XFreeGC(d,g) (--contexts)
#define XDestroyImage(i) do { free((i)->data);free(i);--images; } while(0)
#define XPutImage(d,p,g,i,x,y,a,b,w,h) check_image(i,id)
static XImage *make_image(void) {
    XImage *i;
    if(fail==1)return NULL;
    i=calloc(1,sizeof(*i)); ++images;
    i->bytes_per_line=20; i->bits_per_pixel=fail==3?16:8;
    return i;
}
static void check_image(XImage *image,int id);
''' + header[header.index('static Pixmap icons['):] + r'''
static void check_image(XImage *image,int id) {
    int i;
    assert(images==1 && contexts==1);
    for(i=0;i<256;++i) {
        unsigned packed=bits251[id][i/2];
        unsigned index=(i%2)?packed%16:packed/16;
        assert((unsigned char)image->data[i/16*20+i%16]==(index?index*11:191));
    }
    ++uploads;
}
int main(void) {
    int n=sizeof(icons)/sizeof(icons[0]),i;
    assert(!icon251(NULL,-1) && !icon251(NULL,n));
    for(fail=1;fail<=3;++fail) {
        assert(!icon251(NULL,0));
        assert(!images && !contexts && !uploads);
    }
    fail=0;
    for(i=0;i<n;++i) assert(icon251(NULL,i)==(unsigned long)(100+i));
    assert(images==1 && contexts==1 && uploads==n);
    finish_icons251();
    for(i=0;i<n;++i) assert(icon251(NULL,i)==(unsigned long)(100+i));
    finish_icons251();
    assert(!images && !contexts && uploads==n);
    memset(icons,0,sizeof(icons));
    assert(icon251(NULL,0) && uploads==n+1);
    finish_icons251();
    assert(!images && !contexts);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'probe'
    subprocess.run(['cc','-std=gnu89','-Werror','-I'+sys.argv[1],'-x','c','-','-o',binary],
                   input=code,text=True,check=True)
    subprocess.run([binary],check=True)

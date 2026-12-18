#include <stdlib.h>
#include <limits.h>
#include "abi.h"
extern void _XInitImageFuncPtrs(XImage *);
static int valid_unit(int n){return n==8||n==16||n==32;}
Status XInitImage(XImage *i){
    if(!i||i->width<=0||i->height<=0||i->xoffset<0||
       !valid_unit(i->bitmap_pad)||!valid_unit(i->bitmap_unit)||
       i->depth<1||i->depth>32||i->bytes_per_line<0)return 0;
    unsigned long long bits;
    if(i->format==ZPixmap){
        int b=i->bits_per_pixel;
        if(b<i->depth||!(b==1||b==4||b==8||b==16||b==24||b==32))return 0;
        bits=(unsigned long long)i->width*b;
    }else if(i->format==XYPixmap||(i->format==XYBitmap&&i->depth==1)){
        bits=(unsigned long long)i->width+i->xoffset;
    }else return 0;
    unsigned pad=i->bitmap_pad;
    unsigned long long stride=((bits+pad-1)&~((unsigned long long)pad-1))/8;
    if(stride>INT_MAX)return 0;
    if(i->bytes_per_line==0)i->bytes_per_line=(int)stride;
    if(i->bytes_per_line<(int)stride||
       (unsigned long long)i->height*i->bytes_per_line>INT_MAX)return 0;
    _XInitImageFuncPtrs(i);
    return 1;
}
char *_XAllocTemp(Display *display,unsigned long n){
    (void)display;
    return malloc(n?n:1);
}
void _XFreeTemp(Display *display,char *p,unsigned long bytes){
    (void)display;(void)bytes;free(p);
}

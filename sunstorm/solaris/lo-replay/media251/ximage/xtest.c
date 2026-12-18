#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "abi.h"
#define CHECK(c) do { if(!(c)){printf("FAIL ximage %d %s\n",__LINE__,#c);return 1;} }while(0)
enum { W=13,H=5,STRIDE=16 };
static unsigned long pixel(int x,int y){return (x*19+y*53)&255;}
int main(void){
 XImage im={0};
 im.format=ZPixmap;im.width=W;im.height=H;
 im.bitmap_pad=im.bitmap_unit=32;im.byte_order=im.bitmap_bit_order=MSBFirst;
 im.depth=im.bits_per_pixel=8;
 im.bytes_per_line=W-1;CHECK(!XInitImage(&im));
 im.bytes_per_line=0;CHECK(XInitImage(&im)&&im.bytes_per_line==STRIDE);
 im.data=_XAllocTemp(NULL,H*STRIDE);
 char *second=_XAllocTemp(NULL,H*STRIDE);
 CHECK(im.data&&second&&second!=im.data);
 _XFreeTemp(NULL,second,H*STRIDE);
 memset(im.data,0,H*STRIDE);
 for(int y=0;y<H;y++)for(int x=0;x<W;x++)XPutPixel(&im,x,y,pixel(x,y));
 for(int y=0;y<H;y++)for(int x=0;x<W;x++)CHECK(XGetPixel(&im,x,y)==pixel(x,y));
 puts("PASS XImage 8-bit callbacks and temporary buffers");
 const char *display=getenv("DISPLAY");
 if(display&&*display){
  Display *d=XOpenDisplay(NULL);CHECK(d);
  int screen=DefaultScreen(d);
  CHECK(DefaultDepth(d,screen)==8);
  Pixmap p=XCreatePixmap(d,RootWindow(d,screen),W,H,8);CHECK(p);
  GC gc=XCreateGC(d,p,0,NULL);CHECK(gc);
  XPutImage(d,p,gc,&im,0,0,0,0,W,H);
  XImage *received=XGetImage(d,p,0,0,W,H,AllPlanes,ZPixmap);
  CHECK(received&&received->depth==8);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++)CHECK(XGetPixel(received,x,y)==pixel(x,y));
  XDestroyImage(received);XFreeGC(d,gc);XFreePixmap(d,p);XCloseDisplay(d);
  puts("PASS 8-bit XPutImage/XGetImage pixmap round trip");
 }else puts("SKIP no DISPLAY");
 _XFreeTemp(NULL,im.data,H*STRIDE);
 return 0;
}

#include <X11/Xlib.h>
#include <X11/keysym.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
Display*d;
Window w;
int (*fake)(Display*,unsigned int,Bool,unsigned long);
void sendkey(KeySym k,int down,int state){
 int code=XKeysymToKeycode(d,k);if(!code)exit(12);
 if(fake)fake(d,code,down,0);
 else {
 XEvent e={0}; e.xkey.display=d;e.xkey.window=w;e.xkey.root=DefaultRootWindow(d);e.xkey.same_screen=True;
 e.xkey.keycode=code;e.xkey.type=down?KeyPress:KeyRelease;e.xkey.state=state;
 XSendEvent(d,w,True,down?KeyPressMask:KeyReleaseMask,&e);
 }
 XFlush(d);usleep(35000);
}
void tap(KeySym k,int state){sendkey(k,1,state);sendkey(k,0,state);}
int main(int argc,char**argv){
 if(argc!=2||!(d=XOpenDisplay(NULL)))return 2;
 Window root=DefaultRootWindow(d),parent,*kids; unsigned n;
 XQueryTree(d,root,&root,&parent,&kids,&n);
 for(unsigned i=0;i<n;i++){char*name=NULL;XWindowAttributes a;
 if(XFetchName(d,kids[i],&name)&&name&&strstr(name,"blank.odt")&&XGetWindowAttributes(d,kids[i],&a)&&a.map_state==IsViewable)w=kids[i];}
 if(!w)return 3;
 if(!strcmp(argv[1],"ready"))return 0;
 XSetInputFocus(d,w,RevertToParent,CurrentTime);XSync(d,False);
 int a,b,c;
 void *lib=dlopen("libXtst.so.1",RTLD_NOW);
 if(lib&&XQueryExtension(d,"XTEST",&a,&b,&c))fake=dlsym(lib,"XTestFakeKeyEvent");
 printf("input %s %s\n",argv[1],fake?"xtest":"send");
 if(!strcmp(argv[1],"edit")){tap(XK_x,0);}else if(!strcmp(argv[1],"type")){
 for(char*p="first";*p;p++)tap(*p,0);
 if(fake)sendkey(XK_Control_L,1,0);
 tap(XK_Return,ControlMask);
 if(fake)sendkey(XK_Control_L,0,ControlMask);
 for(char*p="second";*p;p++)tap(*p,0);
 }else if(!strcmp(argv[1],"scroll")){tap(XK_Page_Up,0);sleep(3);tap(XK_Page_Up,0);}
 else if(!strcmp(argv[1],"save")){if(fake)sendkey(XK_Control_L,1,0);tap(XK_s,ControlMask);if(fake)sendkey(XK_Control_L,0,ControlMask);}
 XSync(d,False);XCloseDisplay(d);return 0;
}

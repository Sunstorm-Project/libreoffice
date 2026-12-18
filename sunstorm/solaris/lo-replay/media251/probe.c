#include <stdlib.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <synch.h>
#include <pthread.h>
#include <X11/Xlib.h>
int main(void) {
 rwlock_t rw;
 if (rwlock_init(&rw,USYNC_THREAD,0)||rw_rdlock(&rw)||rw_unlock(&rw)||rwlock_destroy(&rw))return 1;
 printf("pagesize=%ld off_t=%d stat=%d mutex=%d rwlock=%d\n",sysconf(_SC_PAGESIZE),(int)sizeof(off_t),(int)sizeof(struct stat),(int)sizeof(pthread_mutex_t),(int)sizeof(rwlock_t));
 if(getenv("DISPLAY")){
 Display *d=XOpenDisplay(0);
 if(!d)return 2;
 printf("X %d x %d depth=%d\n",DisplayWidth(d,0),DisplayHeight(d,0),DefaultDepth(d,0));
 XCloseDisplay(d);
 }
 return 0;
}

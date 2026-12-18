#include <unistd.h>
#include <fcntl.h>
#include <sys/time.h>
#include <sys/stat.h>
#include <stdio.h>
static char buf[65536];
int main(){
 int fd=open("desktop.tar.gz",O_RDONLY);struct stat st;
 if(fd<0||fstat(fd,&st)||st.st_size<150*1024*1024)return 1;
 unsigned seed=79;
 for(int mode=0;mode<3;mode++){
 int n=mode==2?128:256;
 int size=mode==2?65536:4096;
 if(mode==1)seed=79;
 hrtime_t start=gethrtime();
 for(int i=0;i<n;i++){
 seed=1664525*seed+1013904223;
 off_t pos=mode==2?i*65536:(4096*(2560+((seed>>8)%34000)));
 if(lseek(fd,pos,SEEK_SET)!=pos||read(fd,buf,size)!=size)return 2;
 }
 double secs=(gethrtime()-start)/1e9;
 printf("mode %d reads %d size %d sec %.3f ms/op %.3f MiB/s %.3f\n",mode,n,size,secs,secs*1000/n,n*size/1048576./secs);
 }
 return 0;
}

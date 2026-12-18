#include <sys/types.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
int main(int argc,char **argv) {
    struct sockaddr_un sa;
    int fd,n=0;
    unsigned char data[32],req[]={1,32};
    if(argc!=2||strlen(argv[1])>=sizeof sa.sun_path) return 2;
    memset(&sa,0,sizeof sa);
    sa.sun_family=AF_UNIX;
    strcpy(sa.sun_path,argv[1]);
    alarm(10);
    fd=socket(AF_UNIX,SOCK_STREAM,0);
    if(fd<0||connect(fd,(struct sockaddr *)&sa,sizeof sa)<0) return 1;
    if(write(fd,req,2)!=2||read(fd,data,1)!=1) return 2;
    if(!data[0]) return 1;
    if(data[0]!=sizeof data) return 2;
    while(n<sizeof data) {
        int got=read(fd,data+n,sizeof data-n);
        if(got<=0) return 2;
        n+=got;
    }
    close(fd);
    puts("EGD local request returned 32 bytes");
    return 0;
}

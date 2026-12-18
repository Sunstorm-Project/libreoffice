#include <sys/types.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/resource.h>
#include <stdio.h>
#include <dirent.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include <stddef.h>
#undef printf
#undef sprintf
extern int printf(const char *,...);
extern int sprintf(char *,const char *,...);
#define CHECK(c) do{if(!(c)){printf("FAIL line=%d errno=%d %s\n",__LINE__,errno,#c);return 1;}}while(0)
#define OVER(c) do{errno=0;CHECK((c)==-1 && errno==EOVERFLOW);}while(0)
int main(void){
 char name[64],linkpath[72],buf[12]={0};
 sprintf(name,"file251-%ld",(long)getpid());sprintf(linkpath,"%s-l",name);
 int fd=open64(name,O_RDWR|O_LARGEFILE|O_CREAT|O_EXCL,0600);
 CHECK(fd>=0);
 CHECK(pwrite64(fd,"abcdef",6,0)==6);
 CHECK(lseek64(fd,0,SEEK_CUR)==0);
 CHECK(pread64(fd,buf,3,2)==3&&!strcmp(buf,"cde"));
 CHECK(lseek64(fd,-2,SEEK_END)==4);
 off64_t tooBig=2147483648LL;
 OVER(lseek64(fd,tooBig,SEEK_SET));
 OVER(lseek64(fd,-tooBig-1,SEEK_CUR));
 OVER(pwrite64(fd,"abc",3,tooBig-1));
 OVER(pread64(fd,buf,1,tooBig));
 OVER(ftruncate64(fd,tooBig));
 OVER(truncate64(name,tooBig));
 struct stat64 st,other;
 CHECK(!stat64(name,&st)&&!fstat64(fd,&other));
 CHECK(st.st_size==6&&st.st_ino==other.st_ino&&st.st_dev==other.st_dev&&st.st_mtime==other.st_mtime&&S_ISREG(st.st_mode));
 CHECK(!symlink(name,linkpath));
 CHECK(!lstat64(linkpath,&other)&&S_ISLNK(other.st_mode));
 CHECK(!stat64(linkpath,&other)&&other.st_ino==st.st_ino);
 CHECK(!unlink(linkpath));
 struct statvfs64 fs,fs2;
 CHECK(!fstatvfs64(fd,&fs)&&!statvfs64(name,&fs2)&&fs.f_bsize>0&&fs.f_blocks==fs2.f_blocks&&fs.f_fsid==fs2.f_fsid);
 CHECK(!ftruncate64(fd,4)&&!close(fd)&&!truncate64(name,3));
 fd=open64(name,O_RDONLY);
 CHECK(fd>=0&&lseek64(fd,0,SEEK_END)==3&&!close(fd));
 FILE *fp=fopen64(name,"r");
 CHECK(fp&&fgetc(fp)=='a'&&ftello64(fp)==1&&!fclose(fp));
 fp=tmpfile64();CHECK(fp&&fputc('x',fp)=='x'&&ftello64(fp)==1&&!fclose(fp));
 DIR *d=opendir(".");
 CHECK(d);
 int found=0;
 struct dirent64 *e;
 errno=0;
 while((e=readdir64(d))){
  if(!strcmp(e->d_name,name)){
   CHECK(e->d_ino==st.st_ino && e->d_reclen>=offsetof(struct dirent64,d_name)+strlen(name)+1);
   found++;
  }
 }
 CHECK(!errno&&found==1&&!closedir(d)&&!unlink(name));
 CHECK(stat64(name,&other)==-1&&errno==ENOENT);
 struct rlimit64 l;
 CHECK(!getrlimit64(RLIMIT_NOFILE,&l)&&l.rlim_cur>0);
 CHECK(!setrlimit64(RLIMIT_NOFILE,&l));
 l.rlim_cur=tooBig;
 OVER(setrlimit64(RLIMIT_NOFILE,&l));
 puts("PASS file251 all 17 interfaces");
 return 0;
}

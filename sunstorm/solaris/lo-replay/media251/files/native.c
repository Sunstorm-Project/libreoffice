#include <sys/types.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/resource.h>
#include <stdio.h>
#include <dirent.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include <pthread.h>
#include "bridge.h"
_Static_assert(sizeof(off_t)==4 && RLIM_INFINITY==0x7fffffff,"2.5.1 ABI");
int b_stat(int method,const char *p,int fd,struct metadata *r){
 struct stat s;
 if((method==2?fstat(fd,&s):method?lstat(p,&s):stat(p,&s))<0)return -1;
 if(s.st_size<0 && S_ISREG(s.st_mode)){errno=EOVERFLOW;return -1;}
 *r=(struct metadata){s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_rdev,
 s.st_uid,s.st_gid,s.st_size,s.st_atim.tv_sec,s.st_atim.tv_nsec,
 s.st_mtim.tv_sec,s.st_mtim.tv_nsec,s.st_ctim.tv_sec,s.st_ctim.tv_nsec,
 s.st_blksize,s.st_blocks,{0}};
 _Static_assert(sizeof(s.st_fstype)==sizeof(r->type),"stat type");
 memcpy(r->type,s.st_fstype,sizeof(r->type));
 return 0;
}
int b_fs(int fd,const char *p,struct fsdata *r){
 struct statvfs s;
 if((p?statvfs(p,&s):fstatvfs(fd,&s))<0)return -1;
 *r=(struct fsdata){s.f_bsize,s.f_frsize,s.f_blocks,s.f_bfree,s.f_bavail,
 s.f_files,s.f_ffree,s.f_favail,s.f_fsid,s.f_flag,s.f_namemax,{0},{0}};
 _Static_assert(sizeof(s.f_basetype)==sizeof(r->type)&&sizeof(s.f_fstr)==sizeof(r->label),"vfs fields");
 memcpy(r->type,s.f_basetype,sizeof(r->type));
 memcpy(r->label,s.f_fstr,sizeof(r->label));
 return 0;
}
int b_limits(int set,int resource,struct limitpair *r){
 if(set){struct rlimit l={r->cur,r->max};return setrlimit(resource,&l);}
 struct rlimit l;
 if(getrlimit(resource,&l)<0)return -1;
 *r=(struct limitpair){l.rlim_cur,l.rlim_max};return 0;
}
static pthread_key_t key;
static pthread_once_t once=PTHREAD_ONCE_INIT;
static int keyerr;
static void initkey(void){keyerr=pthread_key_create(&key,free);}
void *b_entry(void *dir,struct entry *e,unsigned bytes){
 int err=pthread_once(&once,initkey);
 if(err||keyerr){errno=err?err:keyerr;return NULL;}
 void *buf=pthread_getspecific(key);
 if(!buf){
  buf=malloc(bytes);
  if(!buf)return NULL;
  if((err=pthread_setspecific(key,buf))){free(buf);errno=err;return NULL;}
 }
 struct dirent *d=readdir(dir);
 if(!d)return NULL;
 size_t n=strlen(d->d_name);
 if(n>=sizeof(e->name)){errno=EOVERFLOW;return NULL;}
 e->ino=d->d_ino;e->off=d->d_off;memcpy(e->name,d->d_name,n+1);
 return buf;
}
long b_seek(int f,long off,int whence){return lseek(f,off,whence);}
long b_tell(void *fp){return ftell(fp);}
int b_open(const char *p,int flags,unsigned m){return open(p,flags,m);}
void *b_fopen(const char *p,const char *m){return fopen(p,m);}
void *b_tmp(void){return tmpfile();}
int b_trunc(int f,const char *p,long len){return p?truncate(p,len):ftruncate(f,len);}
long b_read(int f,void *p,unsigned n,long off){return pread(f,p,n,off);}
long b_write(int f,const void *p,unsigned n,long off){return pwrite(f,p,n,off);}

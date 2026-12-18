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
#include <stdarg.h>
#include <stddef.h>
#include "bridge.h"
_Static_assert(sizeof(off64_t)==8 && sizeof(long)==4,"Solaris 7 ILP32 LFS");
static int overflow(void){errno=EOVERFLOW;return -1;}
static int stat_impl(int op,const char *path,int f,struct stat64 *s){
 struct metadata m;
 if(!s){errno=EFAULT;return -1;}
 if(b_stat(op,path,f,&m)<0)return -1;
 memset(s,0,sizeof(*s));
 s->st_dev=m.dev;s->st_ino=m.ino;s->st_mode=m.mode;s->st_nlink=m.nlink;
 s->st_rdev=m.rdev;s->st_uid=m.uid;s->st_gid=m.gid;s->st_size=m.size;
 s->st_atim.tv_sec=m.at;s->st_atim.tv_nsec=m.an;
 s->st_mtim.tv_sec=m.mt;s->st_mtim.tv_nsec=m.mn;
 s->st_ctim.tv_sec=m.ct;s->st_ctim.tv_nsec=m.cn;
 s->st_blksize=m.blksize;s->st_blocks=m.blocks;
 memcpy(s->st_fstype,m.type,sizeof(m.type));
 return 0;
}
int stat64(const char *p,struct stat64 *s){return stat_impl(0,p,-1,s);}
int lstat64(const char *p,struct stat64 *s){return stat_impl(1,p,-1,s);}
int fstat64(int f,struct stat64 *s){return stat_impl(2,NULL,f,s);}
static int fs_impl(const char *p,int fd,struct statvfs64 *s){
 struct fsdata m;
 if(!s){errno=EFAULT;return -1;}
 if(b_fs(fd,p,&m)<0)return -1;
 memset(s,0,sizeof(*s));
 s->f_bsize=m.bs;s->f_frsize=m.fr;s->f_blocks=m.total;s->f_bfree=m.free;
 s->f_bavail=m.avail;s->f_files=m.files;s->f_ffree=m.ffree;s->f_favail=m.favail;
 s->f_fsid=m.id;s->f_flag=m.flags;s->f_namemax=m.max;
 memcpy(s->f_basetype,m.type,sizeof(m.type));memcpy(s->f_fstr,m.label,sizeof(m.label));
 return 0;
}
int statvfs64(const char *p,struct statvfs64 *s){return fs_impl(p,-1,s);}
int fstatvfs64(int f,struct statvfs64 *s){return fs_impl(NULL,f,s);}
static rlim64_t widen(unsigned long n){return n==0x7fffffff?RLIM64_INFINITY:n;}
int getrlimit64(int r,struct rlimit64 *l){
 struct limitpair p;
 if(!l){errno=EFAULT;return -1;}
 if(b_limits(0,r,&p)<0)return -1;
 l->rlim_cur=widen(p.cur);l->rlim_max=widen(p.max);return 0;
}
static int narrow(rlim64_t n,unsigned long *out,const struct limitpair *old){
 if(n==RLIM64_INFINITY)*out=0x7fffffff;
 else if(n==RLIM64_SAVED_MAX)*out=old->max;
 else if(n==RLIM64_SAVED_CUR)*out=old->cur;
 else if(n>=0x7fffffff)return overflow();
 else *out=n;
 return 0;
}
int setrlimit64(int r,const struct rlimit64 *l){
 struct limitpair old,p;
 if(!l){errno=EFAULT;return -1;}
 if(b_limits(0,r,&old)<0||narrow(l->rlim_cur,&p.cur,&old)<0||narrow(l->rlim_max,&p.max,&old)<0)return -1;
 return b_limits(1,r,&p);
}
struct dirent64 *readdir64(DIR *dir){
 struct entry e;
 unsigned bytes=(offsetof(struct dirent64,d_name)+sizeof(e.name)+7)&~7U;
 struct dirent64 *d=b_entry(dir,&e,bytes);
 if(!d)return NULL;
 memset(d,0,bytes);
 d->d_ino=e.ino;d->d_off=e.off;
 d->d_reclen=(offsetof(struct dirent64,d_name)+strlen(e.name)+8)&~7U;
 memcpy(d->d_name,e.name,strlen(e.name)+1);return d;
}
int open64(const char *p,int flags,...){
 unsigned mode=0;
 if(flags&O_CREAT){va_list args;va_start(args,flags);mode=va_arg(args,unsigned);va_end(args);}
 return b_open(p,flags&~O_LARGEFILE,mode);
}
FILE *fopen64(const char *p,const char *m){return b_fopen(p,m);}
FILE *tmpfile64(void){return b_tmp();}
off64_t ftello64(FILE *f){return b_tell(f);}
static int fits(off64_t n){return n>=-2147483648LL && n<=2147483647LL;}
off64_t lseek64(int f,off64_t o,int w){return fits(o)?b_seek(f,o,w):overflow();}
int truncate64(const char *p,off64_t n){return fits(n)?b_trunc(-1,p,n):overflow();}
int ftruncate64(int f,off64_t n){return fits(n)?b_trunc(f,NULL,n):overflow();}
ssize_t pread64(int f,void *p,size_t n,off64_t o){return fits(o)&&fits(o+n)?b_read(f,p,n,o):overflow();}
ssize_t pwrite64(int f,const void *p,size_t n,off64_t o){return fits(o)&&fits(o+n)?b_write(f,p,n,o):overflow();}

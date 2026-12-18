/* Internal ILP32 interchange, independent of each OS's padding and LFS types. */
struct metadata {
 unsigned long dev,ino,mode,nlink,rdev;
 long uid,gid,size,at,an,mt,mn,ct,cn,blksize,blocks;
 char type[16];
};
struct fsdata {
 unsigned long bs,fr,total,free,avail,files,ffree,favail,id,flags,max;
 char type[16],label[32];
};
struct limitpair {unsigned long cur,max;};
struct entry { unsigned long ino; long off; char name[256]; };
int b_stat(int,const char*,int,struct metadata*);
int b_fs(int,const char*,struct fsdata*);
int b_limits(int,int,struct limitpair*);
void *b_entry(void*,struct entry*,unsigned);
long b_seek(int,long,int);
long b_tell(void*);
int b_open(const char*,int,unsigned);
void *b_fopen(const char*,const char*);
void *b_tmp(void);
int b_trunc(int,const char*,long);
long b_read(int,void*,unsigned,long);
long b_write(int,const void*,unsigned,long);

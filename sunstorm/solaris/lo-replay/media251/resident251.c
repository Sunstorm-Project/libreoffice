#include <sys/types.h>
#include <sys/procfs.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <unistd.h>
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
static struct entry {dev_t dev;ino_t ino;char name[128];} files[1800];
static int nfiles;
static void inventory(const char *dir){
 DIR *d=opendir(dir); struct dirent *e; char path[512];struct stat st;
 if(!d)return;
 while((e=readdir(d)) && nfiles<1800){
  if(strlen(e->d_name)>=128 || (!strstr(e->d_name,".so")&&!strstr(e->d_name,".bin")))continue;
  sprintf(path,"%s/%s",dir,e->d_name);
  if(!stat(path,&st)){
   files[nfiles].dev=st.st_dev;files[nfiles].ino=st.st_ino;
   strcpy(files[nfiles++].name,e->d_name);
  }
 }
 closedir(d);
}
static const char *label(int fd,prasmap_t *m,prstatus_t *s){
 unsigned long a=(unsigned long)m->pr_vaddr,b=(unsigned long)s->pr_brkbase;
 if(a<b+s->pr_brksize && a+m->pr_npage*m->pr_pagesize>b)return "heap";
 if(m->pr_mflags&MA_STACK)return "stack";
 int obj=ioctl(fd,PIOCOPENM,&m->pr_vaddr);
 if(obj<0)return "unnamed";
 struct stat st;
 int rc=fstat(obj,&st);close(obj);
 if(!rc)for(int i=0;i<nfiles;i++)if(st.st_dev==files[i].dev && st.st_ino==files[i].ino)return files[i].name;
 return "otherfile";
}
static long buf[131072];
int main(int argc,char **argv){
 if(argc!=2)return 1;
 char path[64];sprintf(path,"/proc/%d",atoi(argv[1]));
 int fd=open(path,O_RDONLY);
 if(fd<0){perror(path);return 2;}
 int pd=ioctl(fd,PIOCOPENPD,0);
 if(pd<0){perror("openpd");return 3;}
 prstatus_t st;prpsinfo_t info;
 if(ioctl(fd,PIOCPSINFO,&info)<0||ioctl(fd,PIOCSTATUS,&st)<0)return 4;
 int n=read(pd,buf,sizeof buf);
 if(n<(int)sizeof(prpageheader_t)){perror("pages");return 5;}
 close(pd);
 prpageheader_t *h=(prpageheader_t*)buf;
 char *p=(char*)(h+1),*end=(char*)buf+n;
 printf("rss %ld mappings %lu pages %lu\n",info.pr_rssize*(sysconf(_SC_PAGESIZE)/1024),h->pr_nmap,h->pr_npage);
 inventory("/mnt/pipewake");inventory("/mnt/libreoffice/program");inventory("/usr/lib");inventory("/usr/openwin/lib");inventory("/usr/dt/lib");
 for(unsigned i=0;i<h->pr_nmap;i++){
  if(end-p<(long)sizeof(prasmap_t))return 6;
  prasmap_t *m=(prasmap_t*)p;p+=sizeof *m;
  if(!m->pr_pagesize || m->pr_npage>(unsigned)(end-p))return 7;
  unsigned long resident=0;
  for(unsigned j=0;j<m->pr_npage;j++)if(p[j]&PG_HWMAPPED)resident++;
  if(resident)printf("%s %lx %lu\n",label(fd,m,&st),m->pr_mflags,resident*(m->pr_pagesize/1024));
  p+=(m->pr_npage+3)&~3UL;
 }
 return p!=end;
}

#define _STRUCTURED_PROC 1
#define _LARGEFILE64_SOURCE 1
#include <procfs.h>
#include <sys/stat.h>
#include <unistd.h>
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
static prxmap_t maps[4096];
static struct entry { dev_t dev; unsigned long long ino; char name[128]; } files[2048];
static int nfiles;
static void inventory(const char *dir) {
 DIR *d=opendir(dir);struct dirent *e; char path[512];struct stat64 st;
 if(!d)return;
 while((e=readdir(d)) && nfiles<2048){
  if(!strstr(e->d_name,".so")&&!strstr(e->d_name,".bin")&&!strstr(e->d_name,".ttf"))continue;
  snprintf(path,sizeof path,"%s/%s",dir,e->d_name);
  if(!stat64(path,&st)){
   files[nfiles].dev=st.st_dev;files[nfiles].ino=st.st_ino;
   snprintf(files[nfiles++].name,128,"%s",e->d_name);
  }
 }
 closedir(d);
}
static const char *label(prxmap_t *m,pstatus_t *s) {
 if(m->pr_vaddr<s->pr_brkbase+s->pr_brksize && m->pr_vaddr+m->pr_size>s->pr_brkbase)return "heap";
 if(m->pr_vaddr>=s->pr_stkbase&&m->pr_vaddr-s->pr_stkbase<s->pr_stksize)return "stack";
 for(int j=0;j<nfiles;j++)if(files[j].ino==m->pr_ino&&files[j].dev==m->pr_dev)return files[j].name;
 return *m->pr_mapname?m->pr_mapname:"anon";
}
static int fetch(const char *name,void *buf,int size){
 int fd=open(name,O_RDONLY);if(fd==-1)return -1;
 int bytes=read(fd,buf,size);close(fd);return bytes;
}
int main(int argc,char **argv){
 if(argc!=2)return 1;
 inventory("libreoffice/program");inventory("/usr/lib");inventory("/usr/openwin/lib");inventory("/opt/sst/lib");inventory("libreoffice/share/fonts/truetype");
 char path[100];snprintf(path,sizeof path,"/proc/%d",atoi(argv[1]));
 if(chdir(path))return 2;
 pstatus_t s;psinfo_t ps;long peak=0;
 for(int t=0;t<1;t++){
  if(fetch("psinfo",&ps,sizeof ps)!=sizeof ps||fetch("status",&s,sizeof s)!=sizeof s)break;
  int bytes=fetch("xmap",maps,sizeof maps);
  if(bytes<=0||bytes%sizeof(prxmap_t)||bytes==sizeof maps){perror("xmap");return 3;}
  long a=0,v=0,sh=0,heap=0,cow=0,exe=0;
  for(int i=0;i<bytes/sizeof(prxmap_t);i++){
   prxmap_t *m=&maps[i];int k=m->pr_pagesize/1024;
   const char *id=label(m,&s);
   a+=m->pr_anon*k;v+=m->pr_vnode*k;sh+=(m->pr_ashared+m->pr_vshared)*k;
   if(!strcmp(id,"heap"))heap+=m->pr_anon*k;
   else if(*m->pr_mapname) cow+=m->pr_anon*k;
   if(m->pr_mflags&MA_EXEC)exe+=m->pr_vnode*k;
  }
  printf("sample %d rss %lu anon %ld vnode %ld shared %ld heap %ld fileanon %ld exec %ld\n",t,(unsigned long)ps.pr_rssize,a,v,sh,heap,cow,exe);
  {
   peak=a+v;
   for(int i=0;i<bytes/sizeof(prxmap_t);i++){
    prxmap_t *m=&maps[i];int k=m->pr_pagesize/1024;
    if(m->pr_mflags&MA_EXEC || m->pr_anon+m->pr_vnode)printf("m %d %s %lu %lu %lu\n",t,label(m,&s),m->pr_anon*k,m->pr_vnode*k,(m->pr_vshared+m->pr_ashared)*k);
   }
  }
  fflush(stdout);
 }
 return 0;
}

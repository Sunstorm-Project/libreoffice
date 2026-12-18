#include <sys/link.h>
#include <unistd.h>
/* Only whole file-backed, non-writable pages in the non-PLT RELA table.
   dlopen has completed these relocations. The mapping remains intact. */
static void drop_rela251(void *symbol) {
    Dl_info info;
    Elf32_Ehdr *e;
    Elf32_Phdr *ph;
    unsigned long first=0, size=0, plt=0, step=0, end, page;
    int i;
    if (!dladdr(symbol,&info) || !info.dli_fbase) return;
    e=(Elf32_Ehdr*)info.dli_fbase;
    if (e->e_type!=ET_DYN || e->e_ident[EI_CLASS]!=ELFCLASS32 ||
        e->e_phentsize!=sizeof(*ph) || !e->e_phnum) return;
    ph=(Elf32_Phdr*)((char*)e+e->e_phoff);
    if (ph->p_type!=PT_LOAD || ph->p_vaddr || ph->p_offset ||
        ph->p_flags!=(PF_R|PF_X)) return;
    for (i=0;i<e->e_phnum;i++) if (ph[i].p_type==PT_DYNAMIC) {
        Elf32_Dyn *d=(Elf32_Dyn*)((char*)e+ph[i].p_vaddr);
        unsigned long j;
        for (j=0;j<ph[i].p_filesz/sizeof(*d) && d[j].d_tag!=DT_NULL;j++)
            switch (d[j].d_tag) {
                case DT_RELA: first=d[j].d_un.d_ptr; break;
                case DT_RELASZ: size=d[j].d_un.d_val; break;
                case DT_RELAENT: step=d[j].d_un.d_val; break;
                case DT_JMPREL: plt=d[j].d_un.d_ptr; break;
            }
    }
    if (!first || first>=ph->p_filesz || !size || size>ph->p_filesz-first ||
        step!=sizeof(Elf32_Rela) || size%step || plt<=first) return;
    end=first+size;
    if (end>plt) end=plt;
    page=sysconf(_SC_PAGESIZE);
    if (!page || page>65536 || page&(page-1)) return;
    first=(first+page-1)&~(page-1);
    end &= ~(page-1);
    if (end<=first) return;
    if (madvise((caddr_t)e+first,end-first,MADV_DONTNEED))
        perror("drop251 madvise");
    else fprintf(stderr,"drop251 %s %lx %lu bytes\n",info.dli_fname,first,end-first);
}

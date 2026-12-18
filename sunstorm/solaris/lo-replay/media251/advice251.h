#include <dlfcn.h>
#include <stdio.h>
#include <sys/types.h>
#include <sys/mman.h>
#include <sys/elf.h>
/* Only the first, read-only executable load of the lab's SPARC DSO.
   Solaris may ignore the hint. Compare disk requests and guest CPU. */
static int advise_app(void *sym) {
    Dl_info info;
    Elf32_Ehdr *eh;
    Elf32_Phdr *ph;
    if (!dladdr(sym, &info) || !info.dli_fbase) return 1;
    eh = (Elf32_Ehdr *)info.dli_fbase;
    if (eh->e_type != ET_DYN || eh->e_ident[EI_CLASS] != ELFCLASS32 ||
        !eh->e_phnum || eh->e_phentsize != sizeof(*ph)) return 1;
    ph = (Elf32_Phdr *)((char *)eh + eh->e_phoff);
    if (ph->p_type != PT_LOAD || ph->p_vaddr || ph->p_offset ||
        ph->p_flags != (PF_R|PF_X) || !ph->p_filesz) return 1;
    if (madvise((caddr_t)eh, ph->p_filesz, MADV_RANDOM)) {
        perror("madvise");
        return 1;
    }
    fprintf(stderr,"MADV_RANDOM %s %lu bytes\n", info.dli_fname,
            (unsigned long)ph->p_filesz);
    return 0;
}

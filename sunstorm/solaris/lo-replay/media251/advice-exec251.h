// SPDX-License-Identifier: MPL-2.0
#include <stdlib.h>
#include <stdio.h>
#include <sys/types.h>
#include <sys/elf.h>
#include <sys/mman.h>

/* The resident desktop is ET_EXEC. Its first program header need not be
   PT_LOAD. Never include writable data or a second mapping in this trial. */
static unsigned long load_span251(const Elf32_Ehdr *e, unsigned long base, unsigned int type)
{
    unsigned long length = 0, next = 0xffffffffUL;
    unsigned int i;
    const Elf32_Phdr *ph;
    if (base > 0xfffff000UL || (base & 4095) ||
        e->e_ident[0] != 0x7f || e->e_ident[1] != 'E' ||
        e->e_ident[2] != 'L' || e->e_ident[3] != 'F' ||
        e->e_ident[EI_CLASS] != ELFCLASS32 || e->e_ident[EI_DATA] != ELFDATA2MSB ||
        e->e_machine != EM_SPARC || e->e_type != type ||
        e->e_ehsize != sizeof(*e) || e->e_phentsize != sizeof(*ph) ||
        e->e_phoff < sizeof(*e) || (e->e_phoff & 3) || e->e_phoff > 4096 ||
        e->e_phnum > (4096 - e->e_phoff) / sizeof(*ph))
        return 0;
    ph = (const Elf32_Phdr *)((const char *)e + e->e_phoff);
    for (i = 0; i < e->e_phnum; ++i) {
        if (ph[i].p_type != PT_LOAD) continue;
        if (ph[i].p_offset) {
            if (ph[i].p_vaddr < next) next = ph[i].p_vaddr;
            continue;
        }
        if (length || ph[i].p_vaddr != base || ph[i].p_flags != (PF_R | PF_X) ||
            ph[i].p_filesz != ph[i].p_memsz ||
            ph[i].p_filesz < e->e_phoff + e->e_phnum * sizeof(*ph))
            return 0;
        length = ph[i].p_filesz;
    }
    return next > base && length <= (next & ~4095UL) - base ? length : 0;
}

static unsigned long exec_span251(const Elf32_Ehdr *e, unsigned long base)
{
    return load_span251(e, base, ET_EXEC);
}

extern const unsigned char __ehdr_start[] __attribute__((visibility("hidden")));
static int exec_advice251(void)
{
    const char *mode = getenv("SST251_EXEC_RANDOM");
    unsigned long length;
    if (!mode || (mode[0] == '0' && !mode[1])) return 0;
    if (mode[0] != '1' || mode[1]) return 1;
    length = exec_span251((const Elf32_Ehdr *)__ehdr_start, (unsigned long)__ehdr_start);
    if (!length || madvise((caddr_t)__ehdr_start, length, MADV_RANDOM)) return 1;
    fprintf(stderr, "execAdvice251 %lu\n", length);
    return 0;
}

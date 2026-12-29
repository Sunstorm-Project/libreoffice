# SPDX-License-Identifier: MPL-2.0
"""Exercise the C span selector on a staged big-endian SPARC executable."""
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
with Path(sys.argv[1]).open('rb') as f:
    data = f.read(4096)
header = struct.unpack_from('>16sHH5I6H', data)
offset, count = header[5], header[10]
assert offset == 52 and header[9] == 32 and count <= 126
rows = [struct.unpack_from('>8I',data,offset+32*i) for i in range(count)]
index, = [i for i,p in enumerate(rows) if p[0] == 1 and p[1] == 0]
other = next(i for i,p in enumerate(rows) if p[0] == 1 and p[1])
base, length = rows[index][2], rows[index][4]
assert index and base and length
# Convert the actual first page to host byte order without executing SPARC code.
native = struct.pack('=16sHH5I6H',*header)+b''.join(struct.pack('=8I',*r) for r in rows)
with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    (root/'sys').mkdir()
    (root/'sys/elf.h').write_text("""
#include <stdint.h>
#define EI_CLASS 4
#define EI_DATA 5
#define ELFCLASS32 1
#define ELFDATA2MSB 2
#define EM_SPARC 2
#define ET_EXEC 2
#define ET_DYN 3
#define PT_LOAD 1
#define PF_R 4
#define PF_X 1
typedef struct {
    unsigned char e_ident[16];
    uint16_t e_type,e_machine;
    uint32_t version,entry,e_phoff,shoff,flags;
    uint16_t e_ehsize,e_phentsize,e_phnum,shsize,shnum,shstr;
} Elf32_Ehdr;
typedef struct {
    uint32_t p_type,p_offset,p_vaddr,physical,p_filesz,p_memsz,p_flags,align;
} Elf32_Phdr;
""")
    (root/'test.c').write_text("""
#include <assert.h>
#include "advice-exec251.h"
int main(void) {
    struct {Elf32_Ehdr e; Elf32_Phdr ph[126];} page = {0};
    assert(fread(&page,1,sizeof(page),stdin) == 52+32*COUNT);
    assert(exec_span251(&page.e,BASE) == LENGTH);
    assert(exec_span251(&page.e,BASE+1) == 0);
    assert(exec_span251(&page.e,BASE+4096) == 0);
#define BAD(field, value) do { __typeof__(field) orig = field; field = value; \\
    assert(!exec_span251(&page.e,BASE)); field = orig; } while (0)
    BAD(page.e.e_ident[0],0);
    BAD(page.e.e_ident[EI_DATA],1);
    BAD(page.e.e_type,3);
    BAD(page.e.e_machine,3);
    BAD(page.e.e_phnum,65535);
    BAD(page.e.e_phoff,4096);
    BAD(page.e.e_phoff,53);
    BAD(page.e.e_phentsize,0);
    BAD(page.ph[RX].p_flags,7);
    BAD(page.ph[RX].p_filesz,1);
    BAD(page.ph[RX].p_offset,4096);
    BAD(page.ph[RW].p_vaddr,BASE+LENGTH-1);
    BAD(page.ph[RW].p_offset,0);
    page.ph[RX].p_filesz = page.ph[RX].p_memsz = 0xffffffffU;
    assert(!exec_span251(&page.e,BASE));
}
""")
    (root/'dlfcn.h').write_text("""#pragma once
#define RTLD_LAZY 1
typedef struct { const char *dli_fname; void *dli_fbase; } Dl_info;
""")
    (root/'deps.c').write_text('#include <dlfcn.h>\n#include "check-advice-deps251.c"\n')
    for source in ('test.c','deps.c'):
        subprocess.run(['cc','-Wall','-Wextra','-Werror','-Wno-unused-function','-I.', '-I',str(here),
                        f'-DCOUNT={count}',f'-DBASE={base}',f'-DLENGTH={length}',f'-DRX={index}',f'-DRW={other}',
                        source,'-o','test'],cwd=root,check=True)
        subprocess.run([str(root/'test')],input=native,check=True,stderr=subprocess.PIPE)
print('execAdvice251', length)

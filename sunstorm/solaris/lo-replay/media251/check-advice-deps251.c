// SPDX-License-Identifier: MPL-2.0
// Host calls into the selector using a simulated loader and ELF32 mappings.
#include <assert.h>
#include <string.h>
#include "advice-exec251.h"
static union {
    Elf32_Ehdr eh;
    char data[4096];
} page __attribute__((aligned(4096)));
static const struct { const char *file, *symbol; } expected[] = {
#include "advice-deps251.inc"
};
static int failure;
static unsigned int opens, closes, calls;
static void *scope251(const char *name, int flags)
{
    assert(!name && flags == RTLD_LAZY);
    ++opens;
    return failure == 1 ? NULL : &page;
}
static void *lookup251(void *scope, const char *name)
{
    assert(scope == &page && calls < sizeof(expected)/sizeof(*expected));
    assert(!strcmp(expected[calls].symbol, name));
    return failure == 2 ? NULL : page.data + (failure == 3 ? 2048 : 512);
}
static int identify251(void *address, Dl_info *info)
{
    assert(address);
    info->dli_fname = failure == 4 ? "/wrong.so" : expected[calls].file;
    info->dli_fbase = page.data + (failure == 5);
    return failure != 6;
}
static int hint251(caddr_t address, size_t size, int hint)
{
    assert((void *)address == (void *)&page && size == 2048 && hint == MADV_RANDOM);
    ++calls;
    return failure == 7;
}
static int close251(void *scope)
{
    assert(scope == &page);
    ++closes;
    return failure == 8;
}
#define dlopen scope251
#define dlsym lookup251
#define dladdr identify251
#define madvise hint251
#define dlclose close251
#include "advice-deps251.h"

int main(void)
{
    assert(fread(page.data,1,sizeof(page),stdin) == 52+32*COUNT);
    Elf32_Phdr *ph = (Elf32_Phdr *)(page.data+52);
    page.eh.e_type = ET_DYN;
    ph[RX].p_vaddr = 0;
    ph[RX].p_filesz = ph[RX].p_memsz = 2048;
    unsetenv("SST251_DEP_RANDOM");
    assert(!dependency_advice251());
    setenv("SST251_DEP_RANDOM","0",1);
    assert(!dependency_advice251());
    setenv("SST251_DEP_RANDOM","10",1);
    assert(dependency_advice251() && !opens);
    setenv("SST251_DEP_RANDOM","1",1);
    for (failure=0; failure<=9; ++failure) {
        opens = closes = calls = 0;
        if (failure == 9) ph[RX].p_flags |= 2;
        assert(dependency_advice251() == !!failure);
        assert(opens == 1 && closes == (failure != 1));
        assert(calls == (failure == 0 || failure == 8 ? 9U : failure == 7));
    }
}

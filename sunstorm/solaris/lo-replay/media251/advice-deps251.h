// SPDX-License-Identifier: MPL-2.0
#include <dlfcn.h>
#include <string.h>

/* The main handle searches images already in global scope. Never open
   a library by name or invoke a function in it for this experiment. */
static int dependency_advice251(void)
{
    static const struct { const char *file, *symbol; } targets[] = {
#include "advice-deps251.inc"
    };
    const char *mode = getenv("SST251_DEP_RANDOM");
    void *scope;
    unsigned int i;
    if (!mode || (mode[0] == '0' && !mode[1])) return 0;
    if (mode[0] != '1' || mode[1]) return 1;
    scope = dlopen(NULL, RTLD_LAZY);
    if (!scope) return 1;
    for (i = 0; i < sizeof(targets)/sizeof(targets[0]); ++i) {
        Dl_info info;
        const char *name;
        unsigned long length, base;
        void *symbol = dlsym(scope, targets[i].symbol);
        if (!symbol || !dladdr(symbol, &info) || !info.dli_fbase || !info.dli_fname)
            break;
        name = strrchr(info.dli_fname, '/');
        if (strcmp(name ? name + 1 : info.dli_fname, targets[i].file)) break;
        base = (unsigned long)info.dli_fbase;
        if (base & 4095) break;
        length = load_span251((const Elf32_Ehdr *)base, 0, ET_DYN);
        if (!length || base + length < base ||
            (unsigned long)symbol - base >= length ||
            madvise((caddr_t)base, length, MADV_RANDOM)) break;
        fprintf(stderr, "MADV_RANDOM %s %lu bytes\n", targets[i].file, length);
    }
    if (dlclose(scope)) return 1;
    if (i != sizeof(targets)/sizeof(targets[0])) {
        fprintf(stderr, "module read hint unavailable for %s\n", targets[i].file);
        return 1;
    }
    return 0;
}

extern int sst251_invocation(const char *);
extern int __real_main(int, char **);
#ifdef SST251_RESIDENT_CORE
#include "advice-exec251.h"
#include "advice-deps251.h"
extern void sst_register_core251(void);
extern int __real_soffice_main(void);
#endif
int __wrap_main(int argc, char **argv) {
    if (!argc || sst251_invocation(argv[0]) != 0) return 126;
#ifdef SST251_RESIDENT_CORE
    if (exec_advice251() || dependency_advice251()) {
        fprintf(stderr, "execAdvice251 failed\n");
        return 122;
    }
    sst_register_core251();
#endif
    return __real_main(argc, argv);
}

#include <dlfcn.h>
#include <stdio.h>
/* Solaris 2.5.1 can invoke a desktop C++ initializer before libthread
   has initialized the main thread. Keep the desktop loaded until exit. */
#include <stdlib.h>
#include <thread.h>
#ifdef SST251_ADVICE
#include "advice251.h"
#include "drop-rela251.h"
/* Only inspect dependencies of the already-open desktop. No new dlopen,
   prefetch or lock. A changed or absent export is a missed hint only. */
static void advise_dependencies(void *app) {
    static const char *const anchors[] = {
        "_Znwj", "_ZN3com3sun4star3uno19WeakReferenceHelper5clearEv",
        "ucol_open_78", "u_getVersion_78", "cairo_create", "rtl_allocateMemory",
        "pixman_version", "FcInit", NULL
    };
    const char *const *s;
    for (s=anchors; *s; ++s) {
        void *symbol=dlsym(app,*s);
        if (!symbol || advise_app(symbol))
            fprintf(stderr,"No mapping hint for %s\n", *s);
    }
    (void)dlerror();
}
#endif
int __wrap_soffice_main(void) {
    if (getenv("SST251_CONCURRENCY")) {
        int err = thr_setconcurrency(4);
        fprintf(stderr,"thr_setconcurrency(4) returned %d\n",err);
        if (err) return 123;
    }
#ifdef SST251_RESIDENT_CORE
    return __real_soffice_main();
#else
    void *app = dlopen("libsofficeapp.so", RTLD_LAZY | RTLD_GLOBAL);
    int (*run)(void);
    if (!app) {
        fprintf(stderr, "desktop load failed: %s\n", dlerror());
        return 125;
    }
    run = (int (*)(void))dlsym(app, "soffice_main");
    if (!run) {
        fprintf(stderr, "desktop entry failed: %s\n", dlerror());
        return 124;
    }
#ifdef SST251_ADVICE
    if (getenv("SST251_DROP_RELA")) drop_rela251((void *)run);
    if (getenv("SST251_RANDOM") && advise_app((void *)run)) return 122;
    if (getenv("SST251_DEP_RANDOM")) advise_dependencies(app);
#endif
    return run();
#endif
}

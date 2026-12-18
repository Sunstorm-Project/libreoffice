#include <stdlib.h>
#include "advice251.h"
/* Hint only after a module is loaded naturally. Never force it resident. */
static void __attribute__((constructor)) advise_module(void) {
    const char *enable=getenv("SST251_MODULE_RANDOM");
    if (enable && enable[0]=='1' && !enable[1] && advise_app((void *)advise_module))
        fputs("module read hint unavailable\n",stderr);
}

/* Private SPARC V7 bridge for the packaged office clients only. */
#include <sys/types.h>
#include <synch.h>
#include <dlfcn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <curl/curl.h>

static mutex_t lock = DEFAULTMUTEX;
static const char *const names[] = {
    "curl_easy_init","curl_easy_cleanup","curl_easy_setopt","curl_easy_perform",
    "curl_easy_getinfo","curl_easy_strerror","curl_slist_append","curl_slist_free_all",
    "curl_version_info"
};
#define N (sizeof names / sizeof names[0])
static void *calls[N];
static int loaded;
static const char *unavailable(void) { return "Office transfer provider unavailable"; }
static curl_version_info_data *no_version(void) {
    static curl_version_info_data info = {
        .age=CURLVERSION_FIRST, .version="unavailable", .host="unavailable",
        .ssl_version="unavailable", .libz_version="unavailable"
    };
    return &info;
}
static int failure(void) { return CURLE_FAILED_INIT; }
static void *empty(void) { return NULL; }
static void noop(void) {}
static void *const fallback[N] = {empty,noop,failure,failure,failure,unavailable,empty,noop,no_version};

__attribute__((visibility("hidden"))) void *resolve251(unsigned slot) {
    void *result;
    mutex_lock(&lock);
    if (!loaded) {
        unsigned i;
        void *module=dlopen("libcurl.so.4",RTLD_NOW);
        if (module) {
            for (i=0;i<N;i++) {
                calls[i]=dlsym(module,names[i]);
                if (!calls[i]) break;
            }
            if (i==N) loaded=1; /* keep provider alive for all outstanding handles */
        }
        if (!loaded) {
            const char *why=dlerror();
            fprintf(stderr,"curl251 unavailable %s\n",why ? why : "incomplete provider");
            if (module) dlclose(module);
        } else if (getenv("SST251_CURL_TRACE"))
            fprintf(stderr,"curl251 loaded by %s\n",names[slot]);
    }
    result=loaded ? calls[slot] : fallback[slot];
    mutex_unlock(&lock);
    return result;
}

/* Preserve the caller's register window and stack, including variadic
   setopt/getinfo arguments. Restore the original window in the delay slot. */
#define ENTRY(name,slot) __asm__(".text\n.align 4\n.global " #name "\n.type " #name ",#function\n" #name ":\n" \
 "save %sp,-96,%sp\ncall resolve251\n mov " #slot ",%o0\njmp %o0\n restore\n.size " #name ",.-" #name "\n")
ENTRY(curl_easy_init,0);
ENTRY(curl_easy_cleanup,1);
ENTRY(curl_easy_setopt,2);
ENTRY(curl_easy_perform,3);
ENTRY(curl_easy_getinfo,4);
ENTRY(curl_easy_strerror,5);
ENTRY(curl_slist_append,6);
ENTRY(curl_slist_free_all,7);
ENTRY(curl_version_info,8);

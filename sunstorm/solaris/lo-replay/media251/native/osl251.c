/* Solaris 2.5.1 has no RTLD_DEFAULT and may provide entropy through EGD. */
#include <stddef.h>
#include <dlfcn.h>
#include <stdbool.h>
extern int getentropy(void *, size_t);
bool osl_get_system_random_data(char *p,size_t n) {
    if(!p)return false;
    while(n){
        size_t chunk=n<256?n:256;
        if(getentropy(p,chunk)!=0)return false;
        n-=chunk;p+=chunk;
    }
    return true;
}
extern void *__real_dlsym(void *,const char *);
void *__wrap_dlsym(void *h,const char *name){
    if(h!=(void*)-2) return __real_dlsym(h,name);
    void *global=dlopen(NULL,RTLD_LAZY);
    if(!global)return NULL;
    void *p=__real_dlsym(global,name);
    dlclose(global);
    return p;
}

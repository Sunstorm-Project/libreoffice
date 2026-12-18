#include <stdio.h>
#include <string.h>
#include <sys/time.h>
#include <curl/curl.h>
static size_t consume(char *buf,size_t size,size_t count,void *context) {
    *(size_t *)context += size*count;
    return size*count;
}
int main(int argc,char **argv) {
    int i;
    if (argc==2 && !strcmp(argv[1],"missing")) {
        if (curl_easy_init() || curl_easy_perform(NULL)!=CURLE_FAILED_INIT) return 2;
        puts("missing provider handled");
        return 0;
    }
    for (i=0;i<2;i++) {
        size_t bytes=0;
        char *url=NULL;
        fprintf(stderr,"initializing %d\n",i);
        CURL *h=curl_easy_init();
        fprintf(stderr,"init returned %d\n",!!h);
        struct curl_slist *list;
        if (!h) return 3;
        list=curl_slist_append(NULL,"Accept: */*");
        fprintf(stderr,"list returned %d\n",!!list);
        if (!list || curl_easy_setopt(h,CURLOPT_URL,"invalid251://example.invalid/") ||
            curl_easy_setopt(h,CURLOPT_WRITEFUNCTION,consume) ||
            curl_easy_setopt(h,CURLOPT_WRITEDATA,&bytes) ||
            curl_easy_setopt(h,CURLOPT_TIMEOUT,5L) ) return 5;
        fprintf(stderr,"perform\n");
        CURLcode code=curl_easy_perform(h);
        fprintf(stderr,"perform returned %d\n",code);
        if (code!=CURLE_UNSUPPORTED_PROTOCOL ||
            curl_easy_getinfo(h,CURLINFO_EFFECTIVE_URL,&url) ||
            !url || strcmp(url,"invalid251://example.invalid/") || bytes) return 4;
        printf("pass %d bytes %lu version %s %s\n",i+1,(unsigned long)bytes,
            curl_version_info(CURLVERSION_NOW)->version,curl_easy_strerror(CURLE_OK));
        curl_slist_free_all(list);
        curl_easy_cleanup(h);
    }
    return 0;
}

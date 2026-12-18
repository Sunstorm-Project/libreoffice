/* Private 2.5.1 implementation of the IPv4 parser used by the resolver shim.
   Accept historical one-to-four component, octal and hex numeric forms. */
#include <sys/types.h>
#include <netinet/in.h>
#include <limits.h>
#include <stdlib.h>
#include <ctype.h>
#include <errno.h>
int inet_aton(const char *s, struct in_addr *out) {
    unsigned long addr=0, part;
    unsigned count=0;
    int saved=errno;
    char *end;
    for (;;) {
        if (!isdigit((unsigned char)*s)) goto invalid;
        errno=0;
        part=strtoul(s,&end,0);
        if (errno==ERANGE || end==s) goto invalid;
        if (*end!='.') break;
        if (count==3 || part>255) goto invalid;
        addr |= part << (24-8*count);
        ++count;
        s=end+1;
    }
    while (*end && isspace((unsigned char)*end)) ++end;
    if (*end || part>(0xffffffffUL >> (8*count))) goto invalid;
    out->s_addr=htonl(addr|part);
    errno=saved;
    return 1;
invalid:
    errno=saved;
    return 0;
}

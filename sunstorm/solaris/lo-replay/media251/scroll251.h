#ifndef SST_SCROLL251_H
#define SST_SCROLL251_H
#include <limits.h>
struct Scroll251 {
    int x,y,w,h,horizontal,enabled,min,max,visible,value,line,page;
    unsigned long parent;
    void (*change)(void *,int);
};
/* Motif computes the range in signed ints. Reject invalid dimensions
   or unrepresentable ranges without truncating document coordinates. */
static int scroll_valid251(const struct Scroll251 *s) {
    long long span=(long long)s->max-s->min;
    int width=s->horizontal?s->h:s->w, length=s->horizontal?s->w:s->h;
    return s->parent && span>0 && span<=INT_MAX && s->visible>0 && s->visible<=span &&
        s->value>=s->min && s->value<=s->max-s->visible &&
        s->line>0 && s->page>0 && width>=8 && width<512 && length>3*width && length<=32767;
}
#endif

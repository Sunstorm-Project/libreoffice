#include "wrap251.h"
#include <assert.h>
int main(void) {
    struct slot251 a[]={{30,18,2,0,0},{30,20,0,0,0},{20,18,1,0,0},{25,19,0,0,0},{10,16,2,0,0}};
    assert(wrap251(a,5,117)==38 && a[2].x==70 && a[3].y==0 && a[4].y==22);
    assert(wrap251(a,5,116)==59 && a[2].x==0 && a[2].y==22 && a[3].y==22);
    assert(wrap251(a,5,40)==99 && a[1].x==0 && a[3].x==0);
    assert(wrap251(a,5,117)==38 && a[3].y==0);
    assert(wrap251(a,0,50)==0);
    assert(vertical251(a,5,90)==42 && a[4].x==32 && a[4].y==0);
    assert(a[0].width==30 && a[0].height==18);
    assert(vertical251(a,5,80)==69 && a[2].x==32 && a[3].x==32 && a[4].x==59);
    assert(wrap251(a,5,117)==38 && a[2].x==70);
    return 0;
}

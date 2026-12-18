#include <assert.h>
#include "palette251.h"
int main(void) {
    unsigned i,j;
    for(i=0;i<256;++i) {
        unsigned gray=ui_color251(i,i,i);
        assert(gray<=0xffffff && (gray&255)%17==0);
        for(j=0;j<256;++j) {
            unsigned rgb=ui_color251(i,j,255);
            assert(rgb<=0xffffff && (rgb&255)==255 && (rgb>>16)%51==0 && ((rgb>>8)&255)%51==0);
        }
    }
    assert(ui_color251(174,178,195)==0x9999cc);
    return 0;
}

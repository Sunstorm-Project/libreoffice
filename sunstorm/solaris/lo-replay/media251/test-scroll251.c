#include "scroll251.h"
#include <assert.h>
int main(void) {
    struct Scroll251 s={0,0,16,400,0,1,-10,100,20,80,1,20,1,0};
    assert(scroll_valid251(&s));
    s.value=81; assert(!scroll_valid251(&s));
    s.value=-10; assert(scroll_valid251(&s));
    s.min=INT_MIN; assert(!scroll_valid251(&s));
    s.min=-10; s.visible=0; assert(!scroll_valid251(&s));
    s.visible=110; assert(scroll_valid251(&s));
    s.horizontal=1; assert(!scroll_valid251(&s));
    s.w=600; s.h=16; assert(scroll_valid251(&s));
    s.w=32; assert(!scroll_valid251(&s));
    return 0;
}

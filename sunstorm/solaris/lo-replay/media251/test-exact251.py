"""Exercise the generated upload branch against a three-color X palette."""
from pathlib import Path
import subprocess as sp
p=Path('/tmp/exact251')
s=(p/'surface.c').read_text()
branch=s[s.index('uint32_t rgb = (r << 16) | (g << 8) | b;',s.index('uint32_t last_rgb')):]
branch=branch[:branch.index('dither_adjustment);')+len('dither_adjustment);')]
test=r'''
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
static uint32_t palette[]={0xaeb2c3,0x999999,0xcccccc};
#define _pseudocolor_to_rgb888(v,i) palette[i]
static int cube(int c,int d) {return (c+d/5+25)/51;}
static uint32_t _pseudocolor_from_rgb888_dither(void *v,int r,int g,int b,int d){
    int a=cube(r,d),z=cube(g,d),c=cube(b,d);
    if (a==3 && z==3 && c==4) return 0;
    return a==3 && z==3 && c==3 ? 1 : 2;
}
int main(void){
    void *visual_info=0;
    int phases[]={-8,0,-6,2,4,-4,6,-2,-5,4,-7,1,7,-1,5,-3};
    uint32_t last_rgb=0xffffffffu,flat=0,out_pixel;
    int exact=0,before=0,after=0;
    for(int n=0;n<48;n++){
        int r=174,g=n/16==1?179:178,b=195,dither_adjustment=16*phases[n%16];
        uint32_t old=_pseudocolor_from_rgb888_dither(visual_info,r,g,b,dither_adjustment);
        {BRANCH}
        if(g==179) assert(old==out_pixel);
        else {before|=1<<old;after|=1<<out_pixel;}
    }
    assert(before==7 && after==1);
    puts("CDE sample: 3 colors to 1, nonmatching color unchanged across 16 phases");
}
'''
(p/'test.c').write_text(test.replace('BRANCH',branch))
sp.run(['cc',p/'test.c','-o',p/'test'],check=True)
sp.run([p/'test'],check=True)

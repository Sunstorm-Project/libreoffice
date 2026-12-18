#ifndef PALETTE251_H
#define PALETTE251_H
/* Snap UI fills to Cairo Xlib's 6-level RGB cube or 16-level gray ramp.
   Never apply this to the document surface or its drawing operations. */
static unsigned ui_color251(unsigned r,unsigned g,unsigned b) {
    if(r==g && g==b) return ((r+8)/17)*17*0x010101u;
    return (((r+25)/51*51)<<16) | (((g+25)/51*51)<<8) | ((b+25)/51*51);
}
#endif

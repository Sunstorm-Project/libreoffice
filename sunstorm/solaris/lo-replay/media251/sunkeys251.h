/* Xsun places Sun left bank meanings in group 2. Require both columns.
   Front stays with the window manager. Multi_key belongs to the XIM. */
static unsigned long sun251_key(unsigned long base, unsigned long other) {
    static const unsigned long labels[] = {
        0xff69,0xff66,0x1005ff70,0xff65,0x1005ff71,
        0x1005ff72,0x1005ff73,0x1005ff74,0xff68,0x1005ff75
    };
    if (base==0xff69) return 0xff1b; /* Cancel -> Escape */
    if (base<0xffc8 || base>0xffd1 || labels[base-0xffc8]!=other) return base;
    return base==0xffc8 ? 0xff1b : other;
}

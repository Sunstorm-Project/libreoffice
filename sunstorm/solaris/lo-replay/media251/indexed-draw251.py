"""Generate the Solaris Xlib drawing unit directly from the pinned VCL source."""
from pathlib import Path
import sys


def transform(source):
    def insert(anchor, body):
        nonlocal source
        if source.count(anchor) != 1:
            raise ValueError(anchor)
        source = source.replace(anchor, body + '\n' + anchor)

    insert('void X11CairoSalGraphicsImpl::drawRect(', '#include "indexed-draw251.inc"')
    insert('    mrCairoCommon.drawRect(', '''    if (mrCairoCommon.m_oFillColor
        && (!mrCairoCommon.m_oLineColor || mrCairoCommon.m_oLineColor == mrCairoCommon.m_oFillColor)
        && getenv("SST251_FILL")
        && indexedFill251(mrCairoCommon, mrParent.maX11Common, *mrCairoCommon.m_oFillColor,
                          nX, nY, nWidth, nHeight))
        return;''')
    insert('    mrCairoCommon.drawPixel(mrCairoCommon.m_oLineColor,', '''    if (mrCairoCommon.m_oLineColor && getenv("SST251_FILL")
        && indexedFill251(mrCairoCommon, mrParent.maX11Common, *mrCairoCommon.m_oLineColor,
                          nX, nY, 1, 1))
        return;''')
    insert('    mrCairoCommon.drawPixel(aColor,', '''    if (getenv("SST251_FILL")
        && indexedFill251(mrCairoCommon, mrParent.maX11Common, aColor, nX, nY, 1, 1))
        return;''')
    insert('        source = pSrc->mrCairoCommon.m_pSurface;', '''        if (pSrc->mrParent.m_pVDev && getenv("SST251_XPIXMAP")
            && indexedCopy251(mrCairoCommon, mrParent.maX11Common, pSrc->mrCairoCommon,
                              pSrc->mrParent.maX11Common, rTR, false))
            return;''')
    for rect in ('aTR', 'rTR'):
        insert('    mrCairoCommon.copyBitsCairo('+rect+', source, getAntiAlias());',
               '''    if (source == mrCairoCommon.m_pSurface && getenv("SST251_XSCROLL")
        && indexedCopy251(mrCairoCommon, mrParent.maX11Common, mrCairoCommon,
                          mrParent.maX11Common, '''+rect+''', true))
        return;''')
    return source


if __name__ == '__main__':
    src, dest = map(Path, sys.argv[1:])
    with dest.open('x') as output:
        output.write(transform(src.read_text()))

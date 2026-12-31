# SPDX-License-Identifier: MPL-2.0
"""Keep the palette bound constant for an indexed DIB decode."""
from hashlib import sha256
from pathlib import Path
import subprocess

unit='vcl/source/bitmap/dibtools.cxx'
source='f381e0cd63760d709c9cf915aae8bfed027dd628fbdc3692b2e7d964d4d945aa'


def retain_placement(obj):
    # The archived SPARC order.ld selects this local function by input
    # section. Keep that placement key while retaining the new C++ symbol.
    prefix=b'.text._ZN12_GLOBAL__N_1L20SanitizePaletteIndexEh'
    old=prefix+b'RK13BitmapPalette'
    new=prefix+b't'
    def sections():
        table=subprocess.check_output(['sparc-sun-solaris2.7-objdump','-h',obj])
        return [fields[1] for line in table.splitlines()
                if len(fields:=line.split())>=2 and fields[0].isdigit()]
    before=sections()
    if before.count(new)!=1 or old in before:
        raise ValueError('review the SPARC DIB palette section selector')
    subprocess.run(['sparc-sun-solaris2.7-objcopy','--rename-section',new+b'='+old,obj],check=True)
    if sections()!=[old if name==new else name for name in before]:
        raise ValueError('unexpected DIB section layout')


def transform(text):
    if sha256(text.encode()).hexdigest()!=source:
        raise ValueError('review DIB palette lifetime, formats and index checks')
    start=text.index('BitmapColor SanitizePaletteIndex(')
    end=text.index('bool ImplReadDIBBits(',start)
    stop=text.index('                case 16:',end)
    reader=text[start:end]
    bits=text[end:stop]
    if reader.count('SanitizePaletteIndex(')!=9 or bits.count('SanitizePaletteIndex(')!=3:
        raise ValueError('review indexed DIB loops')
    reader=reader.replace('const BitmapPalette& rPalette','sal_uInt16 nPaletteEntryCount')
    reader=reader.replace('    const sal_uInt16 nPaletteEntryCount = rPalette.GetEntryCount();\n','')
    reader=reader.replace(', rPalette)',', nPaletteEntryCount)')
    bits=bits.replace('        if (bRLE)\n','''        // The source palette is immutable during this decode, including
        // the run-length paths. Short palettes still need per-index checks.
        const sal_uInt16 nPaletteEntryCount = rHeader.nBitCount <= 8 ? rPalette.GetEntryCount() : 0;
        if (bRLE)
''')
    bits=bits.replace('rAcc, rPalette, RLE_4','rAcc, nPaletteEntryCount, RLE_4')
    bits=bits.replace('SanitizePaletteIndex(nIndex, rPalette)','SanitizePaletteIndex(nIndex, nPaletteEntryCount)')
    case=bits.index('                case 8:')
    loop=bits.index('                    for( ; nCount--;',case)
    inner=bits.index('                        for( tools::Long nX',loop)
    bits=bits[:loop]+'''                    // Every byte is a valid index only with a complete
                    // palette. Keep stream checks and row orientation intact.
                    const bool copyIndexes = nPaletteEntryCount == 256 && nWidth > 0
                        && static_cast<sal_uInt64>(nWidth) <= nAlignedWidth
                        && rAcc.GetScanlineFormat() == ScanlineFormat::N8BitPal
                        && rAcc.GetScanlineSize() >= static_cast<sal_uLong>(nWidth);
'''+bits[loop:inner]+'''                        if (copyIndexes)
                        {
                            std::copy_n(pTmp, nWidth, pScanline);
                            continue;
                        }
'''+bits[inner:]
    if 'rPalette' in reader or bits.count('rPalette.GetEntryCount()')!=1:
        raise ValueError('unexpected palette access')
    return text[:start].replace('#include <vcl/dibtools.hxx>','#include <vcl/dibtools.hxx>\n#include <algorithm>') + reader + bits + text[stop:]


def apply(src,root,control):
    target=Path(root)/unit
    original=(Path(src)/unit).read_text()
    trial=transform(original)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('x') as stream:
        stream.write(original if control else trial)

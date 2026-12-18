"""Apply the PDF/A-only color provider trial to a private copy of PDFWriterImpl."""
from pathlib import Path
import sys

src = Path('/src/vcl/source/pdf/pdfwriter_impl.cxx').read_text()
def patch(old, new):
    global src
    if src.count(old) != 1:
        raise ValueError(old)
    src = src.replace(old, new)

patch('#include <lcms2.h>', '#include <osl/module.hxx>\n#include "pdf-profile251.hxx"')
anchor = '    sal_Int32 nOutputIntentObject = emitOutputIntent();'
patch(anchor, anchor+'''
    if (m_nPDFA_Version != 0 && !nOutputIntentObject)
    {
        SAL_WARN("vcl.pdfwriter", "PDF/A output intent could not be written");
        return false;
    }''')
anchor = '    //emit the sRGB standard profile, in ICC format, in a stream, per IEC61966-2.1'
patch(anchor, anchor+'''
    std::vector<unsigned char> aBuffer;
    {
        osl::Module color;
        if (!color.loadRelative(+[](){}, "liblcms2.so.2", SAL_LOADMODULE_NOW)
            || !makeProfile251(aBuffer, [&](const char* name) {
                   return color.getFunctionSymbol(name);
               }))
            return 0;
    }''')
patch('''    cmsHPROFILE hProfile = cmsCreate_sRGBProfile();
    //force ICC profile version 2.1
    cmsSetProfileVersion(hProfile, 2.1);
    cmsUInt32Number nBytesNeeded = 0;
    cmsSaveProfileToMem(hProfile, nullptr, &nBytesNeeded);
    if (!nBytesNeeded)
      return 0;
    std::vector<unsigned char> aBuffer(nBytesNeeded);
    cmsSaveProfileToMem(hProfile, aBuffer.data(), &nBytesNeeded);
    cmsCloseProfile(hProfile);
''', '')
Path(sys.argv[1]).write_text(src)

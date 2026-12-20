"""Exercise upstream verification dispatch with counted context and stream doubles."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

transform = runpy.run_path(str(Path(__file__).with_name('verify-context251.py')))['transform']


def body(src):
    start = src.index('DocumentDigitalSignatures::ImplVerifySignatures(')
    begin = src.index('\n{', start)+2
    end = src.index('    rSignatureHelper.EndMission();', begin)
    return src[begin:end].replace('Sequence<css::security::DocumentSignatureInformation>()', '0')


stub = """
#include <cassert>
#define SAL_WARN_IF(...)
#define SAL_WARN(...)
int mxCtx, eMode, m_sODFVersion, init, visits, verified, flags, UNO_QUERY;
namespace io {struct XInputStream {};}
namespace embed {
struct ElementModes {enum {READ};};
struct StorageFormats {enum {OFOPXML=1};};
}
template<class T> struct Reference {
    bool present;
    bool is() const {return present;}
    void set(Reference r, int) {present=r.present;}
};
using Stream = Reference<io::XInputStream>;
struct SignatureStreamHelper {
    Stream xSignatureStream{};
    int nStorageFormat=0;
    int xSignatureStorage=0;
};
struct DocumentSignatureHelper {
    static SignatureStreamHelper OpenSignatureStream(Stream s, int, int) {
        assert(s.is());
        ++visits;
        if (flags&32) throw 7;
        return {{bool(flags&4)}, int(bool(flags&8)), 0};
    }
};
struct PDFSignatureHelper {
    bool ReadAndVerifySignature(Stream s) {assert(s.is()); verified=1; return true;}
    int GetDocumentSignatureInformations(int) {return verified;}
};
struct XMLSignatureHelper {
    void SetStorage(Stream, int) {}
    void StartMission(int) {assert(init==1);}
    void ReadAndVerifySignature(Stream s) {assert(s.is()); verified=2;}
    void ReadAndVerifySignatureStorage(int) {verified=3;}
};
struct DocumentSignatureManager {
    PDFSignatureHelper pdf;
    XMLSignatureHelper xml;
    DocumentSignatureManager(int,int) {}
    bool init() {++::init; return !(flags&16);}
    int getSecurityContext() {return 0;}
    int getSecurityEnvironment() {return 0;}
    PDFSignatureHelper& getPDFSignatureHelper() {return pdf;}
    XMLSignatureHelper& getSignatureHelper() {return xml;}
};
int run(Stream rxStorage, Stream xSignStream) {
"""
main = """
    return verified;
}
int main() {
    for (flags=0;flags<64;++flags) {
        bool storage=flags&1, supplied=flags&2, found=flags&4, ooxml=flags&8;
        bool absent=flags&16, error=flags&32;
        init=visits=verified=0;
        bool probe=storage && !supplied && (CHANGED || !absent);
        bool raises=probe && error && !absent;
        bool needs=!CHANGED || !storage || supplied || error || found || ooxml;
        int expected=absent ? 0 : !storage ? int(supplied) : (supplied || found) ? 2 : ooxml ? 3 : 0;
        try {
            int result=run({storage},{supplied});
            assert(!raises && result==expected && verified==expected);
        } catch (int i) { assert(raises && i==7 && !verified); }
        assert(visits==int(probe) && init==int(needs));
    }
}
"""
source = Path(sys.argv[1]).read_text()
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder)/'test'
    for changed, text in enumerate((source, transform(source))):
        subprocess.run(['c++', '-std=c++17', '-DCHANGED='+str(changed), '-x', 'c++',
                        '-', '-o', path], input=stub+body(text)+main, text=True, check=True)
        subprocess.run([path], check=True)
        print('candidate' if changed else 'control', '64 dispatch cases passed')

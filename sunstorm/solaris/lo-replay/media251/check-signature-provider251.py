"""Exercise generated SVL dispatch with a recording module adapter on the host."""
from pathlib import Path
import subprocess
import sys
import tempfile

text = Path(sys.argv[1]).read_text()
code = text[text.index('namespace {\nvoid signatureAnchor251()'):
            text.index('bool Signing::Verify(SvStream&')]
probe = r'''
#include <cassert>
#include <string_view>
#include <vector>
#define SAL_LOADMODULE_NOW 1
#define SAL_WARN(a,b) ((void)0)
int attempts, releases, mode, calls;
struct OStringBuffer {};
struct SignatureInformation {};
using Bytes = std::vector<unsigned char>;
struct Signing {
    int m_rSigningContext=1, m_dataBlocks=2, m_aSignTSA=3, m_aSignPassword=4;
    bool Sign(OStringBuffer&);
    static bool Verify(const Bytes&, bool, const Bytes&, SignatureInformation&);
};
bool sst_sign_v1(int a, int b, int c, int d, OStringBuffer&) {
    ++calls;
    return a==1 && b==2 && c==3 && d==4;
}
bool sst_verify_v1(const Bytes& a, bool flag, const Bytes& b, SignatureInformation&) {
    ++calls;
    return flag && a.at(0)==1 && b.at(0)==2;
}
namespace osl {
struct Module {
    bool loadRelative(void(*)(), std::string_view file, int flags) {
        ++attempts;
        assert(file=="libsstsign.so" && flags==1);
        return mode!=0;
    }
    using Fn = void(*)();
    Fn getFunctionSymbol(std::string_view name) {
        if (name=="sst_sign_v1")
            return mode==1 ? nullptr : reinterpret_cast<Fn>(sst_sign_v1);
        assert(name=="sst_verify_v1");
        return mode==2 ? nullptr : reinterpret_cast<Fn>(sst_verify_v1);
    }
    void release() { ++releases; }
};
}
''' + code + r'''
int main() {
    Signing signing;
    SignatureInformation info;
    OStringBuffer buf;
    assert(!attempts);
    for (; mode<3; ++mode) {
        assert(!signing.Sign(buf));
        assert(!Signing::Verify({1}, true, {2}, info));
        assert(!calls && !releases);
    }
    assert(attempts==6);
    assert(Signing::Verify({1}, true, {2}, info));
    assert(!Signing::Verify({1}, false, {2}, info));
    assert(signing.Sign(buf) && signing.Sign(buf));
    assert(calls==4 && releases==1 && attempts==7);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'dispatch'
    subprocess.run(['c++', '-std=c++20', '-x', 'c++', '-', '-o', binary],
                   input=probe, text=True, check=True)
    subprocess.run([binary], check=True)
print('Absent module, missing entry points, retry and repeat dispatch passed')

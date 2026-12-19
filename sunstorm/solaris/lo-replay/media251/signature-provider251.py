"""Move SVL's NSS signing operations into an on-demand library."""
from pathlib import Path
import sys

text = Path(sys.argv[1]).read_text()
out = Path(sys.argv[2])
markers = ['namespace {', 'namespace svl::crypto {',
           'bool Signing::Sign(OStringBuffer& rCMSHexBuffer)',
           'bool Signing::Verify(const std::vector<unsigned char>& aData,',
           'bool Signing::Verify(SvStream& rStream,']
start, ns, sign, check, stream = [text.index(m) for m in markers]
if not start < ns < sign < check < stream or text.count('bool Signing::Verify(') != 2:
    raise ValueError('Review SVL signing entry points')
end = text.index('\n{', check)
header = text[check:end]
export = 'extern "C" SAL_DLLPUBLIC_EXPORT bool '
verify = header.replace('bool Signing::Verify', export+'sst_verify_v1')
api = export+'''sst_sign_v1(
    SigningContext& m_rSigningContext,
    const std::vector<std::pair<const void*, sal_Int32>>& m_dataBlocks,
    const OUString& m_aSignTSA, const OUString& m_aSignPassword,
    OStringBuffer& rCMSHexBuffer)'''
body = text[sign:check]
if body.count('appendHex(') != 2 or 'return Verify(buffer,' not in text[stream:]:
    raise ValueError('Review signature encoding and stream dispatch')
body = body.replace(markers[2], api).replace('appendHex(', 'appendHex251(')
# The merged core keeps appendHex private. Share its source, not its ABI.
helper = text[text.index('void Signing::appendHex(', stream):text.index('bool CertificateOrName::Is()', stream)]
helper = helper.replace('void Signing::appendHex(', 'static void appendHex251(')
provider = text[:ns] + markers[1] + '\n' + helper + body + verify + text[end:stream] + '}\n'
(out/'sign.cxx').write_text(provider)
dispatch = '''
namespace {
void signatureAnchor251() {}
struct Signatures251 {
    decltype(&sst_sign_v1) sign;
    decltype(&sst_verify_v1) verify;
};
struct Missing251 {};
const Signatures251* signatures251() {
    try {
        static const Signatures251 api = [] {
            osl::Module m;
            if (!m.loadRelative(signatureAnchor251, "libsstsign.so", SAL_LOADMODULE_NOW))
                throw Missing251{};
            Signatures251 result{
                reinterpret_cast<decltype(&sst_sign_v1)>(m.getFunctionSymbol("sst_sign_v1")),
                reinterpret_cast<decltype(&sst_verify_v1)>(m.getFunctionSymbol("sst_verify_v1"))};
            if (!result.sign || !result.verify)
                throw Missing251{};
            m.release();
            return result;
        }();
        return &api;
    } catch (const Missing251&) {
        SAL_WARN("svl.crypto", "Cannot load document signature provider libsstsign.so");
        return nullptr;
    }
}
}

bool Signing::Sign(OStringBuffer& buffer)
{
    auto api = signatures251();
    return api && api->sign(m_rSigningContext, m_dataBlocks, m_aSignTSA, m_aSignPassword, buffer);
}
'''
# Retain stream reading, hex helpers and certificate/name tests in SVL.
core = (text[:start] + '#include <osl/module.hxx>\n' + text[ns:sign]
        + api + ';\n' + verify + ';\n' + dispatch + header + '''
{
    auto api = signatures251();
    return api && api->verify(aData, bNonDetached, aSignature, rInformation);
}

''' + text[stream:])
(out/'dispatch.cxx').write_text(core)

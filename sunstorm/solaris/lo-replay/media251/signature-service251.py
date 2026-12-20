"""Delay service construction until the existing verifier needs it."""
from pathlib import Path
from textwrap import indent
import sys


def transform(source):
    start = source.index('SfxObjectShell::GetDocumentSignatureInformation(')
    end = source.index('void SfxObjectShell::SetRememberCurrentSignature', start)
    part = source[start:end]
    factory = part.index('            if ( !xLocSigner.is() )')
    branch = part.index('            if ( bScriptingContent )', factory)
    check = '                    if (HasSignatureStream(GetMedium()->GetZipStorageToSign_Impl()))'
    script = '                aResult = xLocSigner->verifyScriptingContentSignatures('
    pdf = '                    // Create temp file if needed.'
    if (any(part.count(key) != 1 for key in (check, script, pdf,
            'DocumentDigitalSignatures::createWithVersion(', 'if ( !xLocSigner.is() )'))
            or part.count('xLocSigner->verifyDocumentContentSignatures(') != 2
            or part.count('xLocSigner') != 6
            or not branch < part.index(script) < part.index(check) < part.index(pdf)):
        raise ValueError('Review signature service creation and verification branches')
    # Preserve supplied signers, version selection, exception handling and
    # all three verifier calls. Only the unsigned ZIP path skips construction.
    build = part[factory:branch].rstrip()
    body = part[branch:].replace(script, '                ensureSigner251();\n'+script)
    body = body.replace(pdf, '                    ensureSigner251();\n'+pdf)
    begin = body.index(check) + len(check)
    stop = body.index(';', begin) + 1
    if not body[begin:stop].strip().startswith('aResult = xLocSigner->verifyDocumentContentSignatures('):
        raise ValueError('Review ZIP signature check')
    body = (body[:begin] + '\n                    {\n                        ensureSigner251();'
            + body[begin:stop] + '\n                    }' + body[stop:])
    return (source[:start] + part[:factory] + '            auto ensureSigner251 = [&]() {\n'
            + indent(build, '    ') + '\n            };\n\n' + body + source[end:])


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(transform(Path(sys.argv[1]).read_text()))

"""Exercise original and transformed SFX control flow with counted test doubles."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

transform = runpy.run_path(str(Path(__file__).with_name('signature-service251.py')))['transform']


def branch(source):
    start = source.index('SfxObjectShell::GetDocumentSignatureInformation(')
    begin = source.index('        try\n        {', start)
    end = source.index('        catch( css::uno::Exception& )', begin)
    code = source[begin:end]
    def stub(before, after, call):
        nonlocal code
        i = code.index(before)
        j = code.index(after, i) + len(after)
        code = code[:i] + call + code[j:]
    stub('OUString aVersion;', 'aVersion) );', '++created; if (missing) throw 1;')
    stub('aResult = xLocSigner->verifyScriptingContentSignatures(', ';', 'return 1;')
    stub('aResult = xLocSigner->verifyDocumentContentSignatures(', ';', 'return 2;')
    stub('GetMedium()->CreateTempFile(', 'xInputStream);', 'return 3;')
    return (code.replace('!xLocSigner.is()', '!supplied')
                .replace('GetMedium()->GetStorage(false).is()', 'zip')
                .replace('HasSignatureStream(GetMedium()->GetZipStorageToSign_Impl())', 'hasStream'))


source = Path(sys.argv[1]).read_text()
with tempfile.TemporaryDirectory() as tmp:
    for changed, text in enumerate((source, transform(source))):
        program = '''
#include <cassert>
int created;
int check(bool supplied, bool missing, bool bScriptingContent, bool zip, bool hasStream) {
''' + branch(text) + '''
    catch (int) { return -1; }
    return 0;
}
int main() {
    for (int i=0; i<32; ++i) {
        bool supplied=i&1, missing=i&2, script=i&4, zip=i&8, stream=i&16;
        created=0;
        int got=check(supplied,missing,script,zip,stream);
        int expected=script ? 1 : !zip ? 3 : stream ? 2 : 0;
        bool need=!supplied && (!CHANGED || expected);
        assert(created==int(need));
        assert(got==(missing && need ? -1 : expected));
    }
}
'''
        exe = Path(tmp)/'check'
        subprocess.run(['c++', '-std=c++17', '-x', 'c++', '-', '-o', exe,
                        '-DCHANGED='+str(changed)], input=program, text=True, check=True)
        subprocess.run([exe], check=True)
        print('transformed' if changed else 'original', '32 cases passed')

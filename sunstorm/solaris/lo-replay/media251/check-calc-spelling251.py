"""Compare the real EnterHandler2 commit blocks with controlled engine results."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

edit = runpy.run_path(str(Path(__file__).with_name('calc-spelling251.py')))['edit']
before, after = (Path(p).read_text() for p in sys.argv[1:])
if edit(before) != after:
    raise ValueError('unexpected source change')

preamble = r'''
#include <cassert>
#include <string_view>
using sal_uInt32 = unsigned;
using sal_Unicode = char16_t;
struct Text : std::u16string_view {
    using std::u16string_view::u16string_view;
    bool isEmpty() const {return empty();}
};
enum EEControlBits { ONLINESPELLING = 1 };
struct Engine {
    int flags, calls = 0;
    bool errors;
    int GetControlWord() {return flags;}
    void SetControlWord(int f) {flags = f;}
    void CompleteOnlineSpelling() {if (flags & ONLINESPELLING) ++calls;}
    bool HasOnlineSpellErrors() {return calls && errors;}
};
struct SvNumberFormatter {
    bool numeric;
    bool IsNumberFormat(Text, unsigned& format, double&) {assert(format==42); return numeric;}
};
struct ScPatternAttr {unsigned GetNumberFormat(SvNumberFormatter*) const {return 42;}};
struct ScDocument {
    bool pattern;
    SvNumberFormatter fmt;
    ScPatternAttr attr;
    ScDocument& GetViewData() {return *this;}
    ScDocument& GetDocument() {return *this;}
    ScPatternAttr* GetPattern(int,int,int) {return pattern ? &attr : nullptr;}
    SvNumberFormatter* GetFormatTable() {return &fmt;}
};
struct Pos {int Col(){return 0;} int Row(){return 0;} int Tab(){return 0;}} aCursorPos;
'''
preamble += before[before.index('static bool lcl_IsNumber('):before.index('static void lcl_SelectionToEnd(')]


def function(name, source):
    first = source.index('\n', source.index('    const bool bUpdateLayout = mpEditEngine->SetUpdateLayout( true );'))
    last = source.index('    //  After RemoveAdjust,', first)
    return 'bool '+name+'''(Engine* mpEditEngine, ScDocument* pActiveViewSh, Text aString,
                           bool bFormulaMode, bool bModified, bool bForget) {
''' + source[first:last] + '''
    return bModified && !bForget && bSpellErrors;
}
'''


test = r'''
int main() {
    for (int i=0; i<128; ++i) {
        bool online=i&1, errors=i&2, pattern=i&4, numeric=i&8;
        bool formula=i&16, modified=i&32, forget=i&64;
        ScDocument doc{pattern,{numeric},{}};
        for (Text word : {u"",u"21",u"=A1*2",u"1.25",u"mispelt",u"\u00e9",u"21a"}) {
            Engine a{8+online,0,errors}, b=a;
            auto result = control(&a,&doc,word,formula,modified,forget);
            assert(result == candidate(&b,&doc,word,formula,modified,forget));
            bool skip = formula || !modified || forget || (word==u"21" && pattern && numeric);
            assert(b.calls == (online && !skip));
            assert((b.flags & 8) && (b.flags & 1) == (online && !skip));
            // Next StartTable re-applies the current preference.
            b.flags = 8+online;
            candidate(&b,&doc,u"text",false,true,false);
            assert(b.calls == online + (online && !skip));
        }
    }
}
'''
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    src = root/'compare.cxx'
    src.write_text(preamble+function('control', before)+function('candidate', after)+test)
    subprocess.run(['c++', '-std=c++17', '-O1', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', src, '-o', root/'compare'], check=True)
    subprocess.run([root/'compare'], check=True)
    print('896 commit decisions and subsequent text edits passed')

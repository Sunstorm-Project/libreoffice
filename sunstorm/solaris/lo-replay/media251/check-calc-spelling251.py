"""Compare the real EnterHandler2 commit blocks with controlled engine results."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

policy = runpy.run_path(str(Path(__file__).with_name('calc-spelling251.py')))
before, after = (Path(p).read_text() for p in sys.argv[1:])
commit = policy['edit'](before)
live = commit != after
if live and policy['live'](commit) != after:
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
    int paragraphs = 1;
    int GetParagraphCount() {return paragraphs;}
    void SetSpeller(int provider) {assert(provider==1);}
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
    bool online = true;
    bool IsAutoSpell() {return online;}
    ScDocument& GetViewData() {return *this;}
    ScDocument& GetDocument() {return *this;}
    ScPatternAttr* GetPattern(int,int,int) {return pattern ? &attr : nullptr;}
    SvNumberFormatter* GetFormatTable() {return &fmt;}
};
struct Pos {int Col() const {return 0;} int Row() const {return 0;} int Tab() const {return 0;}} aCursorPos;
'''
preamble += before[before.index('static bool lcl_IsNumber('):before.index('static void lcl_SelectionToEnd(')]


if live:
    preamble += r'''
using EditEngine = Engine;
using ScAddress = Pos;
using OUString = Text;
using ScTabViewShell = ScDocument;
namespace LinguMgr {
    int requests = 0;
    int GetSpellChecker() {++requests; return 1;}
}
'''
    preamble += after[after.index('static bool numericCell251('):after.index('void ScInputHandler::UpdateSpellSettings(')]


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
            doc.online=online;
            Engine a{8+online,0,errors && !word.isEmpty()}, b=a;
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
if live:
    test = test.replace('auto result = control', '''
            b.flags = 8;
            syncCellSpell251(b,&doc,aCursorPos,word,formula);
            auto result = control''').replace('bool skip = formula', 'bool skip = word.isEmpty() || formula')
    test = test.replace('    for (int i=0;', '''
    {
        Engine e{8,0,true};
        ScDocument d{true,{true},{}};
        auto update = [&](Text t, bool formula, bool expected, int requests) {
            syncCellSpell251(e,&d,aCursorPos,t,formula);
            assert(e.flags == 8 + expected);
            assert(LinguMgr::requests == requests);
        };
        update(u"",false,false,0);
        update(u"2",false,false,0);
        update(u"21",false,false,0);
        update(u"=A1*2",true,false,0);
        update(u"21a",false,true,1);
        update(u"21ab",false,true,1);
        update(u"=A1",true,false,1);
        update(u"text",false,true,2);
        d.online=false;
        update(u"text",false,false,2);
        d.online=true;
        d.fmt.numeric=false;
        update(u"21",false,true,3);
        d.fmt.numeric=true;
        update(u"21",false,false,3);
        e.paragraphs=2;
        update(u"21",false,true,4);
        e.paragraphs=1;
        update(u"",false,false,4);
        d.fmt.numeric=false;
        assert(candidate(&e,&d,u"corrected",false,true,false));
        assert(LinguMgr::requests==5);
    }
    for (int i=0;''')
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    src = root/'compare.cxx'
    src.write_text(preamble+function('control', before)+function('candidate', after)+test)
    subprocess.run(['c++', '-std=c++17', '-O1', '-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all', src, '-o', root/'compare'], check=True)
    subprocess.run([root/'compare'], check=True)
    print('896 commit decisions and subsequent text edits passed')

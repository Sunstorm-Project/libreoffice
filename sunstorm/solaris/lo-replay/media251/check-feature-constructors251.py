# SPDX-License-Identifier: MPL-2.0
"""Audit startup table rewrites and exercise both host-filter implementations."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from textwrap import indent

ops = runpy.run_path(str(Path(__file__).with_name('feature-constructors251.py')))
src = Path(sys.argv[1])
for path, spec in ops['tables'].items():
    original = (src/path).read_text()
    declaration, name, count = spec
    updated = ops['transform'](original,spec)
    # The exact initializer must survive. Its owner now returns a reference.
    start = original.index(declaration)
    value = original[start:original.index(';',start)+1].removeprefix('static ')
    assert updated.count(indent('static '+value,'    '))==1
    assert updated.count('return '+name+';')==1
    for wrong in (updated,original.replace(declaration,'',1),original+'\n'+name+';\n'):
        try:
            ops['transform'](wrong,spec)
        except ValueError:
            continue
        raise AssertionError(path)
    if name=='g_AllowedHostsRegex':
        controls = original,updated

preamble = r'''
#include <cassert>
#include <regex>
#include <string>
#include <string_view>
struct OUString : std::u16string {
    using std::u16string::basic_string;
    struct Bytes : std::string {
        using std::string::basic_string;
        const char* getStr() const { return c_str(); }
    };
    Bytes toUtf8() const {return Bytes(begin(),end());}
};
struct HostFilter {
    static void setAllowedHostsRegex(const char*);
    static void setAllowedHostsExemptVerifyHost(bool);
    static bool isForbidden(const OUString&);
    static void setExemptVerifyHost(const OUString&);
    static bool isExemptVerifyHost(std::u16string_view);
};
static unsigned int initialized;
static const char* firstPattern() { ++initialized; return ""; }
'''
exercise = r'''
int main() {
    using H=HostFilter;
    assert(initialized==EXPECTED);
    H::setAllowedHostsRegex(nullptr);
    H::setAllowedHostsRegex("");
    assert(!H::isForbidden(u"example"));
    H::setExemptVerifyHost(u"explicit");
    H::setAllowedHostsExemptVerifyHost(true);
    assert(H::isExemptVerifyHost(u"explicit"));
    assert(!H::isExemptVerifyHost(u"example"));
    assert(initialized==EXPECTED);
    H::setAllowedHostsRegex("example[0-9]+");
    assert(initialized==1);
    assert(!H::isForbidden(u"example10"));
    assert(H::isForbidden(u"example"));
    assert(H::isExemptVerifyHost(u"example10"));
    H::setAllowedHostsExemptVerifyHost(false);
    assert(!H::isExemptVerifyHost(u"example10"));
    try { H::setAllowedHostsRegex("["); assert(false); }
    catch (const std::regex_error&) {}
    assert(!H::isForbidden(u"example10"));
    assert(H::isForbidden(u"other"));
    H::setAllowedHostsRegex("other");
    assert(H::isForbidden(u"example10"));
    assert(!H::isForbidden(u"other"));
    H::setAllowedHostsRegex(nullptr);
    assert(!H::isForbidden(u"example10"));
    assert(initialized==1);
}
'''
with TemporaryDirectory() as tmp:
    root=Path(tmp)
    for idx,code in enumerate(controls):
        body = code.split('#include <vector>',1)[1].split('static bool g_AllowedExtRefPathsConfigured',1)[0]
        unit = root/'filter.cxx'
        unit.write_text(preamble+body.replace('g_AllowedHostsRegex("");','g_AllowedHostsRegex(firstPattern());')+exercise)
        subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-O1',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        f'-DEXPECTED={1-idx}',unit,'-o',root/'filter'],check=True)
        subprocess.run([root/'filter'],check=True)
print('Six intact initializers, changed-source rejection and both host policy paths passed')

# Exercise the actual accessors with counted stand-ins. A first request
# must not initialize unrelated state. Setters and readers share one object.
probe = r'''
#include <cassert>
#include <algorithm>
#include <cstdint>
#include <functional>
#include <list>
#include <string>
using UChar32=int32_t;
using namespace std::literals;
static int tags, locales, zones;
struct LanguageTag {
    std::u16string name;
    LanguageTag(std::u16string n, bool check): name(n) {assert(check); ++tags;}
};
struct LanguageAndLocale {LanguageAndLocale(){++locales;}};
struct OUString {OUString(){++zones;}};
'''
for path, specs in ops['optional'].items():
    text = (src/path).read_text()
    updated = ops['specialize'](path,text)
    for decl,key,count in specs:
        getter = 'get'+key.removeprefix('g_')+'251()'
        start = updated.index('static auto& '+getter)
        end = updated.index('\n}',start)+2
        assert updated.count(getter)==count+1
        probe += updated[start:end].replace('_ustr','s')+'\n'
        try:
            ops['specialize'](path,text+'\n'+key+';')
        except ValueError:
            pass
        else:
            raise AssertionError(key)
for mode in ('before','after'):
    text = (src/ops['pairs']).read_text()
    if mode=='after':
        text=ops['specialize'](ops['pairs'],text)
    probe += 'namespace '+mode+' {\n'+text[text.index('struct PairIndices'):text.index('UScriptCode getScript')]
    probe += next(s for s in text.splitlines() if s.endswith('PairIndices gPairIndices;'))+'\n}\n'
probe += r'''
int main() {
    assert(tags==0 && locales==0 && zones==0);
    assert(!getpViewGetter251() && !getpViewSetter251());
    int view=0;
    getpViewSetter251()=[&](int v){view=v;};
    getpViewGetter251()=[&]{return view;};
    getpViewSetter251()(19);
    assert(getpViewGetter251()()==19);
    assert(!getpAnyInputCallback251() && !getpMostUrgentPriorityGetter251());
    assert(!getpFileSaveDialogCallback251());
    getlogNotifierCache251().push_back("one");
    assert(getlogNotifierCache251().front()=="one");
    assert(tags==0 && locales==0 && zones==0);
    auto& tag=getdefaultLanguageTag251();
    assert(tag.name==u"en-US" && tags==1);
    tag.name=u"it-IT";
    assert(getloadLanguageTag251().name==u"en-US" && tags==2);
    assert(getdefaultLanguageTag251().name==u"it-IT" && tags==2);
    assert(locales==0 && zones==0);
    for(int i=0;i<3;++i){ getaLanguageAndLocale251(); getDefaultTimezone251(); }
    assert(locales==1 && zones==1);
    for(int i=0;i<=0x10ffff;++i)
        assert(before::gPairIndices.getPairIndex(i)==after::gPairIndices.getPairIndex(i));
}
'''
with TemporaryDirectory() as tmp:
    exe=Path(tmp)/'features'
    subprocess.run(['c++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=probe,text=True,check=True)
    subprocess.run([exe],check=True)
mime = (src/ops['mime']).read_text()
fixed = ops['specialize'](ops['mime'],mime)
for method,field in [('SetMIMEVersion','MIME-Version'),('SetContentType','Content-Type'),
                     ('SetContentDisposition','Content-Disposition'),
                     ('SetContentTransferEncoding','Content-Transfer-Encoding')]:
    start=fixed.index('void INetMIMEMessage::'+method+' ')
    assert '"'+field+'"' in fixed[start:fixed.index('\n}',start)]
print('Independent Kit state, punctuation lookup and four MIME fields passed')

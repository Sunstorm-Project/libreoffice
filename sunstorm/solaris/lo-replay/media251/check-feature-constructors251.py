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

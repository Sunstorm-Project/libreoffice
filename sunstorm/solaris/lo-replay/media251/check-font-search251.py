# SPDX-License-Identifier: MPL-2.0
"""Compare the actual upstream and generated font searches against host SAL."""
from pathlib import Path
import subprocess
import sys
import tempfile

src, changed, build = map(Path, sys.argv[1:])
lib = build/'instdir_for_build/program'
code = r'''
#include <cassert>
#include <cstdio>
#include <random>
#include <unordered_map>
#include <rtl/ustrbuf.hxx>
#include <rtl/ustring.hxx>
struct FontSelectPattern { OUString maSearchName; };
'''
for directory, space, start in [(src, 'prior', 'static bool toOnlyLowerAsciiOrStrip'),
                                 (changed, 'trial', 'OUString GetEnglishSearchFontName')]:
    names = (directory/'unotools/source/misc/fontdefs.cxx').read_text()
    fonts = (directory/'vcl/source/font/PhysicalFontCollection.cxx').read_text()
    norm = names[names.index(start):names.index('std::u16string_view GetNextFontToken(')]
    metric = fonts[fonts.index('constexpr std::pair<std::u16string_view,', fonts.index('// These are the metric-compatible')):
                   fonts.index('PhysicalFontFamily* PhysicalFontCollection::FindFontFamily(FontSelectPattern&')]
    norm = norm.replace('    OUStringBuffer rName(rInName);', '    ++calls; OUStringBuffer rName(rInName);')
    code += 'namespace '+space+' { unsigned calls;\n'+norm+metric+'}\n'
code += r'''
int main() {
    unsigned checks = 0;
    auto compare = [&](std::u16string_view name) {
        assert(prior::GetEnglishSearchFontName(name) == trial::GetEnglishSearchFontName(name));
        ++checks;
    };
    compare(u"");
    std::u16string probe = u" A-Z; (001) ";
    for (unsigned i=0; i<65536; ++i) {
        probe[2] = probe.back() = static_cast<char16_t>(i);
        compare(probe);
    }
    std::mt19937 random(487);
    for (unsigned i=0; i<4096; ++i) {
        probe.resize(random()%128);
        for (auto& c : probe)
            c = static_cast<char16_t>(random() % (random()%2 ? 128 : 65536));
        compare(probe);
    }
    compare(std::u16string(4096,u'-'));
    auto search = [](const OUString& key, unsigned stop) {
        FontSelectPattern a{key}, b{key};
        prior::calls = trial::calls = 0;
        for (unsigned i=0;;++i) {
            assert(i < 4);
            bool found = prior::FindMetricCompatibleFont_impl(a);
            assert(found == trial::FindMetricCompatibleFont_impl(b));
            assert(a.maSearchName == b.maSearchName && trial::calls == 0);
            if (!found || i == stop) break;
        }
        return prior::calls;
    };
    unsigned tested=0;
    for (auto const& [key, value] : prior::aMetricCompatibleMap) {
        compare(key);
        compare(value);
        auto name = prior::GetEnglishSearchFontName(key);
        for (unsigned stop=0;stop<3;++stop) {
            assert(search(name,stop)>0);
            ++tested;
        }
        assert(search(name+u"0"_ustr,3)==12);
    }
    assert(tested==36 && search(u"unlisted"_ustr,3)==12);
    std::printf("%u normalized names, %u substitution paths, miss 12 -> 0 normalizations\n",checks,tested);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    test = Path(tmp)/'font'
    subprocess.run(['c++','-std=c++20','-O1','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-fno-pie','-no-pie','-DUNX','-DLINUX','-DCPPU_ENV=gcc3','-DLIBO_INTERNAL_ONLY',
                    '-DOSL_DEBUG_LEVEL=0','-I'+str(src/'include'),'-I'+str(build/'config_build'),
                    '-x','c++','-','-L'+str(lib),'-Wl,-rpath,'+str(lib),'-l:libuno_sal.so.3','-o',test],
                   input=code, text=True, check=True)
    subprocess.run([test],check=True)

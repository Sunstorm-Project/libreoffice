# SPDX-License-Identifier: MPL-2.0
"""Compare the generated English path and regular Boost with and without catalogs."""
from pathlib import Path
import os
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parents[1]
recipe = runpy.run_path(str(here/'source-messages.py'))
src, changed, boost = map(Path, sys.argv[1:])
unit = recipe['unit']
original = (src/unit).read_text()
adapted = (changed/unit).read_text()
if recipe['render'](original) != adapted:
    raise ValueError('message replay differs from the compiled source')
for modified in (adapted, original.replace('aCache.find', 'other.find'),
                 original.replace('gen.categories', 'other.categories'),
                 original.replace('bindtextdomain(', 'bind_other_domain(')):
    try:
        recipe['render'](modified)
    except ValueError:
        continue
    raise ValueError('accepted changed message setup')

obj = '  objects/unotools/source/i18n/resmgr.o(.data.rel.ro'
key = obj+'._ZTIN5boost6locale4infoE)\n'
control = '.data.rel.ro : {\n'+key+'}\n'
placed = recipe['order'](control)
if placed != control.replace(key, obj+'.local)\n'+obj+')\n'+key):
    raise ValueError('wrong resource placement')
for altered in (placed, control+key, key, control.replace(key, ''), control.replace(key, '')+key):
    try:
        recipe['order'](altered)
    except ValueError:
        continue
    raise ValueError('accepted stale data order')

# Substitute the caller's path and cache key. Run both generated branches
# and retain the original cache lookup, lifetime and assignment.
start = adapted.index('        auto aFind = aCache.find(sUnique);')
middle = adapted.index('#if defined(ANDROID)', start)
body = adapted.index('        std::string resourceRoot(sPath);', middle)
limit = adapted.index('        return aRet;', body) + len('        return aRet;')
harness = r"""
#include "source-messages251.hxx"
#include <boost/locale.hpp>
#include <boost/version.hpp>
#include <unordered_map>
#include <cassert>
#include <iostream>
#include <filesystem>
using namespace boost::locale;
std::locale create(const std::string& sPath, std::string_view aPrefixName)
{
    static std::unordered_map<std::string, std::locale> aCache;
    const std::string sIdentifier = "en_US.UTF-8";
    auto sUnique = sIdentifier + std::string(aPrefixName);
""" + adapted[start:middle] + adapted[body:limit] + r"""
}
std::locale normal(const std::string& root,const std::string& name) {
    generator gen;
    gen.characters(char_facet_t::char_f);
    gen.categories(category_t::message | category_t::information);
    gen.add_messages_path(root);
    gen.add_messages_domain(name);
    return gen("en_US.UTF-8");
}
int main(int argc,char** argv) {
    assert(argc == 2);
    std::string root(argv[1]);
    const char* id="en_US.UTF-8";
    using MF=message_format<char>;
    assert(!sourceOnly251(id,"uk/ASCII",root));
    assert(!sourceOnly251("de_CH.UTF-8","sw",root));
    assert(!sourceOnly251("qtz.UTF-8","sw",root));
    assert(!sourceOnly251(id,"","/"));
    assert(!sourceOnly251(id,"svx",""));
    assert(!sourceOnly251(id,"svx","relative"));
    for (auto domain : {"sw","sc","sd","svx","vcl"}) {
        assert(sourceOnly251(id,domain,root));
        auto a=normal(root,domain);
        auto b=create(root,domain); assert(b==create(root,domain));
        auto& i=std::use_facet<info>(a);
        auto& j=std::use_facet<info>(b);
        assert(i.language()==j.language() && i.country()==j.country() && i.encoding()==j.encoding()
               && i.utf8()==j.utf8() && i.name()==j.name() && i.variant()==j.variant());
        for (auto d : {domain,"other",""}) {
            assert(std::use_facet<MF>(a).domain(d)==std::use_facet<MF>(b).domain(d));
        }
        for (auto text : {"", "Hello", "Éditer — 東京", "%PRODUCTNAME", "Привет", "عربي"}) {
            auto actual=pgettext("ctx",text,b);
            assert(pgettext("ctx",text,a)==actual && actual==text);
            for (int n : {-3,-1,0,1,2,9,99}) {
                auto many=npgettext("ctx",text,"Çà",n,b);
                assert(npgettext("ctx",text,"Çà",n,a)==many);
            }
        }
    }
    assert(!sourceOnly251(id, std::string("sw\0x",4), root));
    assert(!sourceOnly251(id,"sw",root+char(0)));
    for (const std::string folder : {"en", "en_US"}) {
        std::string path=root+"/"+folder+"/LC_MESSAGES/";
        std::filesystem::create_directories(path);
        auto file=path+folder+".mo";
        std::filesystem::copy_file(root+"/test.mo",file);
        assert(!sourceOnly251(id,folder,root));
        assert(sourceOnly251(id,"sc",root));
        auto translated=create(root,folder);
        assert(pgettext("ctx","Hello",translated)=="Custom");
        std::filesystem::remove(file);
        auto cached=create(root,folder);
        assert(translated==cached && pgettext("ctx","Hello",cached)=="Custom");
    }
    std::filesystem::create_symlink("bad.mo",root+"/en/LC_MESSAGES/bad.mo");
    assert(!sourceOnly251(id,"bad",root));
    std::cout << "English locale, Unicode, plurals, both override paths, cache and lookup error passed\n";
}
"""
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    (root/'check.cxx').write_text(harness)
    subprocess.run(['msgfmt', '-o', root/'test.mo', '-'], check=True, input=br'''
msgid ""
msgstr "Content-Type: text/plain; charset=UTF-8\n"

msgctxt "ctx"
msgid "Hello"
msgstr "Custom"
''')
    subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++20', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-fno-sanitize-recover=all', '-I', here,
                    '-I', boost/'include', root/'check.cxx', '-L', boost/'lib', '-lboost_locale',
                    '-o', root/'check'], check=True)
    result = subprocess.run([root/'check', root], check=True, stderr=subprocess.PIPE,
                            env=dict(os.environ, SST251_PHASE_MARKS='1'))
    if result.stderr.splitlines() != [b'messages251 source=1']*5+[b'messages251 source=0']*2:
        raise ValueError(result.stderr)

# SPDX-License-Identifier: MPL-2.0
"""Validate generated startup tables using unmodified LibreOffice entries."""
from pathlib import Path
import os
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
code = runpy.run_path(str(root/'startup-tables.py'))
src, changed = map(Path, sys.argv[1:])
font, xml, families = code['units']
for file, render in code['units'].items():
    original = (src/file).read_text()
    generated = (changed/file).read_text()
    if render(original) != generated:
        raise ValueError(('unmatched overlay', file))
    key = {font: 'FontNameDictionary', xml: 'mapTokenToNamespace(', families: 'aMetricCompatibleMap'}[file]
    for invalid in (generated, original.replace(key, 'other', 1)):
        try:
            render(invalid)
        except ValueError:
            continue
        raise ValueError(('accepted source change', file))

def section(text):
    return text[text.index('void SvXMLImport::initializeNamespaceMaps()'):
                text.index('void SvXMLImport::registerNamespaces()')]


old, new = (section((d/xml).read_text()) for d in (src, changed))
calls = re.findall(r'mapTokenToNamespace\(\s*(XML_\w+),\s*(XML_\w+),\s*(XML_\w+)\s*\);', old)
records = re.findall(r'\{ (XML_\w+), (XML_\w+), (XML_\w+) \},', new)
if (calls != records or len(calls) != 78 or
        old[:old.index('    mapTokenToNamespace(')] != new[:new.index('    static constexpr')] or
        new.count('mapTokenToNamespace(entry.token, entry.prefix, entry.uri);') != 1):
    raise ValueError('XML registration changed')

aliases = (src/font).read_text().split('static FontNameDictionary const aDictionary = {')[1]
aliases = aliases[:aliases.index('};')].replace('_ustr', '')
# Preserve source order, including conflicting duplicates. Use the original
# literals independently of the generator's decoder and offset arithmetic.
aliases = re.sub(r',\s*"([a-z0-9]+)"', r', u"\1"', aliases)
actual = (changed/font).read_text()
actual = actual[actual.index('        static constexpr char16_t names[]'):
                actual.index('\n    }\n\n    return rNameStr;')]
harness = r"""
#include <cassert>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
using OUString=std::u16string;
using sal_uInt16=unsigned short;
using Pair=std::pair<OUString,OUString>;
const Pair reference[] = {
""" + aliases + r"""};
OUString lookup(const OUString& rNameStr) {
""" + actual + r"""
    return rNameStr;
}
int main() {
    std::unordered_map<OUString,OUString> dict;
    for (auto& item: reference) dict.insert(item);
    assert(std::size(reference)==155 && dict.size()==153);
    auto check=[&](const OUString& k){
        auto pos=dict.find(k);
        assert(lookup(k)==(pos==dict.end()?k:pos->second));
    };
    assert(lookup(u"\u65B9\u6B63\u9ED1\u4F53")==u"fzhei");
    assert(lookup(u"\u65B9\u6B63\u6977\u4F53")==u"fzkai");
    for (const auto& pair: reference) {
        const auto& key=pair.first;
        check(key);
        check(key+u"0");
        check(key+OUString(1,0));
        for (size_t i=0;i<key.size();++i) {
            check(key.substr(0,i));
            auto alt=key;
            alt[i]^=1;
            check(alt);
        }
    }
    check(u"");
    check(u"Times New Roman");
    check(u"\uffff");
    check(u"\U0001f4d6");
}
"""
with TemporaryDirectory() as work:
    path=Path(work)
    (path/'table.cxx').write_text(harness)
    subprocess.run([os.environ.get('CXX','c++'), '-std=c++20', '-Wall', '-Wextra', '-Werror',
                    '-fsanitize=address,undefined', '-fno-sanitize-recover=all',
                    path/'table.cxx', '-o', path/'table'], check=True)
    subprocess.run([path/'table'], check=True)
print('155 aliases, 153 keys, two conflicts, near misses and 78 XML registrations passed')

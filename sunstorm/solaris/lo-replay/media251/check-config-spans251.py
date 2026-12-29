# SPDX-License-Identifier: MPL-2.0
"""Differential replay of the old and new mapped XML admission loops."""
from pathlib import Path
import re
import subprocess


def scan(header, schema, label):
    text = header.read_text()
    offset = text.index('Span '+('schema251' if schema else 'record251')+'(')
    start = text.index('        int depth = 0;', offset)
    if not schema and label == 'current0':
        start = text.index('        if (label)', offset)
    end = text.index('        if (depth)', start)
    code = text[start:end].replace('tag.starts_with(', 'prefix(tag,')
    return f'bool {label}(std::string_view body, bool nested, bool* label=nullptr) {{\n'+code+'return depth == 0;\n}\n'


def check(src, root, registry):
    code = r'''
#include <iostream>
#include <string>
#include <cassert>
#include <string_view>
long comparisons;
bool prefix(std::string_view tag,std::string_view key) {
    ++comparisons;
    return tag.starts_with(key);
}
'''
    for which, folder in [('old',src),('current',root)]:
        for schema in [True,False]:
            code += scan(folder/'xmlreader/xmlreader.hxx', schema, which+str(int(schema)))
    code += r'''
long before, after;
void compare(std::string_view s, int mode, bool valid=false) {
    comparisons=0;
    bool a=(mode==1 ? old1 : old0)(s,mode==2,nullptr);
    if (valid) { assert(a); before+=comparisons; }
    comparisons=0;
    bool label=true;
    bool b=(mode==1 ? current1 : current0)(s,mode==2,&label);
    long saved=comparisons;
    if (b && mode!=1) {
        assert(label == (s.starts_with("<prop oor:name=\"UIName\"") && s.find("<prop",1)==s.npos));
        bool disabled=false;
        assert(current0(s,mode==2,&disabled) && !disabled);
    }
    if (valid) after+=saved;
    assert(a==b);
}
int main() {
    int mode, size, count=0;
    while (std::cin>>mode>>size) {
        assert(std::cin.get()==' ');
        std::string s(size,' ');
        assert(std::cin.read(s.data(),size));
        compare(s,mode,true);
        ++count;
    }
    assert(count && after < before);
    std::cout<<count<<" mapped bodies, prefix checks "<<before<<" -> "<<after<<std::endl;
    for (std::string s: {"<prop oor:name=\"UIName\">","<prop oor:name=\"UIName\"><propX","<group </group>","<prop </prop>","<value/>","<value></value>",
                         "<it/>","<it></it>","<node </node>","<!","<?","</nodeX","<node!"}) {
        for (int m=0; m<3; ++m) {
            for (unsigned i=0; i<=s.size(); ++i) compare(std::string_view(s).substr(0,i),m);
            for (auto& c:s) {
                auto old=c;
                for (int i=0; i<256; ++i) { c=char(i); compare(s,m); }
                c=old;
            }
        }
    }
}
'''
    exe = root/'spans'
    subprocess.run(['clang++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    rows = []
    for path in sorted(registry.rglob('*')):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        for m in re.finditer(rb'sst-(branch|fields|mode|factory|default)251="([0-9]+)[^"]*">',raw):
            mode = {b'branch':1,b'default':2}.get(m[1],0)
            end = m.end()+int(m[2])
            assert raw.startswith(b'</group>' if mode==1 else b'</node>',end)
            rows.append(str(mode).encode()+b' '+m[2]+b' '+raw[m.end():end])
    assert len(rows)==994
    subprocess.run([exe],input=b''.join(rows),check=True)

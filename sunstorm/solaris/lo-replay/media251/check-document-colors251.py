# SPDX-License-Identifier: MPL-2.0
"""Verify the generated scanner against the independently installed palettes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import runpy
import subprocess
import sys

api = runpy.run_path(str(Path(__file__).with_name('document-colors251.py')))
src,installed = map(Path,sys.argv[1:])
fixture = r'''
#include <cassert>
#include <fstream>
#include <string>
#include <vector>
using OString=std::string;
struct OUString { static std::string fromUtf8(const char* s){return s;} };
using Color=std::string;
namespace color {
    bool createFromString(OString s,Color& c) { c=s; return true; }
}
namespace model {
    struct ColorSet {
        std::string value;
        ColorSet(std::string s):value(s){}
        void add(std::string_view name,Color c){value+=' ';value+=name;value+=c;}
    };
}
struct Scanner {
    static std::string_view getThemeColor(std::string_view key){return key;}
    std::vector<model::ColorSet> mrColorSets;
'''
test = r'''
};
int main(int argc,char**argv){
    Scanner scanner;
    for(int j=1;j<argc;j+=2){
        std::ifstream f(argv[j], std::ios::binary);
        std::string raw((std::istreambuf_iterator<char>(f)),{});
        assert(scanner.packagedColors251(raw));
        assert(scanner.mrColorSets.back().value==argv[j+1]);
        auto n=scanner.mrColorSets.size();
        for(char& ch:raw){
            ch^=1;
            assert(!scanner.packagedColors251(raw));
            ch^=1;
        }
        assert(!scanner.packagedColors251(raw+" "));
        assert(!scanner.packagedColors251(raw.substr(1)));
        assert(scanner.mrColorSets.size()==n);
    }
}
'''
with TemporaryDirectory() as folder:
    root=Path(folder)
    api['apply'](src,root,False)
    text=(root/api['unit']).read_text()
    reader=text[text.index('    bool packagedColors251'):text.index('    bool addResource(')]
    assert text.index('aFileStream.Seek(0)')<text.index('aWalker.open(')
    case=root/'test.cxx'
    case.write_text(fixture+reader+test)
    args=[]
    for path in sorted(installed.glob('*.theme')):
        tree=ET.parse(path).getroot()
        expected=[tree.attrib['name'],*[c.attrib['name']+c.attrib['color'] for c in tree[0]]]
        args.extend([path,' '.join(expected)])
    assert len(args)==14
    subprocess.run(['c++','-std=c++20',case,'-o',root/'test'],check=True)
    subprocess.run([root/'test',*args],check=True)
print('Seven installed palettes, all 84 entries and same-size mutations passed')

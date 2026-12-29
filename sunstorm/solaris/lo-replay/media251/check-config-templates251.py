# SPDX-License-Identifier: MPL-2.0
"""Compose the registry recipes, then exercise generated lookups with a mock directory."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


def fragment(file, start, end):
    text = file.read_text()
    i = text.index(start)
    return text[i:text.index(end, i)]


def replay(root, registry):
    records = []
    for path in sorted(registry.rglob('*.xcd')):
        raw = path.read_bytes()
        if b'sst-fields251' in raw:
            for node in ET.fromstring(raw).findall('.//node[@sst-fields251]'):
                records.append('T' if node.attrib['sst-fields251'].count(':') == 6 else 'F')
    assert records.count('T') == 185 and records.count('F') == 481
    code = r'''
#include <cassert>
#include <iostream>
#include <map>
#include <optional>
#include <string>
struct OUString: std::u16string {
    using std::u16string::basic_string;
    int indexOf(char c) const { auto n=find(c); return n==npos ? -1 : int(n); }
    auto getLength() const { return size(); }
    bool endsWith(const char*) const { return ends_with(u".tree251"); }
};
int probes=0, calls=0, loads=0;
OUString name251(std::u16string_view s) { ++probes; return OUString(s); }
struct Directory {
    int value=1;
    int findNode(int layer,const OUString&) const { ++calls; return layer ? value : 0; }
};
struct Data {
    Directory templates;
''' + fragment(root/'data.hxx','private:\n    std::map<OUString,std::pair<OUString,int>>','    void ensure251(') + '''
    int lookup(int layer, const OUString& fullName) const {
''' + fragment(root/'data.cxx','    // Only remember absence','\n}') + '''
    }
    bool fail=false;
    void ensure251(const OUString* key) {
        ++loads;
        auto entry=editPending251().extract(*key);
        if (fail) {
            lookup(1,u"A:T");
            editPending251().insert(std::move(entry));
            throw 42;
        }
        ++templates.value;
    }
};
int parses=0, checks=0;
namespace xmldata {
OUString parseTemplateReference(OUString c,bool explicitType,const OUString& type,const OUString* def) {
    ++parses;
    if (!explicitType) return *def;
    c+=u":";
    c+=type;
    return c;
}
}
struct Set {
    OUString name;
    const OUString& getDefaultTemplateName() const { return name; }
    bool isValidTemplate(const OUString& s) const { ++checks; return s==name || s==u"B:T"; }
};
int selectRow(Data& data, Set* set, bool hasNodeType=false, std::optional<OUString> component={}) {
    OUString componentName_=u"A", nodeType=u"T";
''' + fragment(root/'xcuparser.cxx','    OUString explicitTemplate251;', '        throw css::uno::RuntimeException') + '''
        return -1;
    }
    return data.lookup(1,templateName);
}
int main() {
    Data data;
    data.editPending251()[u"B"].first=u"B.tree251";
    Set filter{u"org.openoffice.TypeDetection.Filter:Filter"};
    Set type{u"org.openoffice.TypeDetection.Types:Type"};
    char c, last=0;
    int runs=0;
    while (std::cin>>c) {
        runs+=last!=c;
        last=c;
        assert(selectRow(data,c=='T'? &type:&filter)==1);
    }
    assert(probes==runs && calls==666 && loads==0 && parses==0 && checks==0);
    std::cout<<calls<<" template lookups, "<<probes<<" pending schema probes"<<std::endl;
    Set a{u"A:T"};
    assert(selectRow(data,&a,true)==1);
    assert(selectRow(data,&a,true,OUString())==-1);
    assert(selectRow(data,&a,false,OUString(u"B"))==1 && !loads);
    assert(selectRow(data,&a,true,OUString(u"B"))==2 && loads==1);
    data.editPending251()[u"C"].first=u"C.optional";
    assert(selectRow(data,&a)==2);
    assert(!data.lookup(0,u"A:T"));
    data.templates.value=7;
    assert(selectRow(data,&a)==7);
    data.editPending251()[u"A"].first=u"A.tree251";
    data.fail=true;
    try { selectRow(data,&a); assert(false); } catch(int e) { assert(e==42); }
    data.fail=false;
    assert(selectRow(data,&a)==8 && loads==3);
    assert(checks==3 && parses==3);
}
'''
    exe = root/'probe'
    subprocess.run(['clang++','-std=c++20','-O1','-fsanitize=address,undefined',
                    '-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],input=''.join(records),text=True,check=True)


src, registry = map(Path,sys.argv[1:])
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    for file in src.iterdir():
        if file.suffix in ('.hxx','.cxx','.inc'):
            shutil.copyfile(file,root/file.name)
    shutil.copytree(src/'xmlreader',root/'xmlreader')
    for step in ('leaves','reader','records','children','templates','spans'):
        subprocess.run([sys.executable,'-IB',Path(__file__).with_name('config-'+step+'251.py'),root],check=True)
    subprocess.run([sys.executable,'-IB',Path(__file__).with_name('registry-common251.py'),
                    root,registry/'main.xcd'],check=True)
    subprocess.run([sys.executable,'-IB',Path(__file__).with_name('check-member-directory251.py'),
                    root,'--leaves',registry],check=True)
    replay(root,registry)
    import runpy
    runpy.run_path(str(Path(__file__).with_name("check-config-spans251.py")))["check"](src,root,registry)

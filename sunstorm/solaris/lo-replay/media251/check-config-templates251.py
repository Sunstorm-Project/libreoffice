# SPDX-License-Identifier: MPL-2.0
"""Compose the registry recipes, then exercise generated lookups with a mock directory."""
from pathlib import Path
import shutil
import re
import subprocess
import sys
import tempfile
from xml.etree import ElementTree as ET


def fragment(file, start, end):
    text = file.read_text()
    i = text.index(start)
    return text[i:text.index(end, i)]


def check_files(src,root,registry):
    source = root/'components.cxx'
    text = source.read_text()
    assert 'lazy.getNextItem' not in text
    assert text.count('parseXcdFiles(layer, url, &files);') == 1
    assert text.count('deferSet251(st,') == 9 and text.count('st.fileURL()') == 1 and text.count('st.pending(') == 4
    assert text.index('resolveFile251(path,entry.key())') < text.index('editPending251().insert(std::move(entry))')
    code = Path(__file__).with_name('check-config-files251.cxx').read_text()
    code = code.replace('@ENTRY@',fragment(root/'components.hxx','    struct RegistryFile251 {','    void parseXcdFiles('))
    previous = (src/'components.cxx').read_text()
    names = re.findall(r'key=="(org\.openoffice\.[^"]+)"',previous)
    assert len(names)==57
    for token, allow in [('TREE',names[:43]),('OPTIONAL',names[43:])]:
        code = code.replace('@'+token+'@',','.join('u"'+n+'"' for n in allow))
    code = code.replace('@RESOLVE@',fragment(source,'static bool registered251(', 'void Data::ensure251('))
    scan = text[text.index('void Components::parseXcdFiles('):]
    code = code.replace('@SCAN@',scan[scan.index('        OUString file(stat.getFileName());'):
                                      scan.index('        if (stat.getFileType() !=')])
    # Use the real extraction and exception boundaries. Replace only the
    # trace and provider calls with a reentrant loader that can fail.
    ensure = fragment(source,'void Data::ensure251(', 'void Components::parseXcsXcuLayer(')
    ensure = ensure[:ensure.index('        if (std::getenv')] + ensure[ensure.index('        try {'):]
    ensure = (ensure[:ensure.index('            if (url.endsWith')] +
              '            load(entry.key(), url, layer);\n' + ensure[ensure.index('        } catch (...)'):])
    code = code.replace('@ENSURE@',ensure)
    binary = root/'check-files'
    subprocess.run(['clang++','-std=c++20','-Wall','-Werror','-O1','-fsanitize=address,undefined',
                    '-fno-sanitize-recover=all','-x','c++','-','-o',binary],input=code,text=True,check=True)
    subprocess.run([binary],input=''.join(f.name+'\n' for f in sorted(registry.iterdir())),text=True,check=True)


def replay(root, registry):
    records = []
    for path in sorted(registry.rglob('*.xcd')):
        raw = path.read_bytes()
        if b'sst-fields251' in raw:
            for parent in ET.fromstring(raw).iter():
                if parent.find('node[@sst-fields251]') is None:
                    continue
                assert all('sst-fields251' in child.attrib for child in parent)
                records.extend('T' if node.attrib['sst-fields251'].count(':') == 6 else 'F'
                               for node in parent)
                records.append('|')
    assert records.count('T') == 185 and records.count('F') == 481 and records.count('|') == 30
    source = root/'xcuparser.cxx'
    lookup = fragment(source, '    bool const mapped251', '    if (!tmpl.is())')
    lookup = lookup.replace('rtl::Reference<Node> tmpl;', 'Ref tmpl;').replace(
        'data_.getTemplate(valueParser_.getLayer(),', 'data.lookup(1,')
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
struct Ref {
    int value=0;
    Ref(int v=0):value(v){}
    void clear(){ value=0; }
};
Ref siblingTemplate251_;
Set* siblingSet251_=nullptr;
void closeFrame(Set* set) {
    struct { struct { Set* p; Set* get() {return p;} } node; } frame{{set}};
''' + fragment(source,'    if (siblingSet251_ && frame.node.get()', '    if (frame.insert)') + '''
}
int selectRow(Data& data, Set* set, bool hasNodeType=false, std::optional<OUString> component={},
              int size251=0, bool deferred=false, bool trackPath_=false) {
    OUString componentName_=u"A", nodeType=u"T";
''' + fragment(root/'xcuparser.cxx','    OUString explicitTemplate251;', '        throw css::uno::RuntimeException') + '''
        return -1;
    }
''' + lookup + '''
    int value=tmpl.value;
    if (value && deferred) {
''' + fragment(source, '        if (mapped251) {', '        return;') + '''
    }
    return value;
}
int main() {
    Data data;
    data.editPending251()[u"B"].first=u"B.tree251";
    Set filter{u"org.openoffice.TypeDetection.Filter:Filter"};
    Set type{u"org.openoffice.TypeDetection.Types:Type"};
    char c, last=0;
    int runs=0;
    Set* parent=nullptr;
    while (std::cin>>c) {
        if (c=='|') {
            closeFrame(parent);
            assert(!siblingSet251_ && !siblingTemplate251_.value);
            parent=nullptr;
            continue;
        }
        runs+=last!=c;
        last=c;
        Set* next=c=='T'? &type:&filter;
        assert(!parent || parent==next);
        parent=next;
        assert(selectRow(data,parent,false,{},100,true)==1);
        closeFrame(nullptr);
    }
    assert(probes==runs && calls==30 && loads==0 && parses==0 && checks==0);
    std::cout<<"666 mapped records, "<<calls<<" template lookups, "<<probes<<" pending schema probes"<<std::endl;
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
    auto row=[&] { return selectRow(data,&a,false,{},5,true); };
    assert(row()==8);
    data.templates.value=9;
    assert(selectRow(data,&a,true,{},5,true)==9 && !siblingSet251_);
    assert(row()==9);
    data.templates.value=10;
    assert(selectRow(data,&a)==10 && !siblingSet251_);
    assert(row()==10);
    assert(selectRow(data,&a,false,{},5,false)==10 && !siblingSet251_);
    data.templates.value=11;
    assert(row()==11);
    closeFrame(&a);
    data.templates.value=12;
    assert(row()==12);
    data.templates.value=13;
    assert(selectRow(data,&a,false,{},5,false,true)==13 && !siblingSet251_);
    assert(row()==13);
    data.templates.value=0;
    assert(!selectRow(data,&type,false,{},5,true) && !siblingSet251_);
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
    for step in ('leaves','reader','records','children','templates','spans','files'):
        subprocess.run([sys.executable,'-IB',Path(__file__).with_name('config-'+step+'251.py'),root],check=True)
    subprocess.run([sys.executable,'-IB',Path(__file__).with_name('registry-common251.py'),
                    root,registry/'main.xcd'],check=True)
    subprocess.run([sys.executable,'-IB',Path(__file__).with_name('check-member-directory251.py'),
                    root,'--leaves',registry],check=True)
    check_files(src,root,registry)
    replay(root,registry)
    import runpy
    runpy.run_path(str(Path(__file__).with_name("check-config-spans251.py")))["check"](src,root,registry)

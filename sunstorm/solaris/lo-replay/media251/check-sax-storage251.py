"""Compare live SAX attribute storage with the pre-change synchronous parser."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

mod = runpy.run_path(str(Path(__file__).resolve().parents[1]/'xml-stream.py'))
root = Path(sys.argv[1])
attrs = (root/mod['attributes']).read_text()
parser = (root/mod['parser']).read_text()
stub = r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <stack>
#include <string>
#include <vector>
using sal_Int32=int;
using sal_uInt32=unsigned;
constexpr auto SAL_MAX_INT32=INT32_MAX;
namespace o3tl { unsigned make_unsigned(int n) {return unsigned(n);} }
namespace sax_fastparser {struct FastTokenHandlerBase {};}
struct FastAttributeList {
    char* mpChunk;
    int mnChunkLength;
    std::vector<int> maAttributeValues, maAttributeTokens;
    std::vector<std::string> maUnknownAttributes;
    sax_fastparser::FastTokenHandlerBase* mpTokenHandler;
    explicit FastAttributeList(sax_fastparser::FastTokenHandlerBase*);
    FastAttributeList(const FastAttributeList&);
    ~FastAttributeList();
    void add(int,std::string_view);
    void clear();
};
struct NamespaceDefine {
    std::string prefix;
    int token;
    std::string url;
    NamespaceDefine()=default;
    NamespaceDefine(std::string p,int t,std::string u):prefix(p),token(t),url(u){}
};
struct Entity {
    std::stack<unsigned> maNamespaceCount;
    std::vector<NamespaceDefine> maNamespaceDefines;
};
int GetNamespaceToken(const std::string& s) {return int(s.size());}
'''
test = r'''
int main() {
    FastAttributeList list(nullptr);
    FastAttributeList empty(list);
    empty.add(2,"");
    assert(empty.maAttributeValues.back()==1 && empty.mpChunk[0]==0);
    std::string large(131072,'a');
    list.add(1,large);
    int peak = list.mnChunkLength;
    list.clear();
    list.add(1,large);
    assert(list.mnChunkLength==peak);
    list.clear();
    list.add(1,"abc");
    list.add(2,std::string_view("x\0y",3));
    list.maUnknownAttributes.push_back("external");
    FastAttributeList small(list);
    list.clear();
    assert(small.maAttributeTokens==std::vector<int>({1,2}));
    assert(small.maAttributeValues==std::vector<int>({0,4,8}));
    assert(small.maUnknownAttributes.at(0)=="external");
    assert(!memcmp(small.mpChunk,"abc\0x\0y\0",8));
    std::cout << "clone " << small.mnChunkLength << " retained " << list.mnChunkLength;
    if (candidate) assert(small.mnChunkLength==8 && !list.mnChunkLength);
    small.add(3,"more");
    assert(!strcmp(small.mpChunk+8,"more"));
    for(int i=1;i<=2048;++i) {
        list.add(i,"v");
        list.maUnknownAttributes.push_back("v");
    }
    list.clear();
    list.add(1,"next");
    list.clear();
    if(candidate) assert(list.maAttributeValues.capacity()<=513 &&
                         list.maAttributeTokens.capacity()<=512 &&
                         list.maUnknownAttributes.capacity()<=256);
    list.add(9,"last");
    assert(!strcmp(list.mpChunk,"last"));
    Entity e;
    e.maNamespaceCount.push(0);
    define(e,"p","outer");
    for(int j=0;j<100;++j) {
        e.maNamespaceCount.push(e.maNamespaceCount.top());
        for(int i=0;i<129;++i) define(e,"p",std::to_string(i));
        assert(e.maNamespaceDefines.at(e.maNamespaceCount.top()-1).url=="128");
        pop(e);
        assert(e.maNamespaceCount.top()==1 && e.maNamespaceDefines[0].url=="outer");
    }
    std::cout << " namespace slots " << e.maNamespaceDefines.size() << '\n';
    if(candidate) assert(e.maNamespaceDefines.size()==1);
    pop(e);
    assert(e.maNamespaceCount.empty());
    if(candidate) assert(e.maNamespaceDefines.empty());
}
'''
with tempfile.TemporaryDirectory() as tmp:
    for candidate in (False,True):
        s = mod['compact_attributes'](attrs) if candidate else attrs
        p = mod['synchronous'](parser) if candidate else parser
        part = s[s.index('FastAttributeList::FastAttributeList('):s.index('FastAttributeList::FastAttributeList( const')]
        part += 'FastAttributeList::FastAttributeList(const FastAttributeList& rOther) {\n'
        part += s[s.index('    mpTokenHandler = rOther.'):s.index('css::uno::Reference< ::css::util::XCloneable > FastAttributeList::createClone')]
        part += s[s.index('FastAttributeList::~'):s.index('void FastAttributeList::add(sal_Int32 nToken, std::u16string_view')]
        start = p.index('    assert(!rEntity.maNamespaceCount.empty()); // need a context!')
        part += 'void define(Entity& rEntity, std::string rPrefix, std::string namespaceURL) {\n'
        part += p[start:p.index('\n}\n\nsal_Int32 FastSaxParserImpl::GetToken(',start)]+'\n}\n'
        start = p.index('    if( !rEntity.maNamespaceCount.empty() )',p.index('void FastSaxParserImpl::callbackEndElement()'))
        part += 'void pop(Entity& rEntity) {\n'+p[start:p.index('    SAL_WARN_IF(rEntity.maNamespaceStack.empty()',start)]+'}\n'
        Path(tmp,'probe.cxx').write_text(stub+part+'constexpr bool candidate='+str(candidate).lower()+';\n'+test)
        subprocess.run(['c++','-std=c++20','-O2','probe.cxx','-o','probe'],cwd=tmp,check=True)
        subprocess.run(['./probe'],cwd=tmp,check=True)

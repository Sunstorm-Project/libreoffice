"""Exercise generated font-group loading with a reentrant test parser."""
from pathlib import Path
import subprocess
import sys
import tempfile

src = Path(sys.argv[1])
components = (src/'components.cxx').read_text()
group = (src/'groupnode.cxx').read_text()
body = components[components.index('void GroupNode::deferFont251'):
                  components.index('void SetNode::deferKeys251')]
access = group[group.index('NodeMap & GroupNode::getMembers()'):
               group.index('OUString GroupNode::getTemplateName()')]
stub = r'''
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
using OUString = std::string;
namespace css::uno { using RuntimeException = std::string; }
struct Data { int attempts = 0; int mode = 0; };
struct NodeMap : std::map<int, int> { Data* owner251 = nullptr; };
struct GroupNode {
    NodeMap members_;
    OUString path;
    int getLayer() { return 7; }
    bool hasDescriptor() { return !path.empty(); }
    void setDescriptor(OUString const& s) { path = s; }
    OUString externalDescriptor() { return path; }
    void clearDescriptor() { path.clear(); }
    void loadFont251();
    void deferFont251(Data*, OUString const&);
    NodeMap& getMembers();
};
#define OUStringToOString(url, encoding) Log{url}
struct Log { OUString url; const char* getStr(){return url.c_str();} };
GroupNode item;
void parseXcuFile(OUString url, int layer, Data& data, void*, void*, void*) {
    assert(layer == 7 && url == "fonts.en" && ++data.attempts <= 4);
    item.loadFont251();
    NodeMap& props = item.getMembers();
    assert(!props.owner251 && props.empty());
    if (data.mode == 0) throw 42;
    if (data.mode == 1) return;
    props[1] = 2;
    if (data.mode == 2) throw 43;
}
'''
main = r'''
int main() {
    Data data;
    item.deferFont251(&data, "fonts.en");
    assert(!data.attempts);
    for (int mode=0; mode<3; ++mode) {
        data.mode = mode;
        try { item.getMembers(); return 1; }
        catch(int e) { assert(e == 42 + mode/2); }
        catch(OUString const&) { assert(mode == 1); }
        assert(item.members_.empty() && item.members_.owner251 == &data);
        assert(item.path == "fonts.en");
    }
    data.mode = 3;
    assert(item.getMembers().at(1) == 2);
    item.getMembers()[1] = 3;
    assert(item.getMembers().at(1) == 3 && data.attempts == 4);
    assert(!item.hasDescriptor() && !item.members_.owner251);
    try { item.deferFont251(&data, "fonts.en"); return 2; }
    catch(OUString const&) {}
}
'''
with tempfile.TemporaryDirectory() as path:
    exe = Path(path)/'test'
    subprocess.run(['c++', '-std=c++17', '-x', 'c++', '-', '-o', exe],
                   input=stub+body+access+main, text=True, check=True)
    subprocess.run([exe], check=True)
print('deferred, recursive, missing, empty, partial, retry, override and repeat cases passed')

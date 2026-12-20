"""Exercise generated node headers and metadata methods with host value doubles."""
from pathlib import Path
import subprocess
import sys
import tempfile

folder = Path(sys.argv[1])
h = (folder/'node.hxx').read_text()
c = (folder/'node.cxx').read_text()
source = r'''
#include <cassert>
#include <climits>
#include <cstdint>
#include <string>
#include <memory>
using sal_uInt16 = uint16_t;
struct OUString : std::string {
    using std::string::string;
    bool isEmpty() const { return empty(); }
};
enum Type { TYPE_ERROR=0, TYPE_HEXBINARY_LIST=16 };
struct SimpleReferenceObject { virtual ~SimpleReferenceObject()=default; void staticize() {} };
struct Data { enum { NO_LAYER = INT_MAX }; };
struct Node : SimpleReferenceObject {
''' + h[h.index('    void setLayer('):h.index('    rtl::Reference< Node > getMember')] + h[h.index('protected:'):h.index('\n};')] + '''
public:
    bool allocated() const { return metadata_ != nullptr; }
};
bool Node::CreateStaticizedNodes = false;
''' + c[c.index('void Node::setLayer('):c.index('rtl::Reference< Node > Node::getMember')] + c[c.index('Node::Node(int layer)'):c.index('Node::~Node() {}')+len('Node::~Node() {}')] + r'''
struct Property : Node {
    Property(int layer,int bits):Node(layer) {
        staticType_=TYPE_HEXBINARY_LIST;
        nillable_=bits&1;
        modified_=bits&2;
        extension_=bits&4;
        extensible_=bits&8;
    }
    void check(int layer,int bits) const {
        assert(getLayer()==layer && staticType_==TYPE_HEXBINARY_LIST);
        assert(nillable_==bool(bits&1) && modified_==bool(bits&2));
        assert(extension_==bool(bits&4) && extensible_==bool(bits&8));
    }
    using Node::setDescriptor;
    using Node::hasDescriptor;
    using Node::externalDescriptor;
};
int main(){
    int levels[]={INT_MIN,-1,0,1,32767,32768,65533,65534,65535,65536,INT_MAX-1,INT_MAX};
    for(int bits=0;bits<16;++bits) for(int initial:levels){
        Property p(initial,bits);
        for(int level:levels){
            if(level<initial) continue;
            p.setLayer(level);
            p.check(level,bits);
            bool wide=level!=INT_MAX && (level<0 || level>=65534);
            assert(p.allocated()==wide);
            p.setDescription("help");
            p.setFinalized(4);
            p.setDescriptor("provider");
            Property clone(p);
            clone.check(level,bits);
            assert(clone.getDescription().isEmpty() && clone.getFinalized()==4);
            assert(clone.hasDescriptor() && clone.externalDescriptor()=="provider");
            clone.setDescriptor("");
            clone.setFinalized(INT_MAX);
            clone.check(level,bits);
            assert(clone.allocated()==wide);
            assert(p.getDescription()=="help" && p.getFinalized()==4 && p.hasDescriptor());
            p.setFinalized(INT_MAX);
            p.setDescription("");
            p.setDescriptor("");
            p.check(level,bits);
            assert(p.allocated()==wide);
        }
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'test'
    subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-x','c++','-','-o',str(exe)],
                   input=source, text=True, check=True)
    subprocess.run([exe], check=True)
print('1248 layer transitions with flag, descriptor, finalization and copy checks passed')

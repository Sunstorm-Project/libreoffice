"""Compare the original and lazy ViewContact paths with a counting visitor."""
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

ops = runpy.run_path(str(Path(__file__).with_name('view-cache251.py')))
preamble = r'''
#include <cassert>
#include <deque>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>
namespace drawinglayer::primitive2d {
struct Primitive2DContainer {
    static int live;
    std::deque<int> data;
    std::shared_ptr<int> bitmap = std::make_shared<int>(1);
    Primitive2DContainer() { ++live; }
    Primitive2DContainer(Primitive2DContainer&& o) noexcept:
        data(std::move(o.data)),bitmap(std::move(o.bitmap)) { ++live; }
    Primitive2DContainer& operator=(Primitive2DContainer&&) = default;
    ~Primitive2DContainer() { --live; }
    bool empty() const { return data.empty(); }
    bool operator!=(const Primitive2DContainer& o) const { return data!=o.data; }
};
int Primitive2DContainer::live=0;
struct Primitive2DDecompositionVisitor {
    bool fail = false;
    std::vector<std::deque<int>> visits;
    std::shared_ptr<int> last;
    void visit(const Primitive2DContainer& c) {
        visits.push_back(c.data);
        last = c.bitmap;
        if (fail) throw std::runtime_error("visitor");
    }
    void visit(Primitive2DContainer&&) = delete;
};
}
using List = drawinglayer::primitive2d::Primitive2DContainer;
using Visitor = drawinglayer::primitive2d::Primitive2DDecompositionVisitor;
'''
declarations = r'''
public:
    int value = 0;
    void createViewIndependentPrimitive2DSequence(List& c) const {
        if (value<0) throw std::runtime_error("creation");
        if (value) c.data.push_back(value);
    }
    List embedToObjectSpecificInformation(List l) const {
        l.data.push_back(value+10);
        return l;
    }
    void getViewIndependentPrimitive2DContainer(Visitor&) const;
    void reset() {
'''
main = r'''
template<class Contact> auto exercise(int eager) {
    Contact c;
    Visitor v;
    for (int n=0;n<2;++n) c.getViewIndependentPrimitive2DContainer(v);
    assert(List::live==eager && v.visits.back().empty());
    c.value=42;
    c.getViewIndependentPrimitive2DContainer(v);
    auto initial=v.last;
    assert(List::live==1 && v.visits.back()==std::deque<int>({42,52}));
    c.getViewIndependentPrimitive2DContainer(v);
    assert(initial==v.last);
    c.value=-1;
    try { c.getViewIndependentPrimitive2DContainer(v); assert(false); }
    catch(const std::runtime_error&) {}
    c.value=42;
    v.fail=true;
    try { c.getViewIndependentPrimitive2DContainer(v); assert(false); }
    catch(const std::runtime_error&) {}
    v.fail=false;
    c.getViewIndependentPrimitive2DContainer(v);
    assert(initial==v.last && List::live==1);
    c.value=43;
    c.getViewIndependentPrimitive2DContainer(v);
    assert(initial!=v.last && v.visits.back().front()==43);
    c.value=0;
    c.getViewIndependentPrimitive2DContainer(v);
    assert(v.visits.back().empty() && List::live==eager);
    for (int i=0;i<250;i++) {
        c.value=i+1;
        c.getViewIndependentPrimitive2DContainer(v);
        assert(List::live==1);
        auto marker=v.last;
        c.reset();
        assert(List::live==eager);
        c.getViewIndependentPrimitive2DContainer(v);
        assert(marker!=v.last);
    }
    return v.visits;
}
int main() {
    static_assert(sizeof(before::ViewContact)==sizeof(after::ViewContact));
    auto a=exercise<before::ViewContact>(1);
    auto b=exercise<after::ViewContact>(0);
    assert(a==b && !List::live);
    { before::ViewContact originals[734]; assert(List::live==734); }
    { after::ViewContact lazy[734]; assert(!List::live); }
    std::cout << a.size() << " matching visits, 734 empty contacts, 250 resets\n";
}
'''


def implementation(root,space):
    header = (root/ops['header']).read_text()
    source = (root/ops['unit']).read_text()
    a = header.index('    // Primitive2DContainer of the ViewContact.')
    b = header.index('    // A new ViewObjectContact',a)
    method = source.index('void ViewContact::getViewIndependentPrimitive2DContainer(')
    end = source.index('\n}',method)+2
    reset, = [s for s in source[:method].splitlines() if ops['member'] in s]
    return ('namespace '+space+' { class ViewContact {\n'+header[a:b]+declarations+
            reset+'\n} };\n'+source[method:end]+'\n}\n')


def check(root):
    with TemporaryDirectory() as tmp:
        out = Path(tmp)
        for file in (ops['header'],ops['unit']):
            (out/file).parent.mkdir(parents=True,exist_ok=True)
            (out/file).write_bytes((root/file).read_bytes())
        ops['apply'](out)
        src = preamble+implementation(root,'before')+implementation(out,'after')+main
        exe = out/'check'
        subprocess.run(['c++','-std=c++17','-O1','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-x','c++','-','-o',exe],input=src,text=True,check=True)
        subprocess.run([exe],check=True)


if __name__=='__main__':
    check(Path(sys.argv[1]))

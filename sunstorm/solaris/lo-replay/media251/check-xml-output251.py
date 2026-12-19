"""Run generated cache and mark code with retaining and failing output streams."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

mod = runpy.run_path(str(Path(__file__).resolve().parents[1]/'xml-output.py'))
root = Path(sys.argv[1])
cache, header, writer = [mod[fn]((root/mod[key]).read_text()) for fn, key in
                         [('buffer','cache'), ('declarations','header'), ('writer','serializer')]]
stub = r'''
#include <algorithm>
#include <cassert>
#include <cstring>
#include <list>
#include <map>
#include <memory>
#include <stack>
#include <string>
#include <vector>
using sal_Int32 = int;
using sal_Int8 = char;
#define SAL_WARN_IF(...)
namespace rtl {
struct ByteSequence {
    std::shared_ptr<std::string> s;
    static inline size_t copied = 0;
    ByteSequence(const char* p, int size): s(std::make_shared<std::string>(p,size)) {
        assert(size > 0 && size <= 8192);
        copied += size;
    }
    int getLength() const { return s->size(); }
    const char* getConstArray() const { return s->data(); }
};
}
namespace css::uno {
template<class T> using Sequence = rtl::ByteSequence;
template<class T> using Reference = std::shared_ptr<T>;
}
namespace css::io {
struct XOutputStream {
    std::vector<rtl::ByteSequence> bytes;
    bool fail = false;
    void writeBytes(const rtl::ByteSequence& b) {
        if (fail) throw 123;
        bytes.push_back(b);
    }
    std::string text() {
        std::string all;
        for (auto& b : bytes) all += *b.s;
        return all;
    }
};
}
'''
body = r'''
namespace sax_fastparser {
enum class MergeMarks { APPEND, PREPEND, POSTPONE };
struct Int32Sequence: std::vector<int> {
    using std::vector<int>::vector;
    bool hasElements() const { return !empty(); }
};
struct FastSaxSerializer {
    CachedOutputStream maCachedOutputStream;
    bool mbMarkStackEmpty = true;
    void mark(int, const Int32Sequence& order = {});
    void mergeTopMarks(int, MergeMarks type=MergeMarks::APPEND);
    void write(const std::string& s) { maCachedOutputStream.writeBytes(s.data(),s.size()); }
    void select(int id) {
        maCachedOutputStream.flush();
        maMarkStack.top()->setCurrentElement(id);
    }
'''
test = r'''
}
using namespace sax_fastparser;
int main() {
    FastSaxSerializer s;
    auto sink = std::make_shared<css::io::XOutputStream>();
    auto& out = s.maCachedOutputStream;
    out.setOutputStream(sink);
    out.flush();
    assert(sink->bytes.empty());
    s.write("prefix");
    s.mark(1);
    s.write("B");
    s.mark(2); s.write("A"); s.mergeTopMarks(2, MergeMarks::PREPEND);
    s.mark(3); s.write("Z"); s.mergeTopMarks(3, MergeMarks::POSTPONE);
    s.mark(4,{2,1,2});
    s.select(1); s.write("D");
    s.select(2); s.write("C");
    s.mark(5); s.write("+"); s.mergeTopMarks(5,MergeMarks::PREPEND);
    s.mergeTopMarks(4);
    s.mark(6); s.mergeTopMarks(6);
    s.mergeTopMarks(1);
    s.write("suffix");
    out.flush();
    assert(sink->text() == "prefixABC+DC+Zsuffix");
    sink->bytes.clear();
    for (int n : {1,8191,8192,8193,1048576,3145731}) {
        std::string input(n,0);
        for (int i=0; i<n; ++i) input[i] = char(i%251);
        rtl::ByteSequence::copied = 0;
        for (int i=1; i<=64; ++i) s.mark(i);
        s.write(input);
        for (int i=64; i>0; --i) s.mergeTopMarks(i);
        out.flush();
        assert(sink->text()==input && rtl::ByteSequence::copied == 2*input.size());
        sink->bytes.clear();
    }
    s.write("pending");
    sink->fail = true;
    try { out.flush(); assert(false); } catch (int e) { assert(e==123); }
    sink->fail = false;
    out.flush();
    assert(sink->text()=="pending");
}
'''
source = (stub + cache[cache.index('namespace sax_fastparser {'):] + body
          + header[header.index('    using Parts ='):header.index('maMarkStack;')+len('maMarkStack;')]
          + '\n};\n' + writer[writer.index('    void FastSaxSerializer::mark('):writer.index('    void FastSaxSerializer::writeBytes(')]
          + mod['implementation'] + test)
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp)/'test.cxx'
    src.write_text(source)
    subprocess.run(['c++', '-std=c++20', '-O2', src, '-o', src.with_suffix('')], check=True)
    subprocess.run([src.with_suffix('')], check=True)
    print('XML mark ordering, 64 levels, 3 MiB payload, retention and write errors passed')

# SPDX-License-Identifier: MPL-2.0
"""Check all schema slices, the original registry and the reader's cursor contract."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import re
import runpy
import subprocess
import sys

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'schema-groups251.py'))
suffix = re.compile(rb' sst-schema251="([1-9][0-9]{0,4})">')
ns = b'<root xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema">'
oor = '{http://openoffice.org/2001/registry}'


def slices(original, new):
    if suffix.sub(b'>',new) != original:
        raise ValueError('changed registry content')
    expected = [g for x in ET.fromstring(original).findall(oor+'component-schema')
                for g in x.findall('component/group') if api['eligible'](g)]
    hits = list(suffix.finditer(new))
    if len(expected) != len(hits):
        raise ValueError('group count')
    for group, match in zip(expected,hits):
        start = new.rfind(b'<group ',0,match.start())
        size = int(match[1])
        stop = match.end()+size
        if start < 0 or size > 65535 or new[stop:stop+8] != b'</group>':
            raise ValueError('bad schema length')
        part = new[start:stop+8]
        replay, = ET.fromstring(ns+part+b'</root>')
        if int(replay.attrib.pop('sst-schema251')) != size:
            raise ValueError('bad marker')
        group.tail = None
        if ET.tostring(group) != ET.tostring(replay):
            raise ValueError('different values, attributes or member order')
        yield part, match.end()-start, size, len(group.findall('.//prop'))


def rejects(fn):
    try:
        fn()
    except (ValueError, ET.ParseError):
        return
    raise AssertionError('bad schema accepted')


def reader(records, branches=False):
    # Exercise the exact packaged reader method with a bounded in-memory
    # buffer. XML parsing and namespace registration require the office run.
    unit = r'''
#include <cassert>
#include <fstream>
#include <stack>
#include <string>
#include <string_view>
using sal_Int32 = int;
struct Span { const char* begin = nullptr; int length = 0; };
struct Reader {
    enum class State { Content, Other };
    State state_ = State::Content;
    bool fileHandle_ = true;
    struct Element { Span name; };
    std::stack<Element> elements_;
    const char* pos_;
    const char* end_;
    #define SAL_DLLPRIVATE
    #include "schema-reader251.inc"
};
int main(int argc, char** argv) {
    assert(argc == 2);
    std::ifstream in(argv[1],std::ios::binary);
    int n,offset,size;
    while(in >> n >> offset >> size) {
        assert(in.get() == '\n');
        std::string xml(n,' ');
        assert(in.read(xml.data(),n));
        Reader reader;
        auto base = xml.data();
        reader.elements_.push({{base+1,5}});
        auto pos = reader.pos_ = base + offset;
        reader.end_ = base + n;
        auto bad = [&](int len) {
            assert(!reader.schema251(len).begin);
            assert(reader.pos_ == pos);
        };
        bad(-1); bad(0); bad(size-1); bad(size+1); bad(65536);
        --reader.end_;
        bad(size);
        ++reader.end_;
        reader.state_ = Reader::State::Other;
        bad(size);
        reader.state_ = Reader::State::Content;
        reader.fileHandle_ = false;
        bad(size);
        reader.fileHandle_ = true;
        for (auto i=xml.find("</group>",offset);i!=xml.npos && i+8<xml.size();
             i=xml.find("</group>",i+1))
            bad(static_cast<int>(i)-offset);
        char saved = base[offset+1];
        base[offset+1]='!';
        bad(size);
        base[offset+1]=saved;
        auto result = reader.schema251(size);
        assert(result.begin == base && result.length == n && reader.pos_ == reader.end_-8);
    }
    assert(in.eof());
}
'''
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        src = root/'check.cxx'
        if branches:
            # Apply the same reader transformation as the cross-build.
            header = root/'xmlreader/xmlreader.hxx'
            header.parent.mkdir()
            header.write_bytes((here/'schema-reader251.inc').read_bytes())
            runpy.run_path(str(here/'schema-branches251.py'))['reader'](root)
            unit = unit.replace('#include "schema-reader251.inc"', """
    void* fileAddress_ = nullptr;
    int fileUrl_ = 1;
    using XmlReader = Reader;
    #include "xmlreader/xmlreader.hxx"
    Span schema251(int size) { return schema251(size,*this); }
""").replace('        auto bad =', """        reader.fileAddress_ = base;
        auto bad =""").replace('        auto result =', """        Reader view(reader);
        assert(!view.schema251(size,reader).begin);
        view.fileHandle_ = false;
        ++view.fileUrl_;
        assert(!view.schema251(size,reader).begin);
        --view.fileUrl_;
        --reader.end_;
        assert(!view.schema251(size,reader).begin);
        ++reader.end_;
        reader.fileAddress_ = base+1;
        assert(!view.schema251(size,reader).begin);
        reader.fileAddress_ = base;
        assert(view.pos_ == pos);
        auto borrowed = view.schema251(size,reader);
        assert(borrowed.begin == base && borrowed.length == n && view.pos_ == view.end_-8);
        auto result =""")
        src.write_text(unit)
        with (root/'cases').open('wb') as out:
            for part, offset, size, _ in records:
                out.write(f'{len(part)} {offset} {size}\n'.encode()+part)
        subprocess.run(['clang++','-std=c++20','-Wall','-Wextra','-Werror',
                        '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-I',here,src,'-o',root/'check'],check=True)
        subprocess.run([root/'check',root/'cases'],check=True)


def check(before, after):
    if b'sst-branch251' in (after/'main.xcd').read_bytes():
        with TemporaryDirectory() as tmp:
            audit = runpy.run_path(str(here/'check-schema-branches251.py'))['audit']
            audit(before, after, Path(tmp)/'groups')
        return

    def files(root):
        return {p.relative_to(root) for p in root.rglob('*') if p.is_file()}
    assert files(before) == files(after)
    changed = api['stage'](before)
    records = []
    for rel in sorted(files(before)):
        old = (before/rel).read_bytes()
        new = (after/rel).read_bytes()
        if rel.suffix == '.xcd' and b'sst-fields251' in new:
            new = runpy.run_path(str(here/'filter-fields251.py'))['restored'](new)
        if before/rel not in changed:
            assert new == old, rel
            continue
        assert new == changed[before/rel]
        batch = list(slices(old,new))
        assert batch
        records.extend(batch)
        print(rel,len(batch),sum(x[3] for x in batch))
        rejects(lambda: api['index'](new))
        rejects(lambda: list(slices(old,suffix.sub(b' sst-schema251="1">',new,1))))
        rejects(lambda: list(slices(old,suffix.sub(b'>',new,1))))
        rejects(lambda: list(slices(old,new.replace(b'</prop>',b' </prop>',1))))
    assert (len(changed),len(records)) == (15,91)
    reader(records)
    print('Files, groups, properties, body bytes and index bytes:',len(changed),len(records),
          sum(x[3] for x in records),sum(x[2] for x in records),
          sum(len(v)-k.stat().st_size for k,v in changed.items()))
    print('Verified every registry byte and original fragment. Reader bounds and cursor checks passed.')


if __name__ == '__main__':
    check(*map(Path,sys.argv[1:]))

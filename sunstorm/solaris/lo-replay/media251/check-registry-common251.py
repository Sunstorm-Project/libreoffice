# SPDX-License-Identifier: MPL-2.0
"""Exercise generated probes against the exact build508 reference on the host."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import runpy
import struct
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
api = runpy.run_path(str(here/'registry-common251.py'))
words = api['words']


def recover(ref):
    # Replay the precursor table, including words from registries that
    # were subsequently split or compacted in the shipping package.
    data = (ref/'program/libconfigmgrlo.so').read_bytes()
    offset = 440192
    keys = []
    for _ in range(981):
        flag,n = struct.unpack_from('>II',data,offset)
        start = offset+8
        end = start+2*n
        key = data[start:end].decode('utf-16be')
        if (flag!=0x40000000 or not 0<n<=128 or not key.isascii() or not key.isprintable()
                or data[end:end+2]!=b'\0\0'):
            raise ValueError('unexpected reference word')
        keys.append(key)
        offset += (13+2*n)&~3
    if offset!=440192+48420 or len(set(keys))!=981:
        raise ValueError('unexpected reference text layout')
    return keys


support = r'''
#include <cassert>
#include <cstdint>
#include <cstddef>
#include <iterator>
#include <iostream>
#include <string>
#include <type_traits>
using sal_uInt16 = uint16_t;
using sal_Int32 = int32_t;
struct rtl_uString { uint32_t ref; int length; char16_t buffer[1]; };
namespace rtl {
template<size_t N> struct OUStringLiteral {
    uint32_t ref = 0x40000000;
    int length = N-1;
    char16_t buffer[N]{};
    constexpr OUStringLiteral(const char16_t (&s)[N]) {
        for (size_t i=0; i<N; ++i) buffer[i]=s[i];
    }
};
}
'''
cases = r'''
} // namespace configmgr
template<typename T> struct Span { const T* begin; int length; };
unsigned hashOf(const std::string& s) {
    unsigned h=s.size();
    for (unsigned char c:s) h=h*37+c;
    return h;
}
rtl_uString* probe(const std::string& s, unsigned h) {
    std::u16string wide(s.begin(),s.end());
    auto a=configmgr::registry251::find(Span<char>{s.data(),int(s.size())},h);
    auto b=configmgr::registry251::find(Span<char16_t>{wide.data(),int(wide.size())},h);
    assert(a==b);
    if (a) {
        assert(a->ref==0x40000000 && a->length==int(s.size()));
        assert(std::char_traits<char16_t>::compare(a->buffer,wide.data(),wide.size()+1)==0);
    }
    return a;
}
int main() {
    std::string s;
    unsigned collisions=0;
    while (std::getline(std::cin,s)) {
        auto h=hashOf(s);
        auto p=probe(s,h);
        assert(p && p==probe(s,h));
        assert(!probe(s+'\0',h));
        for (size_t i=1;i<s.size();++i) {
            if (s[i]<37 || s[i-1]>=126) continue;
            auto other=s;
            ++other[i-1];
            other[i]-=37;
            assert(hashOf(other)==h && probe(other,h)!=p);
            ++collisions;
            break;
        }
    }
    assert(collisions>1300);
    for (std::string name: {"", "Custom.User.Override", "User/X", "X-Extension"}) {
        assert(!probe(name,hashOf(name)));
    }
    std::cout<<collisions<<" distinct equal-hash pairs checked\n";
}
'''


def check(ref,root):
    runpy.run_path(str(here/'document-batch251.py'))['reference'](ref)
    base = recover(ref)
    header = root/'registry-words251.hxx'
    header.write_text(words['emit'](base))
    code = words['lookup'].replace('static rtl_uString* find(xmlreader::Span const&',
                                   'template<typename Span>\nstatic rtl_uString* find(Span const&')
    source = root/'valueparser.cxx'
    source.write_text(support+code+cases)
    api['apply'](root,ref/'main.xcd')
    keys = api['literals'](header.read_text())
    ordered,slots = api['layout'](base,ref/'main.xcd')
    if keys!=ordered or len(keys)!=1382 or header.read_text()!=words['emit'](keys,slots):
        raise ValueError('unexpected registry layout')
    # Pin every spelling by its old hash slot independently of physical order.
    directory = '\n'.join('' if i is None else keys[i] for i in slots)
    if sha256(directory.encode()).hexdigest()!='1720273d60bab2d7240e7a0acaf2e1780192c3a5dab7451e084bc16960e0a1f2':
        raise ValueError('changed registry probes')
    usage = Counter(name for name,_ in api['common_names'](ref/'main.xcd'))
    counts = [usage[key] for key in keys]
    if counts!=sorted(counts,reverse=True) or len(set(keys))!=len(keys):
        raise ValueError('unexpected registry frequency order')
    print('successful probes',Counter(api['positions'](keys[i]).index(pos)+1
                                      for pos,i in enumerate(slots) if i is not None))
    binary = root/'check'
    subprocess.run(['c++','-std=c++17','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    source,'-o',binary],check=True)
    subprocess.run([binary],input='\n'.join(keys)+'\n',text=True,check=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as scratch:
        check(Path(sys.argv[1]),Path(scratch))

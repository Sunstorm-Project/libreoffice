// SPDX-License-Identifier: MPL-2.0
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iostream>
#include <string>
#include <string_view>
#include <vector>

using sal_Int32 = int32_t;
using sal_Int8 = int8_t;
using sal_uInt16 = uint16_t;
using OUString = std::u16string_view;
template<std::size_t N> struct OUStringLiteral {
    char16_t buffer[N];
    consteval OUStringLiteral(const char16_t (&s)[N]) { std::copy_n(s,N,buffer); }
    operator OUString() const { return {buffer,N-1}; }
};
namespace uno {
template<class T> struct Sequence : std::vector<T> {
    int getLength() const { return int(this->size()); }
    const T* getConstArray() const { return this->data(); }
};
}
#include "generated.inc"

struct Stream {
    std::string_view bytes;
    int chunk;
    int fail = -1;
    int calls = 0;
    int readBytes(uno::Sequence<sal_Int8>& b,int n) {
        assert(n>0 && n<=4096);
        if (++calls==fail) throw 1;
        int k = std::min({int(bytes.size()),n,chunk});
        b.assign(bytes.begin(),bytes.begin()+k);
        bytes.remove_prefix(k);
        return k;
    }
};

struct Words {
    std::vector<OUString> items;
    void LoadEntry(OUString a, OUString b, bool plain) {
        assert(plain && a!=b);
        items.push_back(a);
        items.push_back(b);
    }
    void insert(OUString a) { items.push_back(a); }
};

template<typename Xml,typename Ids>
void exercise(const char* path,const Xml& xml,const Ids& ids,bool pairs) {
    using namespace StockCorrections251;
    std::ifstream file(path,std::ios::binary);
    std::string data{std::istreambuf_iterator<char>(file),{}};
    assert(!data.empty());
    auto load = [&](Stream& stream,Words& dest) {
        if (!pairs) return exceptions(stream,dest,xml,ids);
        if (!matches(stream,xml,ids,true)) return false;
        words(dest);
        return true;
    };
    Words reference;
    for (int chunk : {4096,1,7,251,4095}) {
        Stream stream{data,chunk};
        Words dest;
        assert(load(stream,dest) && stream.bytes.empty());
        if (reference.items.empty()) reference = dest;
        assert(reference.items==dest.items);
    }
    auto reject = [&](std::string_view input) {
        Words dest;
        Stream stream{input,4096};
        assert(!load(stream,dest) && dest.items.empty());
    };
    reject({});
    reject(data+"x");
    reject(std::string_view(data).substr(1));
    for (std::size_t pos : {std::size_t(0),data.size()/2,data.size()-1}) {
        reject(std::string_view(data).substr(0,pos));
        data[pos] ^= 1;
        reject(data);
        data[pos] ^= 1;
    }
    for (int fail : {1,int((data.size()+4095)/4096)+1}) {
        Words dest;
        Stream stream{data,4096,fail};
        try { load(stream,dest); assert(false); }
        catch (int error) { assert(error==1 && dest.items.empty()); }
    }
    for (auto s : reference.items) {
        assert(!s.empty());
        std::cout.write(reinterpret_cast<const char*>(s.data()),s.size()*2);
        std::cout.write("\0\0",2);
    }
}

int main(int argc,char** argv) {
    assert(argc==4);
    using namespace StockCorrections251;
    exercise(argv[1],DocumentListXml,DocumentListIds,true);
    exercise(argv[2],SentenceExceptListXml,SentenceExceptListIds,false);
    exercise(argv[3],WordExceptListXml,WordExceptListIds,false);
}

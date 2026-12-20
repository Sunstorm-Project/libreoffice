// Host check against the generated fast parser and original legacy literals.
#include "xml-cache251.hxx"
#include "legacy.inc"
#include "fast.inc"
#include <atomic>
#include <cassert>
#include <fstream>
#include <iostream>
#include <thread>
#include <vector>

static const char* const legacyNames[] = {
    "",
#define TOKEN(s, e) s
#include "legacy-source.inc"
#undef TOKEN
    ""
};

int main(int argc, char** argv)
{
    assert(argc == 2);
    static_assert(std::size(legacyNames) == std::size(sstxml::legacy));
    for (unsigned i = 0; i < std::size(legacyNames); ++i)
        assert(!std::strcmp(legacyNames[i], sstxml::pool+sstxml::legacy[i]));
    std::ifstream src(argv[1]);
    std::string key;
    std::vector<std::string> words;
    while (std::getline(src,key)) {
        int id = sstxml::find(key);
        assert(id == int(words.size()));
        assert(key == sstxml::pool+sstxml::fast[id]);
        words.push_back(key);
        key.push_back('\0');
        assert(sstxml::find(key) == -1);
        key.back() = '\xff';
        assert(sstxml::find(key) == -1);
    }
    assert(src.eof() && words.size() == std::size(sstxml::fast));
    assert(sstxml::find("") == -1 && sstxml::find(std::string(1024,'a')) == -1);
    TokenCache251<std::string, std::size(sstxml::fast)> cache;
    std::atomic<unsigned> built{0};
    auto make = [&](unsigned i) { ++built; return words.at(i); };
    auto first = &cache.get(17,make);
    assert(built == 1);
    try {
        cache.get(18, [](unsigned)->std::string { throw 42; });
        std::abort();
    } catch (int i) { assert(i == 42); }
    std::vector<std::thread> readers;
    for (unsigned t=0; t<4; ++t)
        readers.emplace_back([&, t] {
            for (unsigned j=0; j<words.size(); ++j) {
                unsigned i = (j+t*127)%words.size();
                assert(cache.get(i,make) == words[i]);
            }
        });
    for (auto& reader : readers) reader.join();
    assert(first == &cache.get(17,make) && built == words.size());
    std::cout << words.size() << " names per API, 4 readers, retry and stable references passed\n";
}

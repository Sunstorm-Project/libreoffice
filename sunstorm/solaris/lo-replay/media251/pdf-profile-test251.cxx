#include "pdf-profile251.hxx"
#include <cassert>
#include <cstring>
#include <dlfcn.h>
#include <iostream>

int main(int argc, char** argv)
{
    assert(argc == 2);
    std::vector<unsigned char> data;
    for (int pass=0; pass<2; ++pass)
    {
        void* handle = dlopen(argv[1], RTLD_NOW | RTLD_LOCAL);
        assert(handle);
        for (auto missing : {"cmsCreate_sRGBProfile", "cmsSetProfileVersion",
                             "cmsSaveProfileToMem", "cmsCloseProfile"})
        {
            auto before = data;
            assert(!makeProfile251(data, [&](const char* name) {
                return std::strcmp(name, missing) ? dlsym(handle, name) : nullptr;
            }));
            assert(data == before);
        }
        assert(makeProfile251(data, [&](const char* name) { return dlsym(handle, name); }));
        assert(dlclose(handle)==0);
        assert(data.size() >= 128);
        assert(!std::memcmp(data.data()+36,"acsp",4));
        assert(!std::memcmp(data.data()+16,"RGB ",4));
        assert(data[8] == 2 && data[9] == 0x10);
        std::cout << "sRGB 2.1 profile bytes " << data.size() << '\n';
    }
}

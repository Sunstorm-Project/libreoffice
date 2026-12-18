#pragma once
#include <lcms2.h>
#include <memory>
#include <vector>

namespace {
template<class Resolve>
bool makeProfile251(std::vector<unsigned char>& data, Resolve resolve)
{
    auto create = reinterpret_cast<decltype(&cmsCreate_sRGBProfile)>(resolve("cmsCreate_sRGBProfile"));
    auto version = reinterpret_cast<decltype(&cmsSetProfileVersion)>(resolve("cmsSetProfileVersion"));
    auto save = reinterpret_cast<decltype(&cmsSaveProfileToMem)>(resolve("cmsSaveProfileToMem"));
    auto close = reinterpret_cast<decltype(&cmsCloseProfile)>(resolve("cmsCloseProfile"));
    if (!create || !version || !save || !close)
        return false;
    std::unique_ptr<void, decltype(close)> profile(create(), close);
    if (!profile)
        return false;
    version(profile.get(), 2.1);
    cmsUInt32Number size = 0;
    if (!save(profile.get(), nullptr, &size) || !size)
        return false;
    std::vector<unsigned char> bytes(size);
    if (!save(profile.get(), bytes.data(), &size) || !size || size > bytes.size())
        return false;
    bytes.resize(size);
    data.swap(bytes);
    return true;
}
}

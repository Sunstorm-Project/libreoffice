// SPDX-License-Identifier: MPL-2.0
// A source-language domain with no installed message catalog.
#pragma once
#include <boost/locale/message.hpp>
#include <boost/locale/util.hpp>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <string_view>
#include <unistd.h>

namespace {
class SourceMessages251 final : public boost::locale::message_format<char>
{
    std::string name;
public:
    explicit SourceMessages251(std::string_view domain) : name(domain) {}
    int domain(const std::string& value) const override { return name == value ? 0 : -1; }
    const char* get(int, const char*, const char*) const override { return nullptr; }
    const char* get(int, const char*, const char*, boost::locale::count_type) const override
    {
        return nullptr;
    }
    // With no message facet Boost can discard non-ASCII bytes. Keep the
    // identity conversion for UTF-8 keys and let Boost choose the plural.
    const char* convert(const char* msg, std::string&) const override { return msg; }
};

bool sourceOnly251(std::string_view id, std::string_view domain, const std::string& root)
{
    if (id != "en_US.UTF-8" || root.empty() || root.front() != '/' || domain.empty()
        || root.find(char(0)) != root.npos || domain.find('/') != domain.npos
        || domain.find(char(0)) != domain.npos)
        return false;
    // These are both directories searched by Boost for this exact locale.
    // Check per domain on its ordinary cache miss to respect new catalogs.
    for (auto folder : { "/en_US/LC_MESSAGES/", "/en/LC_MESSAGES/" })
    {
        std::string file = root + folder;
        file.append(domain).append(".mo");
        if (::access(file.c_str(), F_OK) == 0 || errno != ENOENT)
            return false;
    }
    return true;
}

std::locale sourceLocale251(std::string_view domain)
{
    static const auto info = boost::locale::util::create_info(std::locale::classic(), "en_US.UTF-8");
    return std::locale(info, new SourceMessages251(domain));
}
}

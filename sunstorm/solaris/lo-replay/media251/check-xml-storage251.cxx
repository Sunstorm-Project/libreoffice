// SPDX-License-Identifier: MPL-2.0
// Link with upstream pad.cxx and the matching native SAL.
#include <xmlreader/pad.hxx>
#include <cassert>
#include <string>
#include <string_view>

static void check(xmlreader::Pad const& pad, std::string_view expected) {
    auto view = pad.get();
    assert(view.begin && view.length >= 0);
    assert(std::string_view(view.begin, view.length) == expected);
}

int main() {
    const std::string large(8192, 'x');
    xmlreader::Pad pad;
    check(pad, "");
    pad.clear();
    pad.add("", 0);
    pad.addEphemeral("", 0);
    check(pad, "");
    pad.add(large.data(), large.size());
    assert(pad.get().begin == large.data());
    check(pad, large);
    pad.clear();
    check(pad, "");
    char temporary[] = {'a', 0, 'b'};
    pad.addEphemeral(temporary, 3);
    temporary[0] = 'c';
    check(pad, std::string_view("a\0b", 3));
    pad.add(large.data(), large.size());
    check(pad, std::string("a\0b", 3) + large);
    for (int i = 0; i < 4; ++i) {
        pad.clear();
        pad.add("prefix");
        pad.add(large.data(), large.size());
        pad.addEphemeral(temporary, 3);
        pad.add("suffix");
        check(pad, "prefix" + large + std::string("c\0b", 3) + "suffix");
    }
    pad.clear();
    check(pad, "");
}

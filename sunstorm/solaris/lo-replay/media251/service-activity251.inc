// SPDX-License-Identifier: MPL-2.0
// Diagnostic only. Never retain an implementation or inspect its arguments.
// The sampler appends numbered ticks to this same log before serial transfer.
#include <cstdio>
#include <cstdlib>
namespace {
void serviceActivity251(char const* event, OUString const* implementation = nullptr)
{
    static const bool enabled = [] {
        auto flag = std::getenv("SST251_UNO");
        return flag && flag[0] == '1' && !flag[1];
    }();
    if (!enabled)
        return;
    static std::mutex lock;
    static unsigned count = 0;
    std::unique_lock guard(lock);
    if (!implementation) {
        std::fprintf(stderr, "uno251 end %u\n", count);
        return;
    }
    // Do not let a dynamic registration inject log records. Reject incomplete
    // traces in the reader instead of silently combining truncated identities.
    if (count >= 8192 || implementation->isEmpty() || implementation->getLength() > 255) {
        if (count <= 8192)
            std::fprintf(stderr, "uno251 invalid %u\n", count);
        count = 8193;
        return;
    }
    char label[256];
    unsigned n = 0;
    for (auto c : std::u16string_view(*implementation)) {
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
              || (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-'
              || c == ':' || c == ' ' || c == '(' || c == ')')) {
            std::fprintf(stderr, "uno251 invalid %u\n", count);
            count = 8193;
            return;
        }
        label[n++] = static_cast<char>(c);
    }
    label[n] = 0;
    std::fprintf(stderr, "uno251 %u %s %s\n", ++count, event, label);
}
}

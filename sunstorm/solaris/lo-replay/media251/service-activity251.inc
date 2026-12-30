// SPDX-License-Identifier: MPL-2.0
// Diagnostic only. Never retain an implementation or inspect its arguments.
// The sampler appends numbered ticks to this same log before serial transfer.
#include <cstdio>
#include <cstdlib>
#include <cerrno>
#include <unistd.h>
namespace {
// The diagnostic launcher supplies a private append-only stream on fd 3.
// Never mix service events or sampler ticks with multi-write UI diagnostics.
// Emit each complete record in a single write to preserve their order.
constexpr int activityFd251 = 3;
template<typename... Args> void activityLine251(const char* format, Args... args)
{
    char record[320];
    int len = std::snprintf(record, sizeof record, format, args...);
    if (len <= 0 || static_cast<size_t>(len) >= sizeof record)
        ::_exit(125);
    ssize_t written;
    do {
        written = ::write(activityFd251, record, len);
    } while (written < 0 && errno == EINTR);
    // A partial record makes this diagnostic run unusable.
    if (written != len)
        ::_exit(125);
}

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
        activityLine251("uno251 end %u\n", count);
        return;
    }
    // Do not let a dynamic registration inject log records. Reject incomplete
    // traces in the reader instead of silently combining truncated identities.
    if (count >= 8192 || implementation->isEmpty() || implementation->getLength() > 255) {
        if (count <= 8192)
            activityLine251("uno251 invalid %u\n", count);
        count = 8193;
        return;
    }
    char label[256];
    unsigned n = 0;
    for (auto c : std::u16string_view(*implementation)) {
        if (!((c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
              || (c >= '0' && c <= '9') || c == '.' || c == '_' || c == '-'
              || c == ':' || c == ' ' || c == '(' || c == ')')) {
            activityLine251("uno251 invalid %u\n", count);
            count = 8193;
            return;
        }
        label[n++] = static_cast<char>(c);
    }
    label[n] = 0;
    activityLine251("uno251 %u %s %s\n", ++count, event, label);
}
}

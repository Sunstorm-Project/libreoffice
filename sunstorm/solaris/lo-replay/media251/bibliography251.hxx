// SPDX-License-Identifier: MPL-2.0
#pragma once
#include <cerrno>
#include <cstdlib>
#include <fcntl.h>
#include <string>
#include <sys/stat.h>
#include <unistd.h>

#if defined(__sun) || defined(SST_SOLARIS7)
extern "C" int bibliographyTemp251(char*) asm("mkstemp");
#endif

namespace {
namespace bibliography251 {
using std::string;

bool regular(const string& path)
{
    struct stat s;
    return lstat(path.c_str(), &s) == 0 && S_ISREG(s.st_mode);
}

// Publish complete files only. Neither an interrupted copy nor a concurrent
// registration lookup may replace a user's existing data.
bool install(const string& source, const string& dest)
{
    if (regular(dest))
        return true;
    string tmp = dest + ".XXXXXX";
    int in = open(source.c_str(), O_RDONLY);
    if (in < 0)
        return false;
#if defined(__sun) || defined(SST_SOLARIS7)
    // As in the preview store, bypass the newer SDK's mkstemp64 redirect.
    int out = bibliographyTemp251(tmp.data());
#else
    int out = mkstemp(tmp.data());
#endif
    if (out < 0)
    {
        close(in);
        return false;
    }
    char block[4096];
    bool ok = true;
    while (ok)
    {
        ssize_t n = read(in, block, sizeof block);
        if (n == 0)
            break;
        if (n < 0)
        {
            if (errno == EINTR)
                continue;
            ok = false;
            break;
        }
        for (ssize_t i = 0; i < n;)
        {
            ssize_t wrote = write(out, block + i, n - i);
            if (wrote < 0 && errno == EINTR)
                continue;
            if (wrote <= 0)
            {
                ok = false;
                break;
            }
            i += wrote;
        }
    }
    if (close(in) != 0)
        ok = false;
    if (close(out) != 0)
        ok = false;
    if (ok && link(tmp.c_str(), dest.c_str()) != 0)
        ok = errno == EEXIST && regular(dest);
    return unlink(tmp.c_str()) == 0 && ok;
}

bool provision(const string& base, const string& folder)
{
    const string marker = folder + "/biblio.pending251";
    struct stat st;
    if (lstat(marker.c_str(), &st) != 0)
        return errno == ENOENT;
    if (!S_ISREG(st.st_mode) || lstat(folder.c_str(), &st) != 0 || !S_ISDIR(st.st_mode))
        return false;
    const string dir = folder + "/biblio";
    if (mkdir(dir.c_str(), 0700) != 0 &&
        (errno != EEXIST || lstat(dir.c_str(), &st) != 0 || !S_ISDIR(st.st_mode)))
        return false;
    // The ODB entry point must be last. Failed attempts retain the marker.
    for (const char* leaf : {"/biblio/biblio.dbf", "/biblio/biblio.dbt", "/biblio.odb"})
        if (!install(base + "/share/bibliography251" + leaf, folder + leaf))
            return false;
    return unlink(marker.c_str()) == 0 || errno == ENOENT;
}
}
}

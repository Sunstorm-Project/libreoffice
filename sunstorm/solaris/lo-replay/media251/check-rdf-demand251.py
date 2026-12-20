"""Exercise generated graph lifetime and storage dispatch with simulated UNO providers."""
from pathlib import Path
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]).read_text()


def section(start, end):
    a = src.index(start)
    return src[a:src.index(end, a)]


main = r"""
#include <cassert>
#include <set>
#include <utility>
using OUString = int;
constexpr int s_manifest = 1, s_content = 2, s_styles = 4;
namespace uno { struct RuntimeException {}; constexpr int UNO_SET_THROW = 1; }
struct Ref {
    int value = 0;
    void clear() { value = 0; }
    void set(int v, int) { value = v; }
};
struct DocumentMetadataAccess_Impl {
    int m_xContext, m_rXmlIdRegistrySupplier;
    int m_xBaseURI = 0;
    Ref m_xRepository, m_xManifest;
    DocumentMetadataAccess_Impl(int c, int s): m_xContext(c), m_rXmlIdRegistrySupplier(s) {}
""" + section('    enum { Pending =', '    DocumentMetadataAccess_Impl(') + r"""
};
using State = DocumentMetadataAccess_Impl;
int attempts, fail;
State *owner;
namespace rdf {
struct Repository {
    static int create(int context) {
        assert(context == 7);
        ++attempts;
        if (fail == 1) throw uno::RuntimeException();
        if (fail == 2) owner->ensure251();
        return attempts;
    }
};
}
bool addContentOrStylesFileImpl(State &s, int file) {
    s.m_xManifest.value |= file;
    return true;
}
void init(State &i_rImpl) {
    assert(i_rImpl.m_xBaseURI == 11);
    i_rImpl.m_xManifest.value = 1;
    if (fail == 3) throw uno::RuntimeException();
""" + section('    // add top-level content files', '\n}') + r"""
}
""" + section('void DocumentMetadataAccess_Impl::ensure251()', 'DocumentMetadataAccess::~') + r"""
struct Storage {
    int members;
    bool hasByName(int key) { return members & key; }
};
void collectFilesFromStorage(Storage *s, std::set<int>& files) {
    for (int key : {2,4}) if (s->hasByName(key)) files.insert(key);
}
int imports;
void load(State *m_pImpl, Storage *i_xStorage, int i_xBaseURI) {
""" + section('    if (m_pImpl->pending251 &', '    initLoading(*m_pImpl') + r"""
    ++imports;
}
int main() {
    for (int members = 0; members < 8; members += 2) {
        for (int error = 0; error < 4; ++error) {
            State state(7, 9);
            owner = &state;
            attempts = imports = 0;
            state.m_xRepository.value = state.m_xManifest.value = 99;
            Storage storage{members};
            load(owner, &storage, 11);
            storage.members = 7;
            assert(!imports && !attempts && state.pending251 == (members | 1));
            if ((fail = error)) {
                try { state.ensure251(); assert(false); } catch (uno::RuntimeException&) {}
                assert(!state.m_xRepository.value && !state.m_xManifest.value);
                assert(state.pending251 == (members | 1));
            }
            fail = 0;
            state.ensure251();
            state.ensure251();
            assert(attempts == 1 + !!error && !state.pending251);
            assert(state.m_xRepository.value == attempts && state.m_xManifest.value == (members | 1));
            storage.members = 0;
            load(owner, &storage, 11);
            storage.members = 7;
            load(owner, &storage, 11);
            assert(imports == 1 && !state.pending251);
        }
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp) / 'graph'
    subprocess.run(['c++', '-std=c++20', '-fsanitize=address,undefined',
                    '-x', 'c++', '-', '-o', str(exe)], input=main, text=True, check=True)
    subprocess.run([exe], check=True)
print('16 deferred graph cases passed including retry, recursion and replacement')

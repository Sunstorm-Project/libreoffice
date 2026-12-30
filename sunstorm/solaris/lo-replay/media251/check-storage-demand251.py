# SPDX-License-Identifier: MPL-2.0
"""Run the generated demand boundaries with counting, failing and rebinding providers."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

recipe = runpy.run_path(str(Path(__file__).with_name('storage-demand251.py')))
src = Path(sys.argv[1])
commands, shell, container = [edit((src/path).read_text()) for path,edit in recipe['units'].items()]
env = commands[commands.index('class FileEnvironment251'):commands.index('OUString canonic(')]
storage = container[container.index('    bool pending251'):container.index('    bool mbUserAllowsLinkUpdate')]
assert 'mxStorage' not in container[container.index('bool EmbeddedObjectContainer::HasEmbeddedObject( const OUString&'):]
assert 'storage251()->openStorageElement' in container
assert 'pImpl->mxStorage = rStor;\n    pImpl->pending251 = false;' in container
assert 'pImpl->bInitialized && pImpl->m_bCreateTempStor' in shell
assert 'return new FileEnvironment251;' in commands
model = recipe['model']((src/'sfx2/source/doc/sfxbasemodel.cxx').read_text())
assert model.count('state->m_bCreateTempStor && !state->m_xDocStorage.is()') == 2
assert 'nMode == embed::ElementModes::READ && state->m_bCreateTempStor' in model
original = (src/'sfx2/source/doc/objmisc.cxx').read_text()
modified = recipe['inspection'](original)
inspection = modified[modified.index('bool noPackageEntries251'):modified.index('\n}\n}\n\nbool SfxObjectShell::DocumentUIConfigurationHasMacroCalls_Impl')+2]
def body(text, method):
    i = text.index('SfxObjectShell::'+method+'(')
    return text[i:text.index('\n}',i)]

for method in ('CheckSecurityOnLoading_Impl','AdjustMacroMode','CheckForBrokenDocSignatures_Impl'):
    assert body(original,method)==body(modified,method)
for method, result in [('DocumentUIConfigurationHasMacroCalls_Impl',' false'),('CheckEncryption_Impl','')]:
    assert body(modified,method).replace('    if (noPackageEntries251(*this))\n        return'+result+';\n','')==body(original,method)

source = r'''
#include <cassert>
#include <functional>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <utility>
#define SAL_CALL
constexpr int operator""_ustr(const char16_t*,size_t) {return 1;}
namespace uno {
struct XComponentContext { int id; };
struct Query {};
Query UNO_QUERY_THROW;
template<class T> struct Reference {
    std::shared_ptr<T> value;
    Reference() = default;
    Reference(T* p):value(p){}
    Reference(T* p, Query):value(p,[](T*){}) { if (!p) throw std::runtime_error("expired"); }
    bool is() const { return bool(value); }
    T* operator->() const {return value.get();}
};
}
namespace embed { struct XStorage { int id; }; }
enum class SfxObjectCreateMode { STANDARD, EMBEDDED };
struct SfxObjectShell {
    bool bInitialized=true, m_bCreateTempStor=true;
    bool noMedium=false, mediumStorage=false, preview=false, named=false, url=false;
    SfxObjectCreateMode mode=SfxObjectCreateMode::STANDARD;
    uno::Reference<embed::XStorage> m_xDocStorage;
    auto GetCreateMode() {return mode;}
    SfxObjectShell* Get_Impl() {return this;}
    SfxObjectShell* GetMedium() {return noMedium?nullptr:this;}
    SfxObjectShell& GetName() {return *this;}
    bool isEmpty() {return !url;}
    bool HasName() {return named;}
    bool HasStorage_Impl() {return mediumStorage;}
    bool IsPreview() {return preview;}
};
''' + inspection + r'''
void checkInspection() {
    SfxObjectShell shell;
    assert(noPackageEntries251(shell));
    for(auto flag : {&shell.bInitialized,&shell.m_bCreateTempStor,&shell.noMedium,
                     &shell.mediumStorage,&shell.preview,&shell.named,&shell.url}) {
        *flag=!*flag;
        assert(!noPackageEntries251(shell));
        *flag=!*flag;
    }
    shell.mode=SfxObjectCreateMode::EMBEDDED;
    assert(!noPackageEntries251(shell));
    shell.mode=SfxObjectCreateMode::STANDARD;
    shell.m_xDocStorage=new embed::XStorage{1};
    assert(!noPackageEntries251(shell));
}
namespace io {struct IOException { explicit IOException(int){} };}
namespace document {
struct XStorageBasedDocument {
    std::function<uno::Reference<embed::XStorage>()> getDocumentStorage;
};
}
struct EmbedImpl {
    std::shared_ptr<document::XStorageBasedDocument> m_xModel;
    uno::Reference<embed::XStorage> mxStorage;
''' + storage + r'''
};
namespace task {
struct XInteractionHandler { virtual ~XInteractionHandler()=default; };
struct InteractionHandler {
    static inline int calls = 0;
    static inline bool missing = false;
    static uno::Reference<XInteractionHandler> createWithParent(
        uno::Reference<uno::XComponentContext> context, std::nullptr_t) {
        ++calls;
        assert(context->id == 7);
        if (missing) throw std::runtime_error("missing");
        return new XInteractionHandler;
    }
};
}
namespace ucb { struct XProgressHandler {}; }
namespace css {using namespace ::uno; namespace uno=::uno; namespace ucb=::ucb; namespace task=::task;}
namespace comphelper {
int current = 7;
uno::Reference<uno::XComponentContext> getProcessComponentContext() {
    return new uno::XComponentContext{current};
}
struct SimpleFileAccessInteraction:task::XInteractionHandler {
    static inline int active = 0;
    explicit SimpleFileAccessInteraction(uno::Reference<task::XInteractionHandler> p) {
        assert(p.is()); ++active;
    }
    ~SimpleFileAccessInteraction() override { --active; }
};
}
namespace ucbhelper {
struct CommandEnvironment_Base {
    virtual uno::Reference<task::XInteractionHandler> getInteractionHandler() = 0;
    virtual uno::Reference<ucb::XProgressHandler> getProgressHandler() = 0;
};
}
''' + env + r'''
int main() {
    checkInspection();
    using Factory = task::InteractionHandler;
    {
        FileEnvironment251 a,b;
        comphelper::current = 8;
        assert(!a.getProgressHandler().is() && !Factory::calls);
        Factory::missing = true;
        try { a.getInteractionHandler(); assert(false); } catch (std::runtime_error const&) {}
        Factory::missing = false;
        auto first = a.getInteractionHandler();
        assert(first.value == a.getInteractionHandler().value && Factory::calls == 2);
        assert(first.value != b.getInteractionHandler().value && Factory::calls == 3);
    }
    assert(!comphelper::SimpleFileAccessInteraction::active);
    EmbedImpl state;
    state.pending251 = true;
    try { state.storage251(); assert(false); } catch (std::runtime_error const&) {}
    auto owner = std::make_shared<document::XStorageBasedDocument>();
    state.m_xModel = owner;
    int requests = 0;
    owner->getDocumentStorage = [&]() -> uno::Reference<embed::XStorage> {
        if (!requests++) return {};
        return new embed::XStorage{1};
    };
    try { state.storage251(); assert(false); } catch (io::IOException const&) {}
    assert(state.pending251 && state.storage251()->id == 1);
    assert(state.storage251()->id == 1 && requests == 2);
    state.pending251 = true;
    owner->getDocumentStorage = [&]() -> uno::Reference<embed::XStorage> {
        state.mxStorage = new embed::XStorage{2};
        state.pending251 = false;
        return new embed::XStorage{3};
    };
    assert(state.storage251()->id == 2);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    program = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',program],
                   input=source,text=True,check=True)
    subprocess.run([program],check=True)
print('Deferred interaction, per-context isolation, release, failed access, retry and rebinding passed')

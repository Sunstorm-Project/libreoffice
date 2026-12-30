# SPDX-License-Identifier: MPL-2.0
"""Run the generated demand boundaries with counting, failing and rebinding providers."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

recipe = runpy.run_path(str(Path(__file__).with_name('storage-demand251.py')))
src = Path(sys.argv[1])
commands, streams, shell, container = [edit((src/path).read_text()) for path,edit in recipe['units'].items()]
env = commands[commands.index('class FileHandlerSlot251'):commands.index('OUString canonic(')]
prompt = recipe['prompt']
assert streams.count(prompt+';') == 1
assert streams.count('handler = filePolicy251(context, xParentWin);') == 2
assert streams.count('handler = css::task::InteractionHandler::createWithParent(context, xParentWin);') == 2
for ensure in ('true /* bEnsureFileExists */', '!bFileExists'):
    assert streams.count('return lcl_CreateStream(rFileName, eOpenMode, handler, '+ensure+');') == 1
start = commands.index('namespace utl {\n'+prompt+'\n{')
factory = commands[start:commands.index('\n}\n}',start)+4]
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

policy = (src/'comphelper/source/misc/simplefileaccessinteraction.cxx').read_text()
constants = policy[policy.index('const sal_Int32 HANDLE_'):policy.index('SimpleFileAccessInteraction::SimpleFileAccessInteraction(')]
intercept = policy[policy.index('ucbhelper::InterceptedInteraction::EInterceptionState SimpleFileAccessInteraction::intercepted('):]
intercept = intercept[:intercept.index('\n}\n}')+2]
source = r'''
#include <cassert>
#include <functional>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <utility>
#define SAL_CALL
#define SAL_DLLPRIVATE
constexpr int operator""_ustr(const char16_t*,size_t) {return 1;}
namespace uno {
struct XComponentContext { int id; };
struct RuntimeException { explicit RuntimeException(int){} };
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
namespace awt {struct XWindow {}; }
namespace task {
struct XInteractionContinuation {};
struct XInteractionAbort {};
struct XInteractionRequest {
    int kind;
    bool getContinuations() const { return true; }
};
struct XInteractionHandler {
    virtual ~XInteractionHandler()=default;
    virtual void handle(const uno::Reference<XInteractionRequest>&) = 0;
};
struct Prompt final:XInteractionHandler {
    static inline int active = 0, handled = 0;
    static inline XInteractionRequest* last = nullptr;
    Prompt(){++active;}
    ~Prompt() override {--active;}
    void handle(const uno::Reference<XInteractionRequest>& r) override {
        ++handled; last=r.value.get();
    }
};
struct InteractionHandler {
    static inline awt::XWindow* expected=nullptr;
    static inline int calls = 0;
    static inline bool missing = false, empty = false;
    static inline std::function<void()> hook;
    static uno::Reference<XInteractionHandler> createWithParent(
        uno::Reference<uno::XComponentContext> context, uno::Reference<awt::XWindow> window) {
        assert(window.value.get()==expected);
        ++calls;
        assert(context->id == 7);
        if (missing) throw std::runtime_error("missing");
        if (empty) return {};
        if (hook) { auto cb=std::exchange(hook,{}); cb(); }
        return new Prompt;
    }
};
}
namespace ucb { struct XProgressHandler {}; }
namespace css {namespace awt=::awt; using namespace ::uno; namespace uno=::uno; namespace ucb=::ucb; namespace task=::task;}
namespace cppu {
template<class T> struct WeakImplHelper:T {};
template<class T> struct UnoType { static int get(){return 0;} };
}
namespace ucbhelper {
struct InterceptedInteraction {
    enum EInterceptionState {E_INTERCEPTED, E_NO_CONTINUATION_FOUND};
    struct InterceptedRequest { int Handle; };
    static uno::Reference<task::XInteractionContinuation> extractContinuation(bool,int) {
        return new task::XInteractionContinuation;
    }
};
}
namespace comphelper {
using sal_Int32=int;
''' + constants + r'''
int current = 7;
uno::Reference<uno::XComponentContext> getProcessComponentContext() {
    return new uno::XComponentContext{current};
}
struct SimpleFileAccessInteraction:task::XInteractionHandler {
    static inline int active = 0;
    uno::Reference<task::XInteractionHandler> m_xInterceptedHandler;
    using Policy=ucbhelper::InterceptedInteraction;
    Policy::EInterceptionState intercepted(const Policy::InterceptedRequest&,
                                           const uno::Reference<task::XInteractionRequest>&);
    void handle(const uno::Reference<task::XInteractionRequest>& r) override {
        assert(intercepted({r->kind},r)==Policy::E_INTERCEPTED);
    }
    explicit SimpleFileAccessInteraction(uno::Reference<task::XInteractionHandler> p)
        : m_xInterceptedHandler(p) {
        assert(p.is()); ++active;
    }
    ~SimpleFileAccessInteraction() override { --active; }
};
''' + intercept + r'''
}
namespace ucbhelper {
struct CommandEnvironment_Base {
    virtual uno::Reference<task::XInteractionHandler> getInteractionHandler() = 0;
    virtual uno::Reference<ucb::XProgressHandler> getProgressHandler() = 0;
};
}
namespace utl {
''' + prompt + r''';
}
''' + env + factory + r'''
int main() {
    checkInspection();
    using Factory = task::InteractionHandler;
    {
        FileEnvironment251 a,b;
        comphelper::current = 8;
        assert(!a.getProgressHandler().is() && !Factory::calls);
        auto first = a.getInteractionHandler();
        auto second = b.getInteractionHandler();
        assert(first.value == a.getInteractionHandler().value && first.value != second.value);
        Factory::missing = true;
        for (int i=0;i<3;++i) first->handle(new task::XInteractionRequest{i});
        assert(!Factory::calls);
        uno::Reference<task::XInteractionRequest> cert = new task::XInteractionRequest{3};
        uno::Reference<task::XInteractionRequest> auth = new task::XInteractionRequest{4};
        try { first->handle(cert); assert(false); } catch (std::runtime_error const&) {}
        Factory::missing = false;
        Factory::empty = true;
        try { first->handle(auth); assert(false); } catch (uno::RuntimeException const&) {}
        Factory::empty = false;
        assert(Factory::calls==2 && !task::Prompt::handled);
        first->handle(cert);
        assert(task::Prompt::last==cert.value.get());
        first->handle(auth);
        assert(task::Prompt::last==auth.value.get() && Factory::calls==3);
        Factory::hook=[&]{second->handle(cert);};
        second->handle(auth);
        assert(task::Prompt::active==2 && task::Prompt::handled==4 && Factory::calls==5);
        assert(task::Prompt::last==auth.value.get());
    }
    assert(!comphelper::SimpleFileAccessInteraction::active && !task::Prompt::active);
    {
        uno::Reference<awt::XWindow> win = new awt::XWindow;
        Factory::expected=win.value.get();
        auto stream=utl::filePolicy251(new uno::XComponentContext{7},win);
        win={};
        stream->handle(new task::XInteractionRequest{0});
        assert(Factory::calls==5);
        stream->handle(new task::XInteractionRequest{4});
        assert(Factory::calls==6);
    }
    assert(!comphelper::SimpleFileAccessInteraction::active && !task::Prompt::active);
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

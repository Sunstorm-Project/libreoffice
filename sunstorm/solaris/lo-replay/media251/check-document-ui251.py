# SPDX-License-Identifier: MPL-2.0
"""Exercise the generated document binding protocol with synchronous storage events."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
r = runpy.run_path(str(here/'document-ui251.py'))
src = Path(sys.argv[1])
doc = r['configuration'](r['ui']['document']((src/r['manager']).read_text()))
keys = r['shortcuts']((src/r['keys']).read_text())
model = r['model']((src/'sfx2/source/doc/sfxbasemodel.cxx').read_text())
block = r['block']
probe = block(model, '    auto pristine251 =', '    const Reference<rdf::XDocumentMetadataAccess> xDMA')
uri = (src/'unoxml/source/rdf/CURI.cxx').read_text()
assert 's_nsODF = u"http://docs.oasis-open.org/ns/office/1.2/meta/odf#"_ustr' in uri
for part in ('ContentFile', 'StylesFile'):
    assert f'ln = u"{part}"_ustr' in block(uri, 'case css::rdf::URIs::ODF_'+part.upper()+':', 'break;')
policy = block(model,'        auto* shell251 =','        Reference< embed::XStorage > xConfigStorage;')
for guard in ('bInitialized','m_bCreateTempStor','!state251->m_xDocStorage.is()',
              '!shell251->IsPreview()', '!comphelper::IsFuzzing()', '!= SfxObjectCreateMode::EMBEDDED'):
    assert guard in policy
assert model.index('framework::setDocumentMacroCallsAllowed(\n') < model.index(policy)
assert model.index(policy) < model.index('u"Configurations"_ustr',model.index(policy))
assert 'pending251.reset()' in block(doc,'void SAL_CALL UIConfigurationManager::dispose()', 'void SAL_CALL UIConfigurationManager::addEventListener')
assert doc.count('else if ( isReadOnly() )') == 3
assert keys.count('pending251.ensure();') == 9
assert keys.index('pending251.clear();') < keys.index('m_xDocumentRoot = xStorage;')
for method in ('getSettings','hasSettings','getShortCutManager','getImageManager'):
    assert 'ensureRoot251()' not in block(doc,'UIConfigurationManager::'+method+'(', '\n}')
for method in ('isReadOnly','hasStorage','createShortCutManager'):
    assert 'ensureRoot251()' in block(doc,'UIConfigurationManager::'+method+'(', '\n}')
binding = block(doc,'    std::optional<WeakReference<css::document::XStorageBasedDocument>> pending251;', '\nprivate:')
child = block((here/'pending-ui251.hxx').read_text(),'class PendingUI251','\n};')
source = r'''
#include <cassert>
#include <memory>
#include <optional>
#include <functional>
#include <stdexcept>
#include <string_view>
struct SolarMutexGuard {};
struct DisposedException {};
constexpr int operator""_ustr(const char16_t*,size_t) {return 0;}
namespace css {
namespace uno { struct RuntimeException { explicit RuntimeException(int) {} }; }
namespace document { struct XStorageBasedDocument {std::function<void()> getDocumentStorage;}; }
namespace ui {struct XUIConfigurationStorage {std::function<bool()> hasStorage;};}
}
template<class T> struct Reference {
    std::shared_ptr<T> p;
    bool is() const {return bool(p);}
    T* operator->() const {return p.get();}
};
namespace css::uno {
template<class T> struct WeakReference {
    std::weak_ptr<T> p;
    WeakReference(const Reference<T>& value):p(value.p){}
    operator Reference<T>() const {return {p.lock()};}
};
}
using css::uno::WeakReference;
using Parent251 = Reference<css::ui::XUIConfigurationStorage>;
using Document251 = Reference<css::document::XStorageBasedDocument>;
''' + child + r'''
};
struct Manager {
    Reference<int> m_xDocConfigStorage;
''' + binding + r'''
};
namespace metadata {
using OUString = std::u16string_view;
constexpr OUString operator""_ustr(const char16_t* s,size_t n) {return {s,n};}
namespace comphelper { bool IsFuzzing() {return false;} }
enum class SfxObjectCreateMode { NORMAL, EMBEDDED };
struct Shell {
    bool bInitialized=true, m_bCreateTempStor=true, named=false, preview=false;
    Reference<int> m_xDocStorage;
    SfxObjectCreateMode mode=SfxObjectCreateMode::NORMAL;
    Shell* Get_Impl() {return this;}
    bool HasName() {return named;}
    bool IsPreview() {return preview;}
    auto GetCreateMode() {return mode;}
};
struct Type {std::function<OUString()> getStringValue;};
struct Model {
    std::shared_ptr<Shell> m_pObjectShell=std::make_shared<Shell>();
    Reference<int> m_xDocumentMetadata;
    struct {bool isEmpty() {return true;}} m_sURL;
    Model* m_pData=this;
    struct SfxModelGuard {
        explicit SfxModelGuard(Model& m) {if(!m.m_pData) throw DisposedException{};}
    };
    int query(Reference<Type> i_xType) {
''' + probe + r'''
        return 1; // existing GetDMA path
    }
};
void check() {
    Model m;
    auto& shell=*m.m_pObjectShell;
    Reference<Type> type{std::make_shared<Type>()};
    int reads=0;
    type->getStringValue=[&] {++reads;return u"urn:bails";};
    assert(m.query({})==1 && m.query(type)==0 && reads==1);
    shell.named=true;
    assert(m.query(type)==1 && reads==1);
    shell.named=false;
    shell.m_xDocStorage.p=std::make_shared<int>(1);
    assert(m.query(type)==1 && reads==1);
    shell.m_xDocStorage.p.reset();
    type->getStringValue=[] {return u"http://docs.oasis-open.org/ns/office/1.2/meta/odf#StylesFile";};
    assert(m.query(type)==1);
    type->getStringValue=[] {return u"http://docs.oasis-open.org/ns/office/1.2/meta/odf#ContentFile";};
    assert(m.query(type)==1);
    type->getStringValue=[&] {m.m_xDocumentMetadata.p=std::make_shared<int>(1);return u"urn:bails";};
    assert(m.query(type)==1);
    m.m_xDocumentMetadata.p.reset();
    type->getStringValue=[&] {m.m_pData=nullptr;return u"urn:bails";};
    try {m.query(type);assert(false);} catch(DisposedException const&) {}
}
}
int main() {
    metadata::check();
    Manager manager;
    PendingUI251 images,keys;
    Document251 model{std::make_shared<css::document::XStorageBasedDocument>()};
    Parent251 owner{std::make_shared<css::ui::XUIConfigurationStorage>()};
    int opens = 0;
    owner->hasStorage = [&] {manager.ensureRoot251();return manager.m_xDocConfigStorage.is();};
    model->getDocumentStorage = [&] {
        if (++opens == 1) return;
        manager.pending251.reset();
        manager.m_xDocConfigStorage.p = std::make_shared<int>(3);
        keys.clear();
        images.clear();
    };
    manager.pending251.emplace(model);
    images.bind(owner);
    keys.bind(owner);
    assert(!opens);
    try {keys.ensure();assert(false);} catch (css::uno::RuntimeException const&) {}
    assert(opens==1 && manager.pending251);
    images.ensure();
    keys.ensure();
    manager.ensureRoot251();
    assert(opens==2 && *manager.m_xDocConfigStorage.p==3);
    images.bind(owner);
    images.clear();
    owner.p.reset();
    images.ensure();
    manager.pending251.emplace(model);
    model.p.reset();
    try {manager.ensureRoot251();assert(false);} catch (DisposedException const&) {}
    assert(opens==2);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'verify'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',exe],input=source,text=True,check=True)
    subprocess.run([exe],check=True)
print('Document UI guards, empty reads, missing storage, retry, child attachment and release passed')

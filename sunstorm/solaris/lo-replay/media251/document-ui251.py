# SPDX-License-Identifier: MPL-2.0
"""Defer only a genuinely new document's empty UI tree until a storage consumer."""
from pathlib import Path
import runpy

here = Path(__file__).resolve().parent
ui = runpy.run_path(str(here/'ui-storage251.py'))
once, block = ui['once'], ui['block']
folder = Path('framework/source/uiconfiguration')
manager = folder/'uiconfigurationmanager.cxx'
keys = Path('framework/source/accelerators/documentacceleratorconfiguration.cxx')
header = folder/'imagemanagerimpl.hxx'
include = '#include "pending-ui251.hxx"\n'


def metadata(s):
    # GetDMA constructs the transient document provider before the pending
    # manifest can answer an empty query. In particular, Writer probes the
    # paragraph classification graph while setting up the first view.
    start = s.index('SfxBaseModel::getMetadataGraphsWithType(')
    stop = s.index('\n}', start)
    anchor = '    const Reference<rdf::XDocumentMetadataAccess> xDMA(m_pData->GetDMA());'
    return s[:start] + once(s[start:stop], anchor, '''    // A new document without a repository can only have the two default
    // ODF file parts. Let the normal path resolve either part and every
    // explicit metadata operation, including validation of a null type.
    auto pristine251 = [this]() {
        auto* shell = m_pData->m_pObjectShell.get();
        if (!shell || m_pData->m_xDocumentMetadata.is() || !m_pData->m_sURL.isEmpty()
            || shell->HasName() || shell->IsPreview() || comphelper::IsFuzzing()
            || shell->GetCreateMode() == SfxObjectCreateMode::EMBEDDED)
            return false;
        auto* state = shell->Get_Impl();
        return state->bInitialized && state->m_bCreateTempStor && !state->m_xDocStorage.is();
    };
    if (i_xType.is() && pristine251())
    {
        const OUString type = i_xType->getStringValue();
        // An external URI may have populated the graph or closed the model.
        SfxModelGuard afterURI251(*this);
        if (pristine251()
            && type != u"http://docs.oasis-open.org/ns/office/1.2/meta/odf#ContentFile"_ustr
            && type != u"http://docs.oasis-open.org/ns/office/1.2/meta/odf#StylesFile"_ustr)
            return {};
    }

''' + anchor) + s[stop:]


def model(s):
    s = metadata(s)
    s = once(s, '#include <framework/documentmacrocalls.hxx>',
             include + '#include <comphelper/configuration.hxx>\n#include <framework/documentmacrocalls.hxx>')
    start = s.index('Reference< ui::XUIConfigurationManager2 > SfxBaseModel::getUIConfigurationManager2()')
    a,b = s[:start],s[start:]
    original = block(b, '        if ( xConfigStorage.is() )\n        {', '        else\n            xConfigStorage')
    # A storage change can be the result of any first document operation.
    # Assign the same media type when the initial binding happens there.
    setup = original[original.index('        {'):]
    a += '''static void initializeUIFolder251(const Reference<embed::XStorage>& xConfigStorage)
''' + setup + '\n'
    a = once(a, 'void SfxBaseModel::Notify(', '''static void initializeUIFolder251(const Reference<embed::XStorage>&);

void SfxBaseModel::Notify(''')
    before = '                if ( !xConfigStorage.is() )\n                    xConfigStorage = getDocumentSubStorage( aUIConfigFolderName, embed::ElementModes::READ );'
    a = once(a, before, before + '''
                else if (framework::pendingUI251(m_pData->m_xUIConfigurationManager))
                    initializeUIFolder251(xConfigStorage);''')
    b = once(b, original, '''        if ( xConfigStorage.is() )
            initializeUIFolder251(xConfigStorage);
''')
    marker = '        Reference< embed::XStorage > xConfigStorage;'
    return a + once(b, marker, '''        auto* shell251 = m_pData->m_pObjectShell.get();
        auto* state251 = shell251->Get_Impl();
        if (state251->bInitialized && state251->m_bCreateTempStor
            && !state251->m_xDocStorage.is()
            && !shell251->IsPreview() && !comphelper::IsFuzzing()
            && shell251->GetCreateMode() != SfxObjectCreateMode::EMBEDDED
            && framework::deferUI251(xNewUIConfMan, static_cast<document::XStorageBasedDocument*>(this)))
        {
            m_pData->m_xUIConfigurationManager = std::move(xNewUIConfMan);
            return m_pData->m_xUIConfigurationManager;
        }

''' + marker)


def configuration(s):
    s = once(s, '#include <utility>', include + '#include <utility>')
    s = once(s, '    bool hasMacroCalls();', '''    bool hasMacroCalls();
    std::optional<WeakReference<css::document::XStorageBasedDocument>> pending251;
    void ensureRoot251()
    {
        SolarMutexGuard guard;
        if (!pending251)
            return;
        Document251 document = *pending251;
        if (!document.is())
            throw DisposedException();
        // SfxObjectShell::GetStorage announces StorageChanged on first use.
        // Let the existing model listener bind the root exactly once.
        document->getDocumentStorage();
        if (pending251 || !m_xDocConfigStorage.is())
            throw css::uno::RuntimeException(u"Cannot open document UI storage"_ustr);
    }''')
    anchor = 'void setDocumentMacroCallsAllowed('
    s = once(s, anchor, '''bool deferUI251(const Reference<XUIConfigurationManager2>& manager, const Document251& owner)
{
    auto* local = dynamic_cast<UIConfigurationManager*>(manager.get());
    if (!local)
        return false;
    local->pending251.emplace(owner);
    return true;
}

bool pendingUI251(const Reference<XUIConfigurationManager2>& manager)
{
    auto* local = dynamic_cast<UIConfigurationManager*>(manager.get());
    return local && local->pending251.has_value();
}

''' + anchor)
    s = once(s, '        m_xDocConfigStorage.clear();', '''        pending251.reset();
        m_xDocConfigStorage.clear();''')
    s = once(s, '    m_xDocConfigStorage = Storage;', '''    if (pending251)
    {
        pending251.reset();
        // Any empty lookups before attachment referred to no storage.
        for (auto& type : m_aUIElements)
            type.bLoaded = false;
    }
    m_xDocConfigStorage = Storage;''')
    if s.count('else if ( m_bReadOnly )') != 3:
        raise ValueError('review UI mutations')
    s = s.replace('else if ( m_bReadOnly )','else if ( isReadOnly() )')
    for marker in ('    return m_bReadOnly;', '    return m_xDocConfigStorage.is();',
                   '    return createDocumentAcceleratorConfiguration(m_xContext, m_xDocConfigStorage, m_bMacroCallsAllowed);'):
        s = once(s, marker, '    ensureRoot251();\n'+marker)
    s = once(s, '            {"UserConfigStorage", Any(m_xDocConfigStorage)},', '''            {"UserConfigStorage", Any(m_xDocConfigStorage)},
            {"PendingUI251", Any(pending251 ? Parent251(this) : Parent251())},''')
    marker = '                                                             m_bMacroCallsAllowed);'
    return once(s, marker, marker + '''
        if (pending251)
            deferKeys251(m_xAccConfig, this);''')


def shortcuts(s):
    s = once(s, '#include <vcl/svapp.hxx>', include+'#include <vcl/svapp.hxx>')
    start = '    void setMacroCallsAllowed(bool bAllowed)'
    code = '    PendingUI251 pending251;\n'
    for name,args,params in (
        ('setKeyEvent','const css::awt::KeyEvent& key, const OUString& command','key, command'),
        ('removeKeyEvent','const css::awt::KeyEvent& key','key'),
        ('removeCommandFromAllKeyEvents','const OUString& command','command'),
        ('store','',''),('reset','',''),('reload','',''),('isReadOnly','',''),
        ('storeToStorage','const css::uno::Reference<css::embed::XStorage>& storage','storage')):
        result = 'sal_Bool' if name=='isReadOnly' else 'void'
        code += f'''    {result} SAL_CALL {name}({args}) override
    {{
        pending251.ensure();
        return XMLBasedAcceleratorConfiguration::{name}({params});
    }}
'''
    s = once(s, start, code + '\n'+start)
    s = once(s, '        m_xDocumentRoot = xStorage;', '''        pending251.clear();
        m_xDocumentRoot = xStorage;''')
    s = once(s, '    return m_xDocumentRoot.is();', '    pending251.ensure();\n    return m_xDocumentRoot.is();')
    marker = 'void setDocumentAcceleratorMacroCallsAllowed('
    return once(s, marker, '''void deferKeys251(const css::uno::Reference<css::ui::XAcceleratorConfiguration>& keys,
                  const Parent251& parent)
{
    auto* child = dynamic_cast<DocumentAcceleratorConfiguration*>(keys.get());
    if (!child)
        throw css::uno::RuntimeException(u"Unexpected document shortcut manager"_ustr);
    child->pending251.bind(parent);
}

''' + marker)


def images(root):
    path = root/header
    h = once(path.read_text(), '#include <mutex>', include+'#include <mutex>')
    path.write_text(once(h,'            void                                      implts_initialize();',
                         '''            PendingUI251 pending251;
            void refreshMode251();
            void                                      implts_initialize();'''))
    path = root/folder/'imagemanagerimpl.cxx'
    s = path.read_text()
    mode = block(s,'    if ( m_xUserConfigStorage.is() )\n    {\n        uno::Reference< XPropertySet >', '    implts_initialize();')
    s = once(s,mode,'    refreshMode251();\n')
    marker = 'void ImageManagerImpl::implts_initialize()'
    s = once(s,marker,'''void ImageManagerImpl::refreshMode251()
{
    m_bReadOnly = true;
    m_bShouldReloadRWOnStore = false;
''' + mode + '}\n\n' + marker)
    marker = '            else if ( aPropValue.Name == "ModuleIdentifier" )'
    s = once(s,marker,'''            else if ( aPropValue.Name == "PendingUI251" )
            {
                Parent251 parent;
                if (aPropValue.Value >>= parent)
                    pending251.bind(parent);
            }
''' + marker)
    s = once(s,'        m_xUserConfigStorage.clear();','        pending251.clear();\n        m_xUserConfigStorage.clear();')
    if s.count('        if ( m_bReadOnly )') != 2:
        raise ValueError('review image mutations')
    s = s.replace('        if ( m_bReadOnly )','        pending251.ensure();\n        if ( m_bReadOnly )')
    path.write_text(once(s,'    return m_bReadOnly;','    pending251.ensure();\n    return m_bReadOnly;'))
    path = root/folder/'imagemanager.cxx'
    path.write_text(once(path.read_text(),'    m_pImpl->m_xUserConfigStorage = Storage;', '''    m_pImpl->pending251.clear();
    m_pImpl->m_xUserConfigStorage = Storage;
    m_pImpl->refreshMode251();'''))


def apply(src, root, control):
    for path,edit in ((manager,configuration),(keys,shortcuts)):
        s = (src/path).read_text()
        if path == manager:
            s = ui['document'](s)
        (root/path).parent.mkdir(exist_ok=True,parents=True)
        with (root/path).open('x') as out:
            out.write(s if control else edit(s))
    if not control:
        images(root)

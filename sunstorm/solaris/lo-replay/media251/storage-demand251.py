# SPDX-License-Identifier: MPL-2.0
"""Keep user interactions and embedded persistence out of metadata-only work."""
from pathlib import Path


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review storage demand boundary', old))
    return text.replace(old, new)


prompt = '''SAL_DLLPRIVATE css::uno::Reference<css::task::XInteractionHandler> filePolicy251(
    const css::uno::Reference<css::uno::XComponentContext>& context,
    const css::uno::Reference<css::awt::XWindow>& window)'''


def streams(s):
    # Only the filtered path hides its parent behind XInteractionHandler.
    # Direct clients may query arbitrary additional UI interfaces.
    s = once(s, 'namespace utl\n{', 'namespace utl\n{\n' + prompt + ';')
    for ensure in ('true /* bEnsureFileExists */', '!bFileExists'):
        tail = '    return lcl_CreateStream( rFileName, eOpenMode, xIHScoped,'
        start = s.index('    // related tdf#99312')
        end = s.index('\n}',start)
        block = s[start:end]
        if (block.count('InteractionHandler::createWithParent(')!=1 or
                block.count('new comphelper::SimpleFileAccessInteraction(xIH)')!=1 or
                block.count(ensure)!=2 or tail not in block or
                'if (!bUseSimpleFileAccessInteraction)' not in block):
            raise ValueError('review stream interaction scope')
        s = once(s,block,'''    auto context = comphelper::getProcessComponentContext();
    Reference<XInteractionHandler> handler;
    if (bUseSimpleFileAccessInteraction)
        handler = filePolicy251(context, xParentWin);
    else
        handler = css::task::InteractionHandler::createWithParent(context, xParentWin);
    return lcl_CreateStream(rFileName, eOpenMode, handler, '''+ensure+''');''')
    return s


def commands(s):
    # A content provider is free to retain the environment. Preserve the
    # context and the per-environment identity of the interception policy.
    s = once(s, '#include <vector>', '''#include <vector>
#include <mutex>
#include <cppuhelper/implbase.hxx>
#include <com/sun/star/awt/XWindow.hpp>
#include <com/sun/star/task/XInteractionRequest.hpp>
#include <com/sun/star/ucb/XProgressHandler.hpp>
#include <com/sun/star/uno/XComponentContext.hpp>''')
    start = s.index('    css::uno::Reference< css::task::XInteractionHandler > xIH(')
    end = s.index('\n}', start)
    body = s[start:end]
    if body.count('new comphelper::SimpleFileAccessInteraction( xIH )') != 1 or body.count('InteractionHandler::createWithParent(') != 1:
        raise ValueError('review file interaction policy')
    s = once(s, body, '''    return new FileEnvironment251;''')
    marker = 'namespace {'
    s = once(s,marker,'namespace utl {\n'+prompt+';\n}\n\n'+marker)
    default = 'css::uno::Reference< css::ucb::XCommandEnvironment > utl::UCBContentHelper::getDefaultCommandEnvironment()'
    s = once(s, default, 'namespace utl {\n'+prompt+'''
{
    css::uno::Reference<css::task::XInteractionHandler> prompt = new FilePrompt251(context, window);
    return new comphelper::SimpleFileAccessInteraction(prompt);
}
}

''' + default)
    anchor = 'OUString canonic(OUString const & url) {'
    return once(s, anchor, '''// Retained by one command only. Service construction and forwarding may
// enter UNO again, so neither runs under the publication lock.
class FileHandlerSlot251
{
    using Handler = css::uno::Reference<css::task::XInteractionHandler>;
    std::mutex mutex;
    Handler handler;

public:
    template<class Factory> Handler get(Factory make)
    {
        {
            std::lock_guard guard(mutex);
            if (handler.is())
                return handler;
        }
        Handler candidate = make();
        std::lock_guard guard(mutex);
        if (!handler.is())
            handler = candidate;
        return handler;
    }
};

// SimpleFileAccessInteraction handles ordinary file errors itself. Only
// requests it forwards (including authentication and certificates) need UI.
class FilePrompt251 final : public cppu::WeakImplHelper<css::task::XInteractionHandler>
{
    css::uno::Reference<css::uno::XComponentContext> const context;
    css::uno::Reference<css::awt::XWindow> const window;
    FileHandlerSlot251 parent;

public:
    FilePrompt251(const css::uno::Reference<css::uno::XComponentContext>& ctx,
                  const css::uno::Reference<css::awt::XWindow>& win)
        : context(ctx), window(win) {}

    void SAL_CALL handle(const css::uno::Reference<css::task::XInteractionRequest>& request) override
    {
        auto target = parent.get([this] {
            return css::task::InteractionHandler::createWithParent(context, window);
        });
        if (!target.is())
            throw css::uno::RuntimeException(u"Missing file interaction handler"_ustr);
        target->handle(request);
    }
};

class FileEnvironment251 final : public ucbhelper::CommandEnvironment_Base
{
    css::uno::Reference<css::uno::XComponentContext> const context =
        comphelper::getProcessComponentContext();
    FileHandlerSlot251 policy;

public:
    css::uno::Reference<css::task::XInteractionHandler> SAL_CALL getInteractionHandler() override
    {
        return policy.get([this] { return utl::filePolicy251(context, {}); });
    }

    css::uno::Reference<css::ucb::XProgressHandler> SAL_CALL getProgressHandler() override
    {
        return {};
    }
};

''' + anchor)


def shell(s):
    old = '        pImpl->mxObjectContainer.reset(new comphelper::EmbeddedObjectContainer( const_cast<SfxObjectShell*>(this)->GetStorage(), GetModel() ));'
    return once(s, old, '''    {
        // Link policy and the in-memory object list need no ZIP package.
        // During import the model guard can still reject storage calls.
        auto model = GetModel();
        const bool pending = pImpl->bInitialized && pImpl->m_bCreateTempStor
            && !pImpl->m_xDocStorage.is() && model.is();
        auto storage = pending ? pImpl->m_xDocStorage : const_cast<SfxObjectShell*>(this)->GetStorage();
        pImpl->mxObjectContainer.reset(new comphelper::EmbeddedObjectContainer(storage, model));
    }''')


def container(s):
    if s.count('mxStorage') != 42:
        raise ValueError('review embedded persistence consumers')
    # Keep constructor, ownership, switch and teardown operations on the raw
    # reference. Persisting streams, images, copies and moves need the owner.
    start = s.index('bool EmbeddedObjectContainer::HasEmbeddedObject( const OUString&')
    s = s[:start] + s[start:].replace('pImpl->mxStorage', 'pImpl->storage251()')
    s = s.replace('mxImageStorage = mxStorage->', 'mxImageStorage = storage251()->')
    s = once(s, '#include <optional>', '''#include <optional>
#include <utility>
#include <com/sun/star/document/XStorageBasedDocument.hpp>''')
    s = once(s, '    bool mbOwnsStorage : 1;', '''    bool mbOwnsStorage : 1;
    bool pending251 : 1 = false;

    const uno::Reference<embed::XStorage>& storage251()
    {
        if (pending251)
        {
            // Resolve via the original weak model, never an unrelated temporary
            // package. GetStorage sets up the document and notifies listeners.
            uno::Reference<document::XStorageBasedDocument> owner(m_xModel.get(), uno::UNO_QUERY_THROW);
            auto storage = owner->getDocumentStorage();
            // A storage listener can switch persistence during the callback.
            if (pending251)
            {
                if (!storage.is())
                    throw io::IOException(u"Missing document storage"_ustr);
                mxStorage = std::move(storage);
                pending251 = false;
            }
        }
        return mxStorage;
    }''')
    s = once(s, '    pImpl->m_xModel = xModel;', '''    pImpl->m_xModel = xModel;
    pImpl->pending251 = !rStor.is() && xModel.is();''')
    return once(s, '''    pImpl->mxStorage = rStor;
    pImpl->mbOwnsStorage = false;
}''', '''    pImpl->mxStorage = rStor;
    pImpl->pending251 = false;
    pImpl->mbOwnsStorage = false;
}''')


def inspection(s):
    # connectController -> UpdateDocument_Impl runs the document checks
    # even for InitNew. GetStorage would create the very package being
    # examined. Never cache this result across a notification or callback.
    anchor = 'bool SfxObjectShell::DocumentUIConfigurationHasMacroCalls_Impl()\n{'
    s = once(s, anchor, '''namespace {
bool noPackageEntries251(SfxObjectShell& shell)
{
    auto* medium = shell.GetMedium();
    if (!medium || shell.GetCreateMode() != SfxObjectCreateMode::STANDARD
        || shell.HasName() || !medium->GetName().isEmpty() || shell.IsPreview()
        || medium->HasStorage_Impl())
        return false;
    auto* state = shell.Get_Impl();
    return state->bInitialized && state->m_bCreateTempStor && !state->m_xDocStorage.is();
}
}

''' + anchor + '''
    if (noPackageEntries251(*this))
        return false;''')
    marker = 'void SfxObjectShell::CheckEncryption_Impl( const uno::Reference< task::XInteractionHandler >& xHandler )\n{'
    return once(s, marker, marker + '''
    if (noPackageEntries251(*this))
        return;''')


def model(s):
    # Never force storage just to enumerate child names or read a missing
    # child on an unmaterialized document. Do not intercept create modes.
    for entry, condition, result in (
        ('getDocumentSubStorage(', 'nMode == embed::ElementModes::READ && ', 'xResult'),
        ('getDocumentSubStoragesNames()', '', 'aResult'),
    ):
        start = s.index('SAL_CALL SfxBaseModel::'+entry)
        end = s.index('\n}', start)
        anchor = '    if ( m_pData->m_pObjectShell.is() )\n    {\n'
        s = s[:start] + once(s[start:end], anchor, anchor + f'''        auto* state = m_pData->m_pObjectShell->Get_Impl();
        if ({condition}state->m_bCreateTempStor && !state->m_xDocStorage.is())
            return {result};
''') + s[end:]
    return s


units = {'unotools/source/ucbhelper/ucbhelper.cxx': commands,
         'unotools/source/ucbhelper/ucbstreamhelper.cxx': streams,
         'sfx2/source/doc/objembed.cxx': shell,
         'comphelper/source/container/embeddedobjectcontainer.cxx': container}


def apply(src, dest, control):
    for path, edit in units.items():
        text = (src/path).read_text()
        target = dest/path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('x') as out:
            out.write(text if control else edit(text))

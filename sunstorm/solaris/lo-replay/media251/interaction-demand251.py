"""Keep UUI registration and parent properties available without dialog code."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

library = 'libsstinteraction.so'
original = 'com_sun_star_comp_uui_UUIInteractionHandler_get_implementation'
entry = 'sst_interaction_handler_v1'


def change(src, old, new, count=1):
    if src.count(old) != count:
        raise ValueError('review interaction handler: '+old)
    return src.replace(old, new)


def transform(src):
    src = change(src, '#include "iahndl.hxx"', '''#include <osl/module.hxx>
#include <mutex>
#include <com/sun/star/uno/XComponentContext.hpp>
#include <com/sun/star/beans/UnknownPropertyException.hpp>''')
    src = change(src, '    UUIInteractionHelper m_pImpl;', '''    uno::Reference<uno::XComponentContext> m_context;
    uno::Reference<awt::XWindow> m_parent;
    OUString m_message;
    uno::Reference<task::XInteractionHandler2> m_handler;
    std::mutex m_mutex;
    uno::Reference<task::XInteractionHandler2> provider();''')
    src = change(src, 'm_pImpl(rxContext)', 'm_context(rxContext)')
    src = change(src, '            m_pImpl.SetParentWindow(xWindow);', '''            std::unique_lock lock(m_mutex);
            if (m_handler.is())
                uno::Reference<beans::XPropertySet>(m_handler, uno::UNO_QUERY_THROW)
                    ->setPropertyValue(rPropertyName, rValue);
            m_parent = xWindow;''')
    src = change(src, '            return uno::Any(m_pImpl.GetParentWindow());',
                 '''            std::unique_lock lock(m_mutex);
            return uno::Any(m_parent);''')
    src = change(src, '''    m_pImpl.SetParentWindow(xWindow);
    m_pImpl.setContext(aContext);''', '''    std::unique_lock lock(m_mutex);
    if (m_handler.is())
        uno::Reference<lang::XInitialization>(m_handler, uno::UNO_QUERY_THROW)->initialize(rArguments);
    m_parent = xWindow;
    m_message = aContext;''')
    start = src.index('void SAL_CALL\nUUIInteractionHandler::handle(')
    stop = src.index('\n}\n\nextern "C"', start)
    if src[start:stop].count('m_pImpl.handleRequest(') != 2:
        raise ValueError('review UUI dispatch')
    src = src[:start] + r'''using Construct = uno::XInterface * (SAL_CALL *)(uno::XComponentContext *,
    uno::Sequence<uno::Any> const &);

void anchor() {}

Construct resolve() {
    osl::Module module;
    if (!module.loadRelative(&anchor, u"libuuilo.so"_ustr, SAL_LOADMODULE_LAZY | SAL_LOADMODULE_GLOBAL))
        throw uno::RuntimeException(u"Cannot load libuuilo.so for interaction request"_ustr);
    auto factory = reinterpret_cast<Construct>(module.getFunctionSymbol(
        "com_sun_star_comp_uui_UUIInteractionHandler_get_implementation"));
    if (!factory)
        throw uno::RuntimeException(u"Missing UUI interaction constructor in libuuilo.so"_ustr);
    module.release();
    return factory;
}

uno::Reference<task::XInteractionHandler2> UUIInteractionHandler::provider()
{
    // The registered UUI constructor only stores its context. Its initializer
    // stores the parent and context string. Never hold this lock during a prompt.
    static Construct const construct = resolve();
    std::unique_lock lock(m_mutex);
    if (!m_handler.is()) {
        uno::Reference<uno::XInterface> object(construct(m_context.get(), {}), SAL_NO_ACQUIRE);
        uno::Reference<lang::XInitialization>(object, uno::UNO_QUERY_THROW)
            ->initialize({uno::Any(m_parent), uno::Any(m_message)});
        m_handler.set(object, uno::UNO_QUERY_THROW);
    }
    return m_handler;
}

void SAL_CALL UUIInteractionHandler::handle(
    uno::Reference<task::XInteractionRequest> const & request)
{
    provider()->handle(request);
}

sal_Bool SAL_CALL UUIInteractionHandler::handleInteractionRequest(
    uno::Reference<task::XInteractionRequest> const & request)
{
    return provider()->handleInteractionRequest(request);
}
''' + src[stop:]
    return change(src, '\n'+original+'(', '\n'+entry+'(')


def registry(data):
    # Split around the handler to preserve implementation enumeration order.
    prefix = '<component loader="com.sun.star.loader.SharedLibrary" environment="gcc3" uri="vnd.sun.star.expand:$LO_LIB_DIR/'
    tag = prefix+'libuuilo.so">'
    if data.count(tag) != 1:
        raise ValueError('unexpected UUI component')
    left, rest = data.split(tag)
    body, right = rest.split('</component>', 1)
    start = body.index('<implementation name="com.sun.star.comp.uui.UUIInteractionHandler"')
    end = body.index('</implementation>', start)+len('</implementation>')
    new = change(body[start:end], 'constructor="'+original+'"', 'constructor="'+entry+'"')
    result = (left+tag+body[:start]+'</component>'+prefix+library+'">'+new+
              '</component>'+tag+body[end:]+'</component>'+right)
    def inventory(text):
        return [(c.get('loader'), c.get('environment'), c.get('uri'), ET.tostring(i))
                for c in ET.fromstring(text) for i in c]
    if inventory(data) != inventory(result.replace(library, 'libuuilo.so').replace(entry, original)):
        raise ValueError('service inventory changed')
    return result


if __name__ == '__main__':
    Path(sys.argv[2]).write_text(transform(Path(sys.argv[1]).read_text()))

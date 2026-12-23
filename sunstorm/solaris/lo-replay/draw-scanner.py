# SPDX-License-Identifier: MPL-2.0
"""Construct Draw's scanner and callback only for the two scanner commands."""
from pathlib import Path
import sys

signature = '''bool ensureScanner251(DrawViewShell* parent,
                      uno::Reference<scanner::XScannerManager2>& manager,
                      uno::Reference<lang::XEventListener>& listener)'''

ensure = signature + '''
{
    if (manager.is())
        return true;
    try
    {
        auto requested = scanner::ScannerManager::create(comphelper::getProcessComponentContext());
        // Publish only a complete pair. A failed request can be retried.
        if (!manager.is())
        {
            listener = new ScannerEventListener(parent);
            manager = std::move(requested);
        }
        return true;
    }
    catch (DeploymentException const &)
    {
        SAL_INFO("sd", "Scanner manager not available");
    }
    catch (Exception const &)
    {
        DBG_UNHANDLED_EXCEPTION("sd");
    }
    return false;
}
'''

available = '''// Enumeration uses the service manager's registration wrappers. Do not
// construct the scanner or probe devices merely to set the command state.
static bool scannerRegistered251()
{
    try
    {
        uno::Reference<css::container::XContentEnumerationAccess> access(
            comphelper::getProcessComponentContext()->getServiceManager(), UNO_QUERY_THROW);
        auto providers = access->createContentEnumeration(
            u"com.sun.star.scanner.ScannerManager"_ustr);
        return providers.is() && providers->hasMoreElements();
    }
    catch (Exception const &)
    {
        DBG_UNHANDLED_EXCEPTION("sd");
        return false;
    }
}
'''

state = '''    if (!mxScannerManager.is()
        && (rSet.GetItemState(SID_TWAIN_SELECT) == SfxItemState::DEFAULT
            || rSet.GetItemState(SID_TWAIN_TRANSFER) == SfxItemState::DEFAULT)
        && !scannerRegistered251())'''

initialize = '''    const uno::Reference< uno::XComponentContext >& xContext( ::comphelper::getProcessComponentContext() );

    try
    {
        mxScannerManager = scanner::ScannerManager::create( xContext );

        mxScannerListener = new ScannerEventListener( this );
    }
    catch (DeploymentException const &)
    {
        SAL_INFO("sd", "Scanner manager not available");
    }
    catch (Exception const &)
    {
        // Eat the exception and log it
        // We can still continue if scanner manager is not available.
        DBG_UNHANDLED_EXCEPTION("sd");
    }

'''


def one(text, old, new):
    if text.count(old) != 1:
        raise ValueError('review Draw scanner: '+old[:72])
    return text.replace(old, new)


def apply(sources):
    owner, commands, states = (sources['drviews'+c] for c in 'a27')
    if any('ensureScanner251' in s or 'scannerRegistered251' in s for s in sources.values()):
        raise ValueError('already transformed')
    owner = one(owner, initialize, '')
    start = 'DrawViewShell::DrawViewShell('
    owner = one(owner, start, ensure+'\n'+start)
    ns = 'namespace sd {\n'
    commands = one(commands, ns, ns+'\n'+signature+';\n')
    old = 'if( mxScannerManager.is() )'
    for slot in ('SID_TWAIN_SELECT', 'SID_TWAIN_TRANSFER'):
        a = commands.index('case '+slot+':')
        b = commands.index('mxScannerManager->getAvailableScanners()', a)
        commands = commands[:a]+one(commands[a:b], old,
            'if (ensureScanner251(this, mxScannerManager, mxScannerListener))')+commands[b:]
    inc = '#include <comphelper/processfactory.hxx>'
    states = one(states, inc, inc+'''
#include <comphelper/diagnose_ex.hxx>
#include <com/sun/star/container/XContentEnumerationAccess.hpp>
#include <com/sun/star/container/XEnumeration.hpp>
#include <com/sun/star/lang/XMultiComponentFactory.hpp>
#include <com/sun/star/uno/XComponentContext.hpp>''')
    states = one(states, ns, ns+'\n'+available)
    states = one(states, '    if( !mxScannerManager.is() )', state)
    return dict(drviewsa=owner, drviews2=commands, drviews7=states)


def read(root):
    return {n: (root/'sd/source/ui/view'/(n+'.cxx')).read_text()
            for n in ('drviewsa', 'drviews2', 'drviews7')}


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        sys.exit('usage: draw-scanner.py SOURCE_TREE [OUTPUT_DIRECTORY]')
    src = Path(sys.argv[1])
    dest = Path(sys.argv[2]) if len(sys.argv) == 3 else src/'sd/source/ui/view'
    for name, text in apply(read(src)).items():
        (dest/(name+'.cxx')).write_text(text)

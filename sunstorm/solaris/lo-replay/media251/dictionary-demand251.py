# SPDX-License-Identifier: MPL-2.0
"""Keep the UNO dictionary event source independent of dictionary contents."""
from pathlib import Path

unit = 'linguistic/source/dlistimp.cxx'
header = Path('changed/linguistic/source/dlistimp.hxx')


def once(text, old, new):
    if text.count(old)!=1:
        raise ValueError('review dictionary lifetime around '+old[:55])
    return text.replace(old,new)


def apply(src, out, control=False):
    target = out/'changed'/unit
    target.parent.mkdir(parents=True,exist_ok=True)
    source = (src/unit).read_text()
    h = (src/header.relative_to('changed')).read_text()
    if not control:
        # Only DicList owns this private header. No public UNO layout changes.
        h = once(h,'    LinguOptions    aOpt;\n','')
        h = once(h,'if ( !bInCreation && aDicList.empty() )',
                   'if ( !bInCreation && !bDisposing && aDicList.empty() )')
        if source.count('aOpt.')!=1 or source.count('mxExitListener')!=3:
            raise ValueError('review dictionary options and exit hooks')
        lookup = (src/'unotools/source/config/lingucfg.cxx').read_text()
        if 'case UPH_ACTIVE_DICTIONARIES : { aRes <<= rOpt.aActiveDics; break;' not in ' '.join(lookup.split()):
            raise ValueError('review active dictionary setting')
        source = once(source,'#include "lngopt.hxx"', '''#include "lngopt.hxx"
#include <unotools/lingucfg.hxx>
#include <unotools/linguprops.hxx>''')
        source = once(source,'''
    mxExitListener = new MyAppExitListener( *this );
    mxExitListener->Activate();
''','')
        source = once(source,'    mxExitListener->Deactivate();','''    if (mxExitListener.is())
        mxExitListener->Deactivate();''')
        source = once(source,'    bInCreation = true;', '''    // Listener-only clients have nothing to save. Mark the list busy
    // before asking UNO for the desktop or settings (both may reenter).
    bInCreation = true;
    struct Creation {
        bool& busy;
        ~Creation() { busy = false; }
    } creation{bInCreation};
    const auto aActiveDics = SvtLinguConfig().GetProperty(UPH_ACTIVE_DICTIONARIES)
        .get<uno::Sequence<OUString>>();
    if (!mxExitListener.is())
    {
        rtl::Reference<MyAppExitListener> listener(new MyAppExitListener(*this));
        listener->Activate();
        mxExitListener = std::move(listener);
    }
    if (bDisposing)
        return;
''')
        source = once(source,'    const uno::Sequence< OUString > aActiveDics( aOpt.GetActiveDics() );\n','')
        source = once(source,'    mxDicEvtLstnrHelper->EndCollectEvents();\n\n    bInCreation = false;',
                             '    mxDicEvtLstnrHelper->EndCollectEvents();')
    with target.open('x') as f:
        f.write(source)
    with (out/header).open('x') as f:
        f.write(h)

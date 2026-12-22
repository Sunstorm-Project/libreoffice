# SPDX-License-Identifier: MPL-2.0
"""Use EditEngine's existing lazy hyphenator for background shape text."""
from pathlib import Path
import sys

unit = Path('svx/source/unodraw/unoshtxt.cxx')


def render(source):
    # The adapter is translation-unit private. Fail on new manager uses so
    # a future rebase cannot silently remove another service request.
    changes = (
        ('#include <com/sun/star/linguistic2/LinguServiceManager.hpp>\n'
         '#include <comphelper/processfactory.hxx>', '#include <editeng/unolingu.hxx>'),
        ('    css::uno::Reference< css::linguistic2::XLinguServiceManager2 > m_xLinguServiceManager;\n', ''),
        ("""            if (!comphelper::IsFuzzing())
            {
                if ( !m_xLinguServiceManager.is() )
                {
                    const css::uno::Reference< css::uno::XComponentContext >& xContext( ::comphelper::getProcessComponentContext() );
                    m_xLinguServiceManager.set(css::linguistic2::LinguServiceManager::create(xContext));
                }

                css::uno::Reference< css::linguistic2::XHyphenator > xHyphenator = m_xLinguServiceManager->getHyphenator();""",
         """            if (!comphelper::IsFuzzing())
            {
                // Use the same deferred XHyphenator as the drawing outliner.
                // Import and export can visit every shape without breaking a line.
                auto xHyphenator = LinguMgr::GetHyphenator();"""),
    )
    for old, new in changes:
        if source.count(old) != 1:
            raise ValueError('review shape linguistic service setup at '+old.splitlines()[0])
        source = source.replace(old, new)
    if ('m_xLinguServiceManager' in source or 'getProcessComponentContext' in source
            or source.count('mpOutliner->SetHyphenator(') != 1):
        raise ValueError('review other shape service consumers')
    return source


def apply(src, out):
    data = render((src/unit).read_text())
    target = out/unit
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('w' if src == out else 'x') as stream:
        stream.write(data)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    apply(root, root)

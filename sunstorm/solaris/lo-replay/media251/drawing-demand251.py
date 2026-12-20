"""Defer optional SdrModel allocations without changing the public model layout."""
from pathlib import Path
import sys

unit = Path('svx/source/svdraw/svdmodel.cxx')


def change(s, old, new):
    if s.count(old) != 1:
        raise ValueError('drawing model changed at '+old)
    return s.replace(old, new)


def render(s):
    if s.count('m_pChainingOutliner') != 5 or s.count('mpImpl->mpTheme') != 4:
        raise ValueError('review new outliner or theme consumers')
    s = change(s, '''    /* Start Text Chaining related code */
    // Initialize Chaining Outliner
    m_pChainingOutliner = SdrMakeOutliner( OutlinerMode::TextObject, *this );
    ImpSetOutlinerDefaults(m_pChainingOutliner.get(), true);

''', '')
    s = change(s, '    m_pChainingOutliner->SetTextObj(pObj);', '''    if (!m_pChainingOutliner)
    {
        // Drawing models are created mutable. Keep the existing const getter
        // and initialize the private editor against the current model pool.
        auto& model = *const_cast<SdrModel*>(this);
        auto editor = SdrMakeOutliner(OutlinerMode::TextObject, model);
        model.ImpSetOutlinerDefaults(editor.get(), true);
        model.m_pChainingOutliner = std::move(editor);
    }
    m_pChainingOutliner->SetTextObj(pObj);''')
    s = change(s, '        , mpTheme(new model::Theme(u"Office"_ustr))\n', '')
    s = change(s, '    bool mbIgnoreDeferredChanges = false;', '''    bool mbIgnoreDeferredChanges = false;
    bool mbNeedsDefaultTheme = true;''')
    s = change(s, '    mpImpl->initTheme();\n', '')
    s = change(s, '        mpTheme->setColorSet(pDefaultColorSet);', '''        auto theme = std::make_shared<model::Theme>(u"Office"_ustr);
        theme->setColorSet(pDefaultColorSet);
        if (mbNeedsDefaultTheme)
        {
            mpTheme = std::move(theme);
            mbNeedsDefaultTheme = false;
        }''')
    s = change(s, '    mpImpl->mpTheme = pTheme;', '''    // An explicitly empty theme is distinct from an unrequested default.
    mpImpl->mbNeedsDefaultTheme = false;
    mpImpl->mpTheme = pTheme;''')
    s = change(s, '    return mpImpl->mpTheme;', '''    if (mpImpl->mbNeedsDefaultTheme)
        mpImpl->initTheme();
    return mpImpl->mpTheme;''')
    return change(s, '''    if (mpImpl->mpTheme)
    {
        mpImpl->mpTheme->dumpAsXml(pWriter);''','''    if (const auto& theme = getTheme())
    {
        theme->dumpAsXml(pWriter);''')


if __name__ == '__main__':
    src, dst = map(Path, sys.argv[1:])
    if (src/unit).resolve() == (dst/unit).resolve():
        raise ValueError('use a separate working tree')
    text = render((src/unit).read_text())
    (dst/unit).parent.mkdir(parents=True, exist_ok=True)
    (dst/unit).write_text(text)

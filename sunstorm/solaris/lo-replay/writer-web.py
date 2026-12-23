"""Keep unused Writer settings out of startup and shared profile files."""
from pathlib import Path
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('unexpected Writer source near '+old)
    return text.replace(old, new)


def clean_loads(root):
    # Loading an existing value must not commit the entire preference group.
    # Explicit user setters keep the default that marks real changes dirty.
    source = root/'sw/source/uibase/config/usrpref.cxx'
    text = source.read_text()
    for group, setter in [('SwContentViewConfig', 'SetDefaultZoom'),
                          ('SwFmtAidsAutoComplConfig', 'SetEncloseWithCharactersOn')]:
        start = text.index('void '+group+'::Load()')
        end = text.index('\n}', start)
        old = 'm_rParent.'+setter+'(bSet);'
        new = 'm_rParent.'+setter+'(bSet, true);'
        text = text[:start]+once(text[start:end], old, new)+text[end:]
    source.write_text(text)


def adapt(root):
    clean_loads(root)
    options = root/'sw/inc/modcfg.hxx'
    module = root/'sw/inc/swmodule.hxx'
    config = root/'sw/source/uibase/config/modcfg.cxx'
    app = root/'sw/source/uibase/app/swmodule.cxx'
    h, m, c, a = (p.read_text() for p in (options, module, config, app))
    for kind, uses in [('Insert', 2), ('Table', 8)]:
        cls = 'Sw'+kind+'Config'
        old = 'm_aWeb'+kind+'Config'
        member = 'm_pWeb'+kind+'Config'
        getter = 'GetWeb'+kind+'Config() const'
        h = once(h, ('    '+cls).ljust(36)+old+';',
                 f'    mutable std::unique_ptr<{cls}> {member};\n    {cls}& {getter};')
        if h.count(old) != uses or h.count('bHTML ? '+old) != uses:
            raise ValueError('unexpected access to '+old)
        h = h.replace('bHTML ? '+old, 'bHTML ? GetWeb'+kind+'Config()')
        c = once(c, '    '+old+'(true),\n', '')
        ctor = 'SwModuleOptions::SwModuleOptions() :'
        c = once(c, ctor, f'''{cls}& SwModuleOptions::{getter}
{{
    if (!{member})
        {member} = std::make_unique<{cls}>(true);
    return *{member};
}}

'''+ctor)
    # The ordinary and HTML groups have independent configuration paths.
    # A failed load must leave the owning pointer empty for the next request.
    for kind, uses in [('Revision', 15), ('Insert', 9), ('Table', 23),
                       ('Misc', 38), ('Compare', 11)]:
        cls = 'Sw'+kind+'Config'
        old = 'm_a'+kind+'Config'
        member = 'm_p'+kind+'Config'
        getter = 'Get'+kind+'Config()'
        h = once(h, ('    '+cls).ljust(36)+old+';',
                 f'    mutable std::unique_ptr<{cls}> {member};\n    {cls}& {getter} const;')
        if h.count(old) != uses:
            raise ValueError('unexpected ordinary access to '+old)
        h = h.replace(old, getter)
        arg = ''
        if kind in ('Insert', 'Table'):
            c = once(c, '    '+old+'(false),\n', '')
            arg = 'false'
        c = once(c, ctor, f'''{cls}& SwModuleOptions::{getter} const
{{
    if (!{member})
        {member} = std::make_unique<{cls}>({arg});
    return *{member};
}}

'''+ctor)
    # Keep the HTML rejection and null-option checks ahead of first use.
    for old in ('        if(eType == OLE_CAP && pOleId)',
                '        if(pOpt->GetObjType() == OLE_CAP)'):
        c = once(c, old, '        auto& insert = GetInsertConfig();\n'+old)
    if c.count('m_aInsertConfig.') != 9:
        raise ValueError('unexpected caption option access')
    c = c.replace('m_aInsertConfig.', 'insert.')
    m = once(m, 'GetWebToolbarConfig()   { return m_pWebToolbarConfig.get(); }',
             'GetWebToolbarConfig();')
    a = once(a, '    m_pWebToolbarConfig.reset(new SwToolbarConfigItem( true ));\n', '')
    a = once(a, '    // We need them anyways\n', '')
    # Deinitializing releases the options and both toolbar configurations.
    # Keep the original null result after shutdown.
    ctor = 'SwModule::SwModule( SfxObjectFactory* pWebFact,'
    a = once(a, ctor, '''SwToolbarConfigItem* SwModule::GetWebToolbarConfig()
{
    if (!m_pWebToolbarConfig && m_pModuleConfig)
        m_pWebToolbarConfig = std::make_unique<SwToolbarConfigItem>(true);
    return m_pWebToolbarConfig.get();
}

'''+ctor)
    for path, text in ((options,h), (module,m), (config,c), (app,a)):
        path.write_text(text)


if __name__ == '__main__':
    adapt(Path(sys.argv[1]))

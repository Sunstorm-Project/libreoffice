"""Keep HTML-specific Writer configuration out of the ordinary document path."""
from pathlib import Path
import sys


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('unexpected Writer source near '+old)
    return text.replace(old, new)


def adapt(root):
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

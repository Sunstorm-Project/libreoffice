"""Split the pinned en-US catalog into key metadata and on-demand values."""
import ast
from pathlib import Path
import re
import sys


def literal(data):
    return '"' + ''.join(chr(b) if 32 <= b < 127 and b not in (34, 63, 92)
                         else '\\%03o' % b for b in data) + '"'


def catalog(source):
    modules = []
    lines = iter(source.splitlines())
    out = []
    for start in lines:
        module = re.fullmatch(r'if \(m_aConfigCmdAccess.endsWith\(u"\.(\w+)/UserInterface/Commands"\)\) \{', start)
        if not module or next(lines) != 'static constexpr char rows[] =':
            raise ValueError(start)
        modules.append(module[1])
        keys, values, entries, first = [], [], [], {}
        keypos = valpos = 0
        for row in lines:
            if row == '; return rows; }':
                break
            data = ast.literal_eval('b'+row)
            key, *fields, popup, experimental, props, end = data.split(b'\0')
            if (not key or not key.isascii() or len(fields) != 5 or end
                    or popup not in (b'0', b'1') or experimental not in (b'0', b'1')
                    or not 0 <= int(props) <= 255):
                raise ValueError(row)
            flags = int(popup) + 2*int(experimental)
            payload = b'\0'.join(fields)+b'\0'
            first.setdefault(key, len(entries))
            entries.append(f'    {{{valpos}, {keypos}, {int(props)}, {flags}}},')
            keys.append(literal(key+b'\0'))
            values.append(literal(payload))
            keypos += len(key)+1
            valpos += len(payload)
        else:
            raise ValueError('unterminated catalog')
        if not entries or keypos > 65535 or len(entries) > 65535 or valpos > 65535:
            raise ValueError((modules[-1], keypos, valpos))
        out.extend([start, 'static constexpr char keys[] =', *keys, ';',
                    'static constexpr char values[] =', *values, ';',
                    'static constexpr SstCommandCatalog::Entry entries[] = {', *entries, '};',
                    'static constexpr unsigned short order[] = {',
                    ','.join(str(first[k]) for k in sorted(first)), '};',
                    'return {keys, values, entries, order, '+str(len(entries))+', '+str(len(first))+'};', '}'])
    if modules != ['GenericCommands', 'WriterCommands', 'CalcCommands', 'DrawImpressCommands']:
        raise ValueError(modules)
    return '\n'.join(out)+'\n'


def patch(text):
    def once(old, new):
        nonlocal text
        if text.count(old) != 1:
            raise ValueError(old)
        text = text.replace(old, new)

    once('        void initializeConfigAccess();', '''        void initializeConfigAccess();
        void ensureLoaded251();
        SstCommandCatalog defaults251() const;
        Sequence<PropertyValue> properties251(CmdToInfoMap&);
        Any list251(unsigned mask, const OUString& url);
        SstCommandCatalog catalog251;
        SstCommandCatalog::Recent<Sequence<PropertyValue>> recent251;''')
    once('Reference< XMultiServiceFactory > m_xConfigProvider;',
         'Reference< XComponentContext > context251;')
    once('m_xConfigProvider( theDefaultProvider::get( rxContext ) ),', 'context251( rxContext ),')
    init = '''    if ( !m_bConfigAccessInitialized )
    {
        initializeConfigAccess();
        m_bConfigAccessInitialized = true;
        fillCache();
    }'''
    if text.count(init) != 2:
        raise ValueError('review command initialization')
    text = text.replace(init, '    ensureLoaded251();')
    key = 'void ConfigurationAccess_UICommand::initializeConfigAccess()\n{'
    once(key, '''SstCommandCatalog ConfigurationAccess_UICommand::defaults251() const
{
    if (!std::getenv("SST251_COMMANDS") ||
        SvtSysLocale().GetUILanguageTag().getBcp47() != u"en-US") return {};
#include "command-index251.inc"
    return {};
}

void ConfigurationAccess_UICommand::ensureLoaded251()
{
    if (m_bConfigAccessInitialized)
        return;
    catalog251 = defaults251();
    if (!catalog251.entries)
        initializeConfigAccess();
    context251.clear();
    m_bConfigAccessInitialized = true;
    if (!catalog251.entries)
        fillCache();
}

''' + key + '''
    const auto m_xConfigProvider = theDefaultProvider::get(context251);''')

    # Keep the upstream property builder, including product names and mnemonics.
    i = text.index('    CommandToInfoCache::iterator pIter = m_aCmdInfoCache.find( aCommandURL );')
    j = text.index('        if ( !pIter->second.bCommandNameCreated )', i)
    k = text.index('        return Any( aPropSeq );', j)
    end = text.index('void ConfigurationAccess_UICommand::impl_fill', k)
    body = '\n'.join(s[4:] for s in text[j:k].replace('pIter->second', 'info').splitlines())
    text = text[:i]+'''    if (catalog251.entries)
    {
        const auto* entry = catalog251.find(aCommandURL);
        if (!entry)
            return Any();
        return Any(recent251.get(*entry, [&] {
            CmdToInfoMap info;
            catalog251.decode(*entry, info, [](auto value) { return OUString::fromUtf8(value); });
            return properties251(info);
        }));
    }
    auto it = m_aCmdInfoCache.find(aCommandURL);
    return it == m_aCmdInfoCache.end() ? Any() : Any(properties251(it->second));
}

Sequence<PropertyValue> ConfigurationAccess_UICommand::properties251(CmdToInfoMap& info)
{
''' + body + '''
    return aPropSeq;
}

''' + text[end:]
    once('''Any ConfigurationAccess_UICommand::getByNameImpl( const OUString& rCommandURL )
{
    std::unique_lock g(m_aMutex);
    ensureLoaded251();''', '''// Caller holds m_aMutex and has initialized the command source.
Any ConfigurationAccess_UICommand::getByNameImpl( const OUString& rCommandURL )
{''')
    once('    Any aRet( getByNameImpl( rCommandURL ) );', '''    std::unique_lock guard(m_aMutex);
    ensureLoaded251();
    Any aRet( getByNameImpl( rCommandURL ) );''')
    once('    return getByNameImpl( rCommandURL ).hasValue();', '''    std::unique_lock guard(m_aMutex);
    ensureLoaded251();
    if (!catalog251.entries || rCommandURL.startsWith(PRIVATE_RESOURCE_URL))
        return getByNameImpl(rCommandURL).hasValue();
    if (catalog251.find(rCommandURL))
        return true;
    try
    {
        return m_xGenericUICommands.is() && m_xGenericUICommands->hasByName(rCommandURL);
    }
    catch (const css::container::NoSuchElementException&) {}
    catch (const css::lang::WrappedTargetException&) {}
    return false;''')

    # Generic URLs supplement rotate and mirror only. Preserve the caller's
    # getByName exception policy and the source order including duplicates.
    once('\n        addGenericInfoToCache();', '''
        if (!catalog251.entries)
            addGenericInfoToCache();''')
    for name in ('', 'Rotate', 'Mirror'):
        old = 'return Any( m_aCommand'+name+'ImageList );'
        once(old, 'return catalog251.entries ? list251(COMMAND_PROPERTY_'+
             (name.upper() or 'IMAGE')+', UICOMMANDDESCRIPTION_NAMEACCESS_COMMAND'+
             name.upper()+'IMAGELIST) : Any(m_aCommand'+name+'ImageList);')
    key = 'Sequence< OUString > ConfigurationAccess_UICommand::getAllCommands()'
    once(key, '''Any ConfigurationAccess_UICommand::list251(unsigned mask, const OUString& url)
{
    Sequence<OUString> extra;
    if (mask != COMMAND_PROPERTY_IMAGE && m_xGenericUICommands.is())
    {
        try
        {
            m_xGenericUICommands->getByName(url) >>= extra;
        }
        catch (const RuntimeException&) { throw; }
        catch (const Exception&) {}
    }
    return Any(catalog251.names(mask, extra, [](auto key) { return OUString::fromUtf8(key); }));
}

''' + key)
    start = text.index(key)
    i = text.index('    if ( m_xConfigAccess.is() )', start)
    text = text[:i]+'''    if (catalog251.entries)
    {
        Sequence<OUString> extra;
        if (m_xGenericUICommands.is())
            extra = m_xGenericUICommands->getElementNames();
        return catalog251.names(0, extra, [](auto key) { return OUString::fromUtf8(key); });
    }
''' + text[i:]
    return '#include "command-index251.hxx"\n#include <cstdlib>\n'+text


def generate(root, src):
    source = src/'framework/source/uielement/uicommanddescription.cxx'
    (root/'command-index251.inc').write_text(catalog((root/'command-table251.inc').read_text()))
    (root/'command-index251.cxx').write_text(patch(source.read_text()))
    (root/'command-index251.hxx').write_bytes(Path(__file__).with_suffix('.hxx').read_bytes())


if __name__ == '__main__':
    generate(Path(sys.argv[1]), Path('/src'))

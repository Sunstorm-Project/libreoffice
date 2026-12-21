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

    once('const char* defaults251() const;\n        std::vector<OUString> names251;',
         'SstCommandCatalog defaults251() const;\n        SstCommandCatalog catalog251;')
    once('const char* ConfigurationAccess_UICommand::defaults251() const',
         'SstCommandCatalog ConfigurationAccess_UICommand::defaults251() const')
    once('''!= u"en-US") return nullptr;
#include "command-table251.inc"
    return nullptr;''', '''!= u"en-US") return {};
#include "command-index251.inc"
    return {};''')
    once('    if (defaults251()) return;', '''    catalog251 = defaults251();
    if (catalog251.entries)
        return;''')
    init = '        m_bConfigAccessInitialized = true;\n        fillCache();'
    if text.count(init) != 2:
        raise ValueError('review command initialization')
    text = text.replace(init, '''        m_bConfigAccessInitialized = true;
        if (!catalog251.entries)
            fillCache();''')
    once('\n        addGenericInfoToCache();', '''
        if (catalog251.entries)
            fillCache();
        addGenericInfoToCache();''')
    once('''    if (!names251.empty()) {
        auto names=comphelper::containerToSequence(names251);''',
         '''    if (catalog251.entries) {
        std::vector<OUString> names251;
        names251.reserve(catalog251.count);
        catalog251.visit(0, [&](std::string_view key, unsigned) {
            names251.push_back(OUString::fromUtf8(key));
        });
        auto names=comphelper::containerToSequence(names251);''')
    i = text.index('    if (auto p=defaults251()) {')
    j = text.index('    } else {\n    impl_fill(m_xConfigAccess,', i)
    text = text[:i]+'''    if (catalog251.entries) {
        catalog251.visit(COMMAND_PROPERTY_IMAGE | COMMAND_PROPERTY_ROTATE | COMMAND_PROPERTY_MIRROR,
            [&](std::string_view key, unsigned flags) {
                auto url = OUString::fromUtf8(key);
                if (flags & COMMAND_PROPERTY_IMAGE) aImageCommandVector.push_back(url);
                if (flags & COMMAND_PROPERTY_ROTATE) aImageRotateVector.push_back(url);
                if (flags & COMMAND_PROPERTY_MIRROR) aImageMirrorVector.push_back(url);
            });
'''+text[j:]
    lookup = '    CommandToInfoCache::iterator pIter = m_aCmdInfoCache.find( aCommandURL );'
    once(lookup, lookup+'''
    if (pIter == m_aCmdInfoCache.end() && catalog251.entries)
    {
        if (const auto* entry = catalog251.find(aCommandURL))
        {
            CmdToInfoMap info;
            catalog251.decode(*entry, info, [](std::string_view value) {
                return OUString::fromUtf8(value);
            });
            pIter = m_aCmdInfoCache.emplace(aCommandURL, std::move(info)).first;
        }
    }''')
    return '#include "command-index251.hxx"\n'+text


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for name, data in [('inc', catalog((root/'command-table251.inc').read_text())),
                       ('cxx', patch((root/'command-cache251.cxx').read_text()))]:
        with (root/('command-index251.'+name)).open('x') as file:
            file.write(data)

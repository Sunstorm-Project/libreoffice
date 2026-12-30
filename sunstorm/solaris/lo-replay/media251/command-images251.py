# SPDX-License-Identifier: MPL-2.0
"""Resolve stock command icons per requested URL, size and direction."""
from hashlib import sha256
from pathlib import Path
import runpy
from textwrap import dedent, indent

folder = Path('framework/source/uiconfiguration')
manager = str(folder/'imagemanagerimpl')
resolver = folder/'CommandImageResolver.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review command image consumer', old[:85]))
    return text.replace(old, new)


def images(text):
    # Only external and configured providers need the two vectors. The
    # second indexes shared strings in the order required for binary search.
    text = once(text, '#include "CommandImageResolver.hxx"',
                '#include "CommandImageResolver.hxx"\n#include <algorithm>')
    start = text.index('    sal_Int32 nSequenceSize = aCommandSequence.getLength();')
    end = text.index('ImageList* CommandImageResolver::getImageList(', start)
    convert = text[text.index('        OUString aImageName;', start):
                   text.index('        m_aImageNameVector[i] = aImageName;', start)]
    convert = once(convert, '        m_aImageCommandNameVector[i] = aCommandName;\n', '')
    text = text[:start]+'''    std::vector<OUString> commands;
    commands.reserve(aCommandSequence.getLength());
    for (auto const& command : aCommandSequence)
        commands.push_back(command);
    auto index = commands;
    std::sort(index.begin(), index.end());
    m_aImageCommandNameVector.swap(commands);
    m_aImageNameVector.swap(index);
    catalog251 = {};
    m_aCommandToImageNameMap.clear();
    m_pImageList.clear();
}

bool CommandImageResolver::hasImage(const OUString& rCommandURL)
{
    if (catalog251.entries)
    {
        const auto* command = catalog251.find(rCommandURL);
        return command && (command->properties & 1);
    }
    return std::binary_search(m_aImageNameVector.begin(), m_aImageNameVector.end(), rCommandURL);
}

std::vector<OUString>& CommandImageResolver::getCommandNames()
{
    if (catalog251.entries && m_aImageCommandNameVector.empty())
    {
        std::vector<OUString> names;
        catalog251.visit(1, [&](auto key, unsigned) { names.push_back(OUString::fromUtf8(key)); });
        m_aImageCommandNameVector.swap(names);
    }
    return m_aImageCommandNameVector;
}

static OUString imageName251(const OUString& aCommandName)
{
'''+indent(dedent(convert).rstrip(), '    ')+'''
    return aImageName;
}

'''+text[end:]
    text = once(text, 'std::make_unique<ImageList>(m_aImageNameVector, sIconPath)',
                'std::make_unique<ImageList>(std::vector<OUString>{}, sIconPath)')
    return once(text, '''    CommandToImageNameMap::const_iterator pIterator = m_aCommandToImageNameMap.find(rCommandURL);
    if (pIterator != m_aCommandToImageNameMap.end())
    {
        ImageList* pImageList = getImageList(nImageType, nImageDir);
        return pImageList->GetImage(pIterator->second);
    }
    return Image();''', '''    auto found = m_aCommandToImageNameMap.find(rCommandURL);
    if (found == m_aCommandToImageNameMap.end())
    {
        if (!hasImage(rCommandURL))
            return Image();
        found = m_aCommandToImageNameMap.emplace(rCommandURL, imageName251(rCommandURL)).first;
    }
    auto* list = getImageList(nImageType, nImageDir);
    const auto& name = found->second;
    Image image = list->GetImage(name);
    if (!image)
    {
        // ImplAddImage binds the same repository prefix as the vector
        // constructor. Canonical aliases share one entry per list.
        list->AddImage(name, Image());
        image = list->GetImage(name);
    }
    return image;''')


def service(text):
    # A successful module lookup already produced the full sequence.
    # Preserve both exception policies and retry unknown modules.
    text = once(text, '''    if (xCommandDesc.is())
    {
        try
        {
            xCommandDesc->getByName(aCommandImageList)''', '''    else if (xCommandDesc.is())
    {
        try
        {
            xCommandDesc->getByName(aCommandImageList)''')
    text = once(text, '    return m_aResolver.getCommandNames();',
                '    initialize();\n    return m_aResolver.getCommandNames();')
    text = once(text, '''        m_xUserConfigStorage.clear();
        m_xUserImageStorage.clear();''', '''        m_xUserBitmapsStorage.clear();
        m_xUserImageStorage.clear();
        m_xUserConfigStorage.clear();''')
    text = once(text, '        m_pDefaultImageList.reset();',
                '        m_pDefaultImageList.reset();\n        m_pGlobalImageList.clear();')
    # Bind only the built-in provider. Other implementations own their
    # command list and exceptions, even if they use a known module name.
    text = once(text, 'void CmdImageList::initialize()', '''SstCommandCatalog imageCatalog251(XNameAccess* source, bool generic);

void CmdImageList::initialize()''')
    line = 'xCommandDesc->getByName(aCommandImageList) >>= aCommandImageSeq;'
    text = once(text, '            if (xCommandDesc.is())\n                '+line,
                '''            if (xCommandDesc.is())
            {
                if (m_aResolver.bind251(imageCatalog251(xCommandDesc.get(), false)))
                {
                    m_bInitialized = true;
                    return;
                }
                '''+line+'''
            }''')
    text = once(text, '\n            '+line, '''
            if (m_aResolver.bind251(imageCatalog251(xCommandDesc.get(), true)))
            {
                m_bInitialized = true;
                return;
            }
            '''+line)
    return text


def header(text):
    text = once(text, '#include "ImageList.hxx"',
                '#include "ImageList.hxx"\n#include "command-index251.hxx"')
    text = once(text, '    CommandToImageNameMap m_aCommandToImageNameMap;',
                '    SstCommandCatalog catalog251;\n    CommandToImageNameMap m_aCommandToImageNameMap;')
    return once(text, '    std::vector<OUString>& getCommandNames() { return m_aImageCommandNameVector; }',
                '''    std::vector<OUString>& getCommandNames();
    bool bind251(SstCommandCatalog catalog)
    {
        if (!catalog.entries)
            return false;
        catalog251 = catalog;
        return true;
    }''')


def provider(text):
    # Use the exact bound module, including factory overrides. Never add
    # generic commands to module membership. The caller checks those separately.
    text = once(text, '        SstCommandCatalog defaults251() const;',
                '''    public:
        SstCommandCatalog imageCatalog251()
        {
            std::unique_lock guard(m_aMutex);
            ensureLoaded251();
            return catalog251;
        }
    private:
        SstCommandCatalog defaults251() const;''')
    text = once(text, 'SstCommandCatalog ConfigurationAccess_UICommand::defaults251() const',
                'static SstCommandCatalog stockCommands251(const OUString& m_aConfigCmdAccess)')
    return once(text, 'void ConfigurationAccess_UICommand::ensureLoaded251()', '''SstCommandCatalog ConfigurationAccess_UICommand::defaults251() const
{
    return stockCommands251(m_aConfigCmdAccess);
}

SstCommandCatalog imageCatalog251(XNameAccess* source, bool generic)
{
    static_assert(COMMAND_PROPERTY_IMAGE == 1);
    if (generic)
    {
        if (source && typeid(*source) == typeid(UICommandDescription))
            return stockCommands251(u".GenericCommands/UserInterface/Commands"_ustr);
    }
    else if (auto* access = dynamic_cast<ConfigurationAccess_UICommand*>(source))
        return access->imageCatalog251();
    return {};
}

void ConfigurationAccess_UICommand::ensureLoaded251()''')


here = Path(__file__).resolve().parent
wrapper = str(folder/'imagemanager')
native = 'command-index251'
table_hash = 'edcb9ac0137788700285c58cf0e17672821714148496c2bd499a3da6c258356e'


def rebind(text):
    return once(text, '    m_pImpl->m_xUserConfigStorage = Storage;', '''    // A new root may have no image directory. Never retain handles to
    // the previous document when the new storage is empty or cannot open.
    m_pImpl->m_xUserBitmapsStorage.clear();
    m_pImpl->m_xUserImageStorage.clear();
    m_pImpl->m_xUserConfigStorage = Storage;''')


def apply(src, root, control, table):
    if sha256(table.read_bytes()).hexdigest() != table_hash:
        raise ValueError('command table differs from the 508 control')
    generated = root.parent/'sources'
    (generated/'command-table251.inc').write_bytes(table.read_bytes())
    runpy.run_path(str(here/'desktop-objects251.py'))['command_sources'](src, generated)
    dest = root/folder
    for name in ('imagemanagerimpl.hxx', 'CommandImageResolver.hxx'):
        data = (src/folder/name).read_text()
        if name == 'CommandImageResolver.hxx' and not control:
            data = header(data)
        (dest/name).write_text(data)
    for path in (Path(manager+'.cxx'), Path(wrapper+'.cxx')):
        data = (src/path).read_text()
        with (root/path).open('x') as out:
            edit = service if path.stem == 'imagemanagerimpl' else rebind
            out.write(data if control else edit(data))
    if not control:
        unit = generated/(native+'.cxx')
        unit.write_text(provider(unit.read_text()))
        dest = root/resolver
        dest.write_text(images(dest.read_text()))

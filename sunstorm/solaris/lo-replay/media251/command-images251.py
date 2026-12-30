# SPDX-License-Identifier: MPL-2.0
"""Resolve stock command icons per requested URL, size and direction."""
from pathlib import Path
from textwrap import dedent, indent

folder = Path('framework/source/uiconfiguration')
manager = str(folder/'imagemanagerimpl')
resolver = folder/'CommandImageResolver.cxx'


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review command image consumer', old[:85]))
    return text.replace(old, new)


def images(text):
    # Keep the existing private class layout. The second vector indexes
    # the original strings by reference instead of holding expanded paths.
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
    m_aCommandToImageNameMap.clear();
    m_pImageList.clear();
}

bool CommandImageResolver::hasImage(const OUString& rCommandURL)
{
    return std::binary_search(m_aImageNameVector.begin(), m_aImageNameVector.end(), rCommandURL);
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
    return once(text, '        m_pDefaultImageList.reset();',
                '        m_pDefaultImageList.reset();\n        m_pGlobalImageList.clear();')


def apply(src, root, control):
    path = Path(manager+'.cxx')
    data = (src/path).read_text()
    target = root/path
    with target.open('x') as out:
        out.write(data if control else service(data))
    if not control:
        dest = root/resolver
        dest.write_text(images(dest.read_text()))

# SPDX-License-Identifier: MPL-2.0
"""Generate a consistent private storage header for every xstor unit."""
from pathlib import Path
import shutil


def once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(('review package storage', before))
    return text.replace(before, after)


def overlay(src, dest, units):
    dest.mkdir(parents=True, exist_ok=True)
    for path in src.glob('*.hxx'):
        shutil.copyfile(path, dest/path.name)
    helper = Path(__file__).with_suffix('.hxx')
    shutil.copyfile(helper, dest/helper.name)
    header = dest/'xstorage.hxx'
    header.write_text(once(once(header.read_text(), '#include <vector>',
                                '#include <vector>\n#include "xstor-children251.hxx"'),
                           'std::vector<SotElement_Impl*>> m_aChildrenMap;',
                           'StorageChildren251> m_aChildrenMap;'))
    for name, path in units.items():
        if path.name != name or path.suffix != '.cxx':
            raise ValueError(path)
        shutil.copyfile(path, dest/name)
    source = dest/'xstorage.cxx'
    text = once(source.read_text(),
                'std::unordered_map<OUString, std::vector<SotElement_Impl*>> oldMap;',
                'decltype(m_aChildrenMap) oldMap;')
    text = once(text, 'std::erase(rVec, pDeletedElm);', 'rVec.remove(pDeletedElm);')
    text = once(text, '''                delete pElement;
                std::erase(mapIt->second, pElement);''',
                '''                mapIt->second.erase(it);
                delete pElement;''')
    text = once(text, 'm_aChildrenMap[aName].push_back(xNewElement.release());',
                '''m_aChildrenMap[aName].push_back(xNewElement.get());
                xNewElement.release();''')
    lookup = '''    auto mapIt = m_aChildrenMap.find(rName);
    if (mapIt == m_aChildrenMap.end() && m_bRepairPackage)
        mapIt = std::find_if(m_aChildrenMap.begin(), m_aChildrenMap.end(),
                             [&rName](const auto& pair)
                             { return rName.equalsIgnoreAsciiCase(pair.first); });'''
    text = once(text, lookup,
                '    auto mapIt = childName251(m_aChildrenMap, rName, m_bRepairPackage);')
    marker = 'SotElement_Impl* OStorage_Impl::FindElement('
    text = once(text, marker, '''template<typename Map>
static auto childName251(Map& m_aChildrenMap, const OUString& rName, bool m_bRepairPackage)
{
''' + lookup + '''
    return mapIt;
}

''' + marker)
    # Resolve the same spelling as FindElement for repaired packages.
    # A rehash preserves references, but invalidates map iterators.
    text = once(text, '''            auto mapIt = m_pImpl->m_aChildrenMap.find(aElementName);
            auto rVec = mapIt->second;
            for (auto it = rVec.begin(); it != rVec.end(); ++it)
                if (pElement == *it)
                {
                    std::erase(rVec, pElement);
                    if (rVec.empty())
                        m_pImpl->m_aChildrenMap.erase(mapIt);
                    break;
                }
            m_pImpl->m_aChildrenMap[aNewName].push_back(pElement);''',
                '''            auto& children = m_pImpl->m_aChildrenMap;
            auto source = childName251(children, aElementName, m_pImpl->m_bRepairPackage);
            if (source == children.end())
                throw container::NoSuchElementException();
            const auto& key = source->first;
            auto& entries = source->second;
            children[aNewName].push_back(pElement);
            entries.remove(pElement);
            if (entries.empty())
                children.erase(key);''')
    source.write_text(text)

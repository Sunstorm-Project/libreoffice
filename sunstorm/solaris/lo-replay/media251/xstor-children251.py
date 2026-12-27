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
                           'StorageChildren251> m_aChildrenMap;\n    sal_Int32 m_nVisible251 = 0;'))
    for name, path in units.items():
        if path.name != name or path.suffix != '.cxx':
            raise ValueError(path)
        shutil.copyfile(path, dest/name)
    source = dest/'xstorage.cxx'
    text = once(source.read_text(),
                'std::unordered_map<OUString, std::vector<SotElement_Impl*>> oldMap;',
                'decltype(m_aChildrenMap) oldMap;')
    text = once(text, 'std::erase(rVec, pDeletedElm);', 'rVec.remove(pDeletedElm);')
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
    source.write_text(directory(text))


def directory(text):
    # These callers already hold the storage mutex. Avoid a second lock
    # and function call per lookup once the package has been enumerated.
    for method in ('HasChildren(', 'FindElement(', 'GetElementNames(', 'Commit('):
        pos = text.index('OStorage_Impl::'+method)
        end = text.index('\n}',pos)
        body = text[pos:end]
        if body.index('MutexGuard') > body.index('ReadContents();'):
            raise ValueError(method)
        text = text[:pos]+once(body,'    ReadContents();',
                               '    if (!m_bListCreated)\n        ReadContents();')+text[end:]
    text = once(text,'    return !m_aChildrenMap.empty();','    return m_nVisible251 != 0;')
    text = once(text, '                xNewElement.release();',
                '''                if (!xNewElement->m_bIsRemoved)
                    ++m_nVisible251;
                xNewElement.release();''')
    # Acquire ownership before constructing a stream or child storage. If
    # construction or map insertion throws the unpublished child is freed.
    start = text.index('SotElement_Impl* OStorage_Impl::InsertStream(')
    end = text.index('SotElement_Impl* OStorage_Impl::InsertElement(',start)
    body = text[start:end]
    for old,new,count in (
            ('SotElement_Impl* pNewElement = InsertElement( aName, false );',
             'std::unique_ptr<SotElement_Impl> pNewElement(InsertElement(aName, false));',2),
            ('SotElement_Impl* pNewElement = InsertElement( aName, true );',
             'std::unique_ptr<SotElement_Impl> pNewElement(InsertElement(aName, true));',1),
            ('m_aChildrenMap[aName].push_back( pNewElement );',
             'm_aChildrenMap[aName].push_back(pNewElement.get());\n    ++m_nVisible251;',3),
            ('return pNewElement;', 'return pNewElement.release();',2)):
        if body.count(old)!=count:
            raise ValueError(('review storage ownership',old))
        body = body.replace(old,new)
    body = once(body,'''    ++m_nVisible251;
    m_bIsModified = true;
    m_bBroadcastModified = true;
}''','''    ++m_nVisible251;
    pNewElement.release();
    m_bIsModified = true;
    m_bBroadcastModified = true;
}''')
    text = text[:start]+body+text[end:]
    text = once(text,'        m_aDeletedVector.push_back( pDeletedElm );\n','')
    text = once(text,'        rVec.remove(pDeletedElm);',
                '        m_aDeletedVector.push_back(pDeletedElm);\n        rVec.remove(pDeletedElm);')
    text = once(text,'    std::swap(oldMap, m_aChildrenMap);',
                '    std::swap(oldMap, m_aChildrenMap);\n    m_nVisible251 = 0;')
    for name,indent in (('pElement',16),('pDeleted',8)):
        insert = f'm_aChildrenMap[{name}->m_aOriginalName].push_back({name});'
        text = once(text,insert,insert+'\n'+' '*indent+'++m_nVisible251;')
    start = text.index('    sal_Int32 nCnt = 0;',text.index('OStorage_Impl::GetElementNames('))
    end = text.index('    return aElementNames;',start)
    text = text[:start]+'''    // Count each live entry, including duplicate names in repaired files.
    uno::Sequence<OUString> aElementNames(m_nVisible251);
    OUString* pArray = aElementNames.getArray();
    sal_Int32 used = 0;
    for (const auto& pair : m_aChildrenMap)
        for (auto pElement : pair.second)
            if (!pElement->m_bIsRemoved)
            {
                if (used >= m_nVisible251)
                    throw uno::RuntimeException();
                pArray[used++] = pair.first;
            }
    if (used != m_nVisible251)
        throw uno::RuntimeException();
''' + text[end:]
    return removals(text)


def removals(text):
    start = text.index('void OStorage_Impl::RemoveElement(')
    guard = text.index('    assert(pElement);',start)
    lookup = text.index('    auto mapIt = m_aChildrenMap.find(rName);',guard)
    end = text.index('void OStorage_Impl::ClearElement(',lookup)
    access = text[guard:lookup]
    if access.count('throw io::IOException()')!=1 or 'm_aInputStreamsVector' not in access:
        raise ValueError('review child access checks')
    text = text[:start]+'''static void checkRemoval251(SotElement_Impl* pElement)
{
''' + access.rstrip()+'''
}

static auto eraseChild251(OStorage_Impl& owner, StorageChildren251& entries,
                          StorageChildren251::iterator it)
{
    auto element = *it;
    assert(!element->m_bIsRemoved && owner.m_nVisible251 > 0);
    --owner.m_nVisible251;
    if (element->m_bIsInserted)
    {
        it = entries.erase(it);
        delete element;
        return it;
    }
    element->m_bIsRemoved = true;
    owner.ClearElement(element);
    return it + 1;
}

// Validate the whole child before changing its mode. Parent and child
// may have identically named entries but have separate ownership.
static void truncateChildren251(OStorage_Impl& owner)
{
    for (const auto& pair : owner.m_aChildrenMap)
        for (auto element : pair.second)
            if (!element->m_bIsRemoved)
                checkRemoval251(element);
    for (auto pos = owner.m_aChildrenMap.begin(); pos != owner.m_aChildrenMap.end();)
    {
        auto& entries = pos->second;
        for (auto it = entries.begin(); it != entries.end();)
            if ((*it)->m_bIsRemoved)
                ++it;
            else
                it = eraseChild251(owner, entries, it);
        if (entries.empty())
            pos = owner.m_aChildrenMap.erase(pos);
        else
            ++pos;
    }
    owner.m_bIsModified = true;
    owner.m_bBroadcastModified = true;
}

''' + text[start:guard]+'''    checkRemoval251(pElement);
    auto pos = childName251(m_aChildrenMap, rName, m_bRepairPackage);
    if (pos != m_aChildrenMap.end())
    {
        auto& entries = pos->second;
        auto it = std::find(entries.begin(), entries.end(), pElement);
        if (it != entries.end() && !pElement->m_bIsRemoved)
        {
            eraseChild251(*this, entries, it);
            if (entries.empty())
                m_aChildrenMap.erase(pos);
            return;
        }
    }
    throw container::NoSuchElementException();
}

''' + text[end:]
    text = once(text,'''                pElement->m_xStorage->m_nStorageMode = nStorageMode | embed::ElementModes::READ;

                if ( nStorageMode & embed::ElementModes::TRUNCATE )
                {
                    for (const auto & rPair : pElement->m_xStorage->m_aChildrenMap)
                        for (auto pElementToDel : rPair.second)
                            m_pImpl->RemoveElement( /*aName*/rPair.first, pElementToDel );
                }''','''                if (nStorageMode & embed::ElementModes::TRUNCATE)
                    truncateChildren251(*pElement->m_xStorage);
                pElement->m_xStorage->m_nStorageMode = nStorageMode | embed::ElementModes::READ;''')
    return text

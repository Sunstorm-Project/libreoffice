# SPDX-License-Identifier: MPL-2.0
"""Read the requested AddonUI set under the existing AddonsOptions mutex."""
from pathlib import Path
import re

unit = Path('framework/source/fwe/classes/addonsoptions.cxx')
# This order drives image precedence and popup URL assignment upstream.
groups = (
    ('Menu', 'AddonMenuSet', ('HasAddonsMenu','GetAddonsMenu')),
    ('Bar', 'OfficeMenuBarSet', ('GetAddonsMenuBarPart',)),
    ('Tools', 'OfficeToolBarSet', ('GetAddonsToolBarCount','GetAddonsToolBarPart',
                                   'GetAddonsToolbarResourceName')),
    ('Notebook', 'OfficeNotebookBarSet', ('GetAddonsNotebookBarCount','GetAddonsNotebookBarPart',
                                          'GetAddonsNotebookBarResourceName')),
    ('Help', 'OfficeHelpSet', ('GetAddonsHelpMenu',)),
    ('Images', 'Images', ()),
    ('MergeMenu', 'MenuMergeInstructions', ('GetMergeMenuInstructions',)),
    ('MergeTools', 'ToolbarMergeInstructions', ('GetMergeToolbarInstructions',)),
    ('MergeNotebook', 'NotebookBarMergeInstructions', ('GetMergeNotebookBarInstructions',)),
    ('Status', 'StatusbarMergeInstructions', ('GetMergeStatusbarInstructions',)),
)


def edit(s):
    def replace(old,new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError('review AddonUI anchor '+old[:90])
        s = s.replace(old,new)

    def region(start,stop):
        a = s.index(start)
        return s[a:s.index(stop,a)]

    init = region('    // initialize array with fixed property names','    ReadConfigurationData();')
    replace(init+'    ReadConfigurationData();\n','')
    old = region('void AddonsOptions_Impl::ReadConfigurationData()', '//  public method')
    calls = re.findall(r'^    Read(\w+)\( (m_a\w+(?:, m_a\w+)?) \);$', old, re.M)
    if ([name for name,_ in calls] != [name for _,name,_ in groups] or
            old.count('Read') != len(groups)+1 or s.count('m_pImpl->') != 15):
        raise ValueError('review AddonUI readers and consumers')
    guard = '    MutexGuard aGuard( GetOwnStaticMutex() );\n'
    if guard+'    return m_pImpl->GetImageFromURL(' not in s:
        raise ValueError('missing image guard')
    replace('\n    ReadConfigurationData();','\n    Invalidate251();')
    replace('        void                                            ReadConfigurationData();',
            '''        enum class Part251 : unsigned char { '''+', '.join(g[0] for g in groups)+''' };
        void Require251(Part251 part);
        void Invalidate251();''')
    replace('        ImageManager                                      m_aImageManager;', '''
        unsigned m_ready251 = 0;
        bool m_labels251 = false;
        Part251 m_active251 = Part251::Status;
        // Status items have no image identifier. Empty sets need no map.
        std::unique_ptr<ImageManager> m_images251[static_cast<unsigned>(Part251::Status)];
        ImageManager& Images251();
        ImageEntry* FindImage251(const OUString& url);
        void Labels251();
        void Load251(Part251 part, const Sequence<OUString>& nodes);''')
    reset = ''.join(line for line in old.splitlines(True)
                    if line.startswith('    m_aCached'))
    cases, roots = [], []
    for (part,reader,users),(_,args) in zip(groups,calls,strict=True):
        for user in users:
            key = guard+'    return m_pImpl->'+user+'('
            replace(key,guard+'    m_pImpl->Require251(AddonsOptions_Impl::Part251::'+part+
                    ');\n    return m_pImpl->'+user+'(')
        # The root test also avoids all PropertyValue construction on empty sets.
        body = region('void AddonsOptions_Impl::Read'+reader+'(', '\n}')
        root, = re.findall(r'u"AddonUI/\w+/?\"_ustr',body)
        roots.append(root)
        query, = re.findall(r'^    Sequence< *OUString *> (\w+) = GetNodeNames\( *\w+ *\);',body,re.M)
        new = re.sub(r'^    Sequence< *OUString *> \w+ = GetNodeNames\( *\w+ *\);\n','',body,flags=re.M)
        head = 'void AddonsOptions_Impl::Read'+reader+'('
        new = new.replace(head,head+'const Sequence<OUString>& '+query+', ')
        replace(body,new)
        decl, = re.findall(r'^[ ]+void +Read'+reader+r'\(', s, re.M)
        replace(decl,decl+'const Sequence<OUString>&, ')
        if part == 'Images':
            if args != 'm_aImageManager':
                raise ValueError('review AddonUI image source')
            action = 'ReadImages(nodes, Images251());'
        elif part in ('MergeTools','MergeNotebook'):
            # Keep the existing hash tables. Additional temporary maps emit
            # new weak libstdc++ destructor symbols in the SPARC executable.
            action = 'Read'+reader+'(nodes, '+args+');'
        else:
            # Only publish completed results, even for multi-row collections.
            members = args.split(', ')
            locals_ = ['result'+str(i) for i in range(len(members))]
            action = '\n            '.join(
                ['decltype('+m+') '+v+';' for m,v in zip(members,locals_)] +
                ['Read'+reader+'(nodes, '+', '.join(locals_)+');'] +
                [m+' = std::move('+v+');' for m,v in zip(members,locals_)])
        cases.append('        case Part251::'+part+':\n        {\n            '+action+
                     '\n            break;\n        }\n')
    replace(old,'''void AddonsOptions_Impl::Labels251()
{
'''+init+'''    m_labels251 = true;
}

void AddonsOptions_Impl::Invalidate251()
{
    m_ready251 = 0;
    for (auto& images : m_images251)
        images.reset();
'''+reset+'''}

void AddonsOptions_Impl::Require251(Part251 part)
{
    const unsigned index = static_cast<unsigned>(part);
    const unsigned bit = 1u << index;
    if (m_ready251 & bit)
        return;
    static constexpr OUString roots[] = {
        '''+',\n        '.join(roots)+'''
    };
    const auto nodes = GetNodeNames(roots[index]);
    if (nodes.hasElements())
    {
        if (!m_labels251)
            Labels251();
        const auto previous = m_active251;
        m_active251 = part;
        try
        {
            Load251(part, nodes);
        }
        catch (...)
        {
            m_active251 = previous;
            if (part == Part251::MergeTools)
                m_aCachedToolbarMergingInstructions.clear();
            if (part == Part251::MergeNotebook)
                m_aCachedNotebookBarMergingInstructions.clear();
            if (part != Part251::Status)
                m_images251[index].reset();
            throw;
        }
        m_active251 = previous;
    }
    m_ready251 |= bit;
}

void AddonsOptions_Impl::Load251(Part251 part, const Sequence<OUString>& nodes)
{
    switch (part)
    {
'''+''.join(cases)+'''    }
}

AddonsOptions_Impl::ImageManager& AddonsOptions_Impl::Images251()
{
    assert(m_active251 != Part251::Status);
    auto& table = m_images251[static_cast<unsigned>(m_active251)];
    if (!table)
        table = std::make_unique<ImageManager>();
    return *table;
}

AddonsOptions_Impl::ImageEntry* AddonsOptions_Impl::FindImage251(const OUString& url)
{
    // Respect the original first match even if a later source was read first.
    for (unsigned i = 0; i < std::size(m_images251); ++i)
    {
        Require251(static_cast<Part251>(i));
        if (const auto& table = m_images251[i])
        {
            auto it = table->find(url);
            if (it != table->end())
                return &it->second;
        }
    }
    return nullptr;
}

''')
    # ReadImages is reached only during a sequential image search. Skip
    # duplicates already supplied by any preceding source or this set.
    has = region('bool AddonsOptions_Impl::HasAssociatedImages(', '\n}')
    replace(has,has.split('{')[0]+'''{
    for (unsigned i = 0; i <= static_cast<unsigned>(Part251::Images); ++i)
        if (m_images251[i] && m_images251[i]->count(aURL))
            return true;
    return false;''')
    replace('m_aImageManager.emplace( aURL, aImageEntry );',
            'Images251().emplace( aURL, aImageEntry );')
    replace('''    ImageManager::iterator pIter = m_aImageManager.find(aURL);
    if ( pIter != m_aImageManager.end() )''','''    if (auto* image = FindImage251(aURL))''')
    for idx in ('nIdx','nOtherIdx'):
        replace('pIter->second.aSizeEntry['+idx+']','image->aSizeEntry['+idx+']')
    # Popup IDs are shared by the four menu producers. Complete earlier
    # producers before allocating the first serial in a later one.
    replace('OUString AddonsOptions_Impl::GeneratePrefixURL()\n{','''OUString AddonsOptions_Impl::GeneratePrefixURL()
{
    for (const auto part : {Part251::Menu, Part251::Bar, Part251::Help, Part251::MergeMenu})
    {
        if (part == m_active251)
            break;
        Require251(part);
    }''')
    if 'm_aImageManager' in s or 'ReadConfigurationData' in s:
        raise ValueError('unconverted AddonUI path')
    return s


def apply(src,out):
    dest = out/unit
    dest.parent.mkdir(parents=True,exist_ok=True)
    text = edit((src/unit).read_text())
    with dest.open('x') as stream:
        stream.write(text)

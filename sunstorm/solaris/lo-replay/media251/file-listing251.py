# SPDX-License-Identifier: MPL-2.0
"""Use one status snapshot per row, before creating UCP content for a directory entry."""


def apply(sources, replace):
    header, body, result, code = (sources[key] for key in
                                  ('filtask.hxx','filtask.cxx','filrset.hxx','filrset.cxx'))
    # Zero-column rows cannot change wasNull or invoke the converter.
    # Reject changes to the bounds checks before sharing such a row.
    reader = sources['filrow.cxx']
    if (reader.count('if( isIndexOutOfBounds( columnIndex ) )')!=19 or
            'return nIndex < 1 || m_aValueMap.getLength() < nIndex;' not in reader or
            reader.count('m_nWasNull =')!=2):
        raise ValueError('review empty XRow state')
    header = replace(header,'bool&      bIsRegular,','sal_Int32 mask251, sal_Int32 mode251, bool& include251,')
    args = 'const osl::FileStatus& aFileStatus, osl::FileStatus::Type kind251, sal_Int64 dirSize )'
    header = replace(header,'const osl::FileStatus& aFileStatus )',args)
    body = replace(body,'const osl::FileStatus& aFileStatus )',args)
    body = replace(body,'#include "filrset.hxx"', '''#include "filrset.hxx"
#include <com/sun/star/ucb/OpenMode.hpp>''')
    marker = 'static void fillRow251('
    body = replace(body,marker,'''// Never retain file status across directory entries. For a symbolic link
// use the very same resolution for both filtering and property values.
static osl::FileStatus::Type fileKind251(const osl::FileStatus& status, sal_Int64& size)
{
    size = status.isValid(osl_FileStatus_Mask_FileSize) ? status.getFileSize() : 0;
    if (!status.isValid(osl_FileStatus_Mask_Type))
        return osl::FileStatus::Unknown;
    auto kind = status.getFileType();
    if (kind == osl::FileStatus::Link && status.isValid(osl_FileStatus_Mask_LinkTargetURL))
    {
        osl::DirectoryItem item;
        osl::FileStatus target(osl_FileStatus_Mask_Type);
        if (osl::DirectoryItem::get(status.getLinkTargetURL(), item) == osl::FileBase::E_None
            && item.getFileStatus(target) == osl::FileBase::E_None
            && target.isValid(osl_FileStatus_Mask_Type))
        {
            kind = target.getFileType();
            if (target.isValid(osl_FileStatus_Mask_FileSize))
                size = target.getFileSize();
        }
    }
    return kind;
}

''' + marker)
    start = body.index('    sal_Int64 dirSize = 0;',body.index('TaskManager::commit('))
    stop = body.index('        it1 = properties.find( IsVolume );',start)
    block = body[start:stop]
    if block.count('aFileStatus2.getFileType()')!=4 or block.count('isVolume =')!=3:
        raise ValueError('review link resolution in file property commit')
    body = replace(body,block,'''    if( aFileStatus.isValid( osl_FileStatus_Mask_Type ) )
    {
        const bool isVolume = kind251 == osl::FileStatus::Volume;
        isDirectory = isVolume || kind251 == osl::FileStatus::Directory;
        const bool isFile = kind251 == osl::FileStatus::Regular;

''')
    # The direct file reader still obtains fresh status for each request.
    commit = '        commit( aGuard, it, aFileStatus );'
    body = replace(body, '        TaskManager::ContentMap::iterator it = m_aContent.find( aUnqPath );\n'+commit+
                   '\n\n        fillRow251(it->second, properties, seq, creatable251_);',
                   '''        TaskManager::ContentMap::iterator it = m_aContent.find( aUnqPath );
        commit(aGuard, it, aFileStatus, kind251, size251);

        fillRow251(it->second, properties, seq, creatable251_);''',2)
    marker = '    if( nError1 == osl::FileBase::E_None &&'
    start = body.index(marker,body.index('TaskManager::getv( sal_Int32'))
    pos = body.index('        std::unique_lock aGuard( m_aMutex );',start)
    body = body[:pos]+'''        sal_Int64 size251;
        const auto kind251 = fileKind251(aFileStatus, size251);
'''+body[pos:]
    start = body.index('TaskManager::getv(\n')
    directory = body[start:body.index('\n}',start)+2]
    before = directory
    directory = replace(directory,'bool& aIsRegular,','sal_Int32 n_Mask, sal_Int32 mode251, bool& include251,')
    directory = replace(directory,'''    uno::Sequence< uno::Any > seq( properties.getLength() );

    sal_Int32 n_Mask;
    getMaskFromProperties( n_Mask,properties );''','''    row.clear();''')
    first = directory.index('    // If the directory item type is a link')
    last = directory.index('        insertDefaultProperties( aGuard, aUnqPath );',first)
    if directory[first:last].count('aIsRegular')!=3:
        raise ValueError('review directory row filter')
    directory = directory[:first]+'''    // An unfiltered URL scan needs target status only for observed paths.
    if (mode251 == ucb::OpenMode::ALL && !properties.getLength())
    {
        std::unique_lock guard251(m_aMutex);
        if (m_aContent.find(aUnqPath) == m_aContent.end())
        {
            include251 = true;
            return true;
        }
    }
    sal_Int64 size251;
    const auto kind251 = fileKind251(aFileStatus, size251);
    const bool regular = kind251 == osl::FileStatus::Regular;
    include251 = mode251 == ucb::OpenMode::DOCUMENTS ? regular
                          : mode251 == ucb::OpenMode::FOLDERS ? !regular : true;
    const auto columns251 = include251 ? properties.getLength() : 0;
    uno::Sequence<uno::Any> seq(columns251);
    {
        std::unique_lock aGuard(m_aMutex);
        // An observed path still needs its current values for notifications
        // and subsequent setv comparisons. An identifier-only row needs no property cache.
        if (!columns251 && m_aContent.find(aUnqPath) == m_aContent.end())
            return true;
''' + directory[last:]
    directory = replace(directory,'        fillRow251(','''        if (!columns251)
            return true;
        fillRow251(''')
    # The merged map entry is already known while the task mutex is held.
    # Pass it through to commit without hashing the full URL again.
    header = replace(header,'void insertDefaultProperties( std::unique_lock',
                     'ContentMap::iterator insertDefaultProperties( std::unique_lock')
    marker = 'void TaskManager::insertDefaultProperties( std::unique_lock'
    start = body.index(marker)
    merge = body[start:body.index('\n}',start)]
    updated = replace(merge,'void TaskManager::','TaskManager::ContentMap::iterator TaskManager::')
    updated = replace(updated,'        return;', '        return it;')
    body = replace(body,merge,updated+'\n    return it;')
    directory = replace(directory,'''        insertDefaultProperties( aGuard, aUnqPath );

        TaskManager::ContentMap::iterator it = m_aContent.find( aUnqPath );''',
                        '        auto it = insertDefaultProperties(aGuard, aUnqPath);')
    body = replace(body,before,directory)
    # One push publishes a complete row, including its lazily created ID.
    start = result.index('        typedef std::vector< css::uno::Reference< css::ucb::XContentIdentifier > > IdentSet;')
    end = result.index('        const OUString                 m_aBaseDirectory;',start)
    if result[start:end].count('std::vector')!=3:
        raise ValueError('review result set storage')
    result = replace(result,result[start:end],'''        struct Entry251 {
            css::uno::Reference<css::sdbc::XRow> values;
            css::uno::Reference<css::ucb::XContentIdentifier> id;
            OUString path;
        };
        std::vector<Entry251> m_aItems;
        sal_Int32 m_statusMask251;
''')
    result = replace(result,'m_aItems[m_nRow]->','m_aItems[m_nRow].values->',20)
    code = replace(code,'    osl::FileBase::RC err = m_aFolder.open();','''    TaskManager::getMaskFromProperties(m_statusMask251, m_sProperty);
    osl::FileBase::RC err = m_aFolder.open();''')
    code = replace(code,'    bool IsRegular;','    bool include251;')
    code = replace(code,'m_sProperty, aDirIte, aUnqPath, IsRegular, aRow',
                   'm_sProperty, aDirIte, aUnqPath, m_statusMask251, m_nOpenMode, include251, aRow')
    first = code.index('            if( m_nOpenMode == ucb::OpenMode::DOCUMENTS')
    last = code.index('\n        }\n        else  // error fetching',first)
    if code[first:last].count('rowCountChanged(rGuard);')!=3 or code.count('m_nOpenMode')!=6:
        raise ValueError('review directory publication')
    code = replace(code,code[first:last],'''            if (!include251)
                continue;
            if (!m_sProperty.getLength())
            {
                if (m_aItems.empty())
                    aRow = new XRow_impl(m_pMyShell, uno::Sequence<uno::Any>());
                else
                    aRow = m_aItems.front().values;
            }
            m_aItems.push_back({std::move(aRow), {}, std::move(aUnqPath)});
            rowCountChanged(rGuard);
            return true;''')
    code = replace(code,'m_aIdents[m_nRow]', 'm_aItems[m_nRow].id',3)
    code = replace(code,'m_aUnqPath[  m_nRow ]','m_aItems[m_nRow].path')
    code = replace(code,'#include <com/sun/star/ucb/OpenMode.hpp>', '#include <utility>')
    if any(s in result+code for s in ('m_aUnqPath','m_aIdents','ItemSet','IdentSet','IsRegular')):
        raise ValueError('unexpected result set consumer')
    sources.update({'filtask.hxx':header,'filtask.cxx':body,'filrset.hxx':result,'filrset.cxx':code})
    identifiers(sources,replace)


def identifiers(sources,replace):
    # Conversion to a system path is a validation step. Only getParent
    # consumes its error. The identifier itself always returns the input URL.
    task = sources['filtask.cxx']
    validation = '''bool TaskManager::getUrlFromUnq( const OUString& Unq,OUString& Url )
{
    bool err = osl::FileBase::E_None != osl::FileBase::getSystemPathFromFileURL( Unq,Url );

    Url = Unq;

    return err;
}'''
    if validation not in task or 'if( err )' not in sources['bc.cxx'].split(
            'TaskManager::getUrlFromUnq( ParentUnq, ParentUrl );')[1][:30]:
        raise ValueError('review file URL validation')
    sources['filtask.cxx'] = replace(task,'''void
TaskManager::getScheme( OUString& Scheme )
{
  Scheme = "file";
}
''','')
    sources['filtask.hxx'] = replace(sources['filtask.hxx'],'''    public:
        // Miscellaneous:
        // Methods for "writeComponentInfo" and "createComponentFactory"

        static void getScheme( OUString& Scheme );
''','')
    header = replace(sources['filid.hxx'],'''        FileContentIdentifier( const OUString& aUnqPath,
                               bool IsNormalized = true );''',
                     '        explicit FileContentIdentifier( const OUString& aUnqPath );')
    sources['filid.hxx'] = replace(header,'        OUString m_aProviderScheme;\n','')
    sources['prov.cxx'] = replace(sources['prov.cxx'],'FileContentIdentifier( ContentId,false )',
                                 'FileContentIdentifier( ContentId )')
    ident = replace(sources['filid.cxx'],'''    const OUString& aUnqPath,
    bool IsNormalized )
{
    if( IsNormalized )
    {
        fileaccess::TaskManager::getUrlFromUnq( aUnqPath,m_aContentId );
    }
    else
    {
        m_aContentId = aUnqPath;
    }
    TaskManager::getScheme( m_aProviderScheme );
}''','''    const OUString& aUnqPath )
    : m_aContentId(aUnqPath)
{
}''')
    if 'FileContentIdentifier::getContentIdentifier()\n{\n    return m_aContentId;\n}' not in ident:
        raise ValueError('review file identifier spelling')
    sources['filid.cxx'] = replace(ident,'return m_aProviderScheme;', 'return u"file"_ustr;')
    sources['filrset.cxx'] = replace(sources['filrset.cxx'],'''    uno::Reference< ucb::XContentIdentifier > xContentId
        = queryContentIdentifier();

    if( xContentId.is() )
        return xContentId->getContentIdentifier();
    else
        return OUString();''','''    std::unique_lock aGuard(m_aMutex);
    if (0 <= m_nRow && m_nRow < sal::static_int_cast<sal_Int32>(m_aItems.size()))
        return m_aItems[m_nRow].path;
    return OUString();''')

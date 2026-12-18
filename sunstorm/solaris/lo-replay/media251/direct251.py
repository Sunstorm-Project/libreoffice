from pathlib import Path
s=Path('command-cache251.cxx').read_text()
def patch(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
patch('const char* defaults251() const;', '''const char* defaults251();
        const unsigned* index251=nullptr;
        unsigned count251=0;
        const char* rows251=nullptr;''')
patch('ConfigurationAccess_UICommand::defaults251() const','ConfigurationAccess_UICommand::defaults251()')
patch('if (defaults251()) return;', 'rows251=defaults251(); if (rows251) return;')
patch('#include "command-table251.inc"','#include "direct-table251.inc"')
patch('if (auto p=defaults251()) {','if (auto p=rows251) {')
patch('        fillCache();\n    }\n\n    if ( rCommandURL.startsWith', '        if (!rows251) fillCache();\n    }\n\n    if ( rCommandURL.startsWith')
patch('\n        addGenericInfoToCache();','\n        if (rows251) fillCache();\n        addGenericInfoToCache();')
patch('    if (!names251.empty()) {','    if (rows251) fillCache();\n    if (!names251.empty()) {')
i=s.index('            info.aLabel=next();')
j=s.index('            info.bPopup=',i)
decode=s[i:j]
s=s[:i]+'''            for (int k=0;k<5;++k) p+=std::strlen(p)+1;
'''+s[j:]
patch('            m_aCmdInfoCache.emplace(key251,std::move(info));','')
i=s.index('    CommandToInfoCache::iterator pIter')
j=s.index('        if ( !pIter->second.bCommandNameCreated',i)
k=s.index('void ConfigurationAccess_UICommand::impl_fill',j)
s=s[:i]+'''    CmdToInfoMap temporary;
    CmdToInfoMap* item=nullptr;
    if (rows251) {
        const OString key=OUStringToOString(aCommandURL,RTL_TEXTENCODING_UTF8);
        if (std::strlen(key.getStr())!=static_cast<size_t>(key.getLength())) return Any();
        unsigned a=0,b=count251;
        while (a<b) {
            const unsigned mid=a+(b-a)/2;
            const char* p=rows251+index251[mid];
            int cmp=std::strcmp(key.getStr(),p);
            if (cmp<0) { b=mid; continue; }
            if (cmp>0) { a=mid+1; continue; }
            p+=key.getLength()+1;
            auto next=[&]() {
                std::string_view v(p);
                p+=v.size()+1;
                return OUString::fromUtf8(v);
            };
            auto& info=temporary;
'''+decode+'''            info.bPopup=(*p=='1'); p+=2;
            info.bIsExperimental=(*p=='1'); p+=2;
            info.nProperties=std::atoi(p);
            item=&info;
            break;
        }
    } else {
        auto it=m_aCmdInfoCache.find(aCommandURL);
        if (it!=m_aCmdInfoCache.end()) item=&it->second;
    }
    if (item)
    {
'''+s[j:k].replace('pIter->second','(*item)')+s[k:]
Path('direct251.cxx').write_text(s)
Path('direct251.list').write_text(Path('command-cache251.list').read_text().replace('command-cache251.o','direct251.o'))

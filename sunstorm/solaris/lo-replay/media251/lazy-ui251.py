from pathlib import Path
import sys
root=Path(sys.argv[1])
def patch(file,old,new,count=1):
    p=root/file
    s=p.read_text()
    assert s.count(old)==count,(file,old,s.count(old))
    p.write_text(s.replace(old,new))
patch('data.hxx','    Data();','''    Data();
    std::map<OUString,std::pair<OUString,int>> pending251;
    void ensure251(const OUString* name);''')
patch('nodemap.hxx','class NodeMap\n','struct Data;\nclass NodeMap\n')
patch('nodemap.hxx','    NodeMap() {','''    Data* owner251 = nullptr;
    void ensure251(const OUString* key) const;
    NodeMap() {''')
patch('nodemap.hxx','return maImpl.find( aStr );','if(owner251) ensure251(&aStr); return maImpl.find( aStr );',2)
patch('nodemap.hxx','return maImpl.begin();','if(owner251) ensure251(nullptr); return maImpl.begin();',2)
patch('nodemap.cxx','    const_iterator i;', '    if(owner251) ensure251(&name);\n    const_iterator i;')
patch('components.cxx','#include <sal/config.h>','#include <sal/config.h>\n#include <cstdio>\n#include <cstdlib>')
patch('components.cxx','void Components::parseXcsXcuLayer', '''void NodeMap::ensure251(const OUString* key) const {
    owner251->ensure251(key);
}
void Data::ensure251(const OUString* name) {
    while (!pending251.empty()) {
        auto i = name ? pending251.find(*name) : pending251.begin();
        if (i == pending251.end()) return;
        auto entry = pending251.extract(i); // recursive lookup during XCU parsing
        auto const& [url,layer] = entry.mapped();
        if (std::getenv("SST251_UI_TRACE"))
            std::fprintf(stderr,"ui251 %s\\n",OUStringToOString(entry.key(),RTL_TEXTENCODING_UTF8).getStr());
        try {
            parseXcuFile(url,layer,*this,nullptr,nullptr,nullptr);
        } catch (...) {
            pending251.insert(std::move(entry));
            throw;
        }
        if (name) return;
    }
}

void Components::parseXcsXcuLayer''')
patch('components.cxx','    parseXcdFiles(layer, url);','''    parseXcdFiles(layer, url);
    osl::Directory lazy(url);
    if (lazy.open()==osl::FileBase::E_None) {
        osl::DirectoryItem item;
        for (;;) {
            auto rc=lazy.getNextItem(item,SAL_MAX_UINT32);
            if (rc==osl::FileBase::E_NOENT) break;
            osl::FileStatus st(osl_FileStatus_Mask_FileName|osl_FileStatus_Mask_FileURL);
            if (rc!=osl::FileBase::E_None || item.getFileStatus(st)!=osl::FileBase::E_None)
                throw css::uno::RuntimeException("cannot scan " + url);
            OUString key;
            if (st.getFileName().endsWith(".lazy",&key))
                data_.pending251.emplace("org.openoffice.Office.UI."+key,std::make_pair(st.getFileURL(),layer+1));
            else if (st.getFileName().endsWith(".optional",&key) &&
                     (key=="org.openoffice.Office.TableWizard" ||
                      key=="org.openoffice.Office.PresenterScreen" ||
                      key=="org.openoffice.Office.UI.Effects")) {
                if (!data_.pending251.emplace(key,std::make_pair(st.getFileURL(),layer+1)).second)
                    throw css::uno::RuntimeException("duplicate optional configuration "+key);
                if (std::getenv("SST251_UI_TRACE"))
                    std::fprintf(stderr,"pending251 %s\\n",OUStringToOString(key,RTL_TEXTENCODING_UTF8).getStr());
            }
        }
        if (!data_.pending251.empty()) {
            data_.getComponents().owner251=&data_;
            if (std::getenv("SST251_EAGER_UI")) data_.ensure251(nullptr);
        }
    }''')

if __import__('os').getenv('LEAN_CONFIG251')=='1':
    import runpy
    trees=runpy.run_path('extra-trees251.py')['trees']
    anchor='key=="org.openoffice.Office.UI.Effects"'
    patch('components.cxx',anchor,anchor+''.join(' || key=="'+k+'"' for k in trees))

# Test-only explicit lookups after every user/configuration layer was applied.
if __import__('os').getenv('OPTIONAL_PROBE251')=='1':
    patch('components.cxx','    Node::setStaticizedFlag(false);',r'''    Node::setStaticizedFlag(false);
    if (const char* requested=std::getenv("SST251_TEST_TREE")) {
        OUString path=OUString::createFromAscii(requested);
        for (int attempt=1;attempt<=2;++attempt) {
            auto start=osl_getGlobalTimer();
            auto node=data_.resolvePathRepresentation(path,nullptr,nullptr,nullptr);
            int count=0;
            if (node.is()) {
                auto& children=node->getMembers();
                for (auto it=children.begin();it!=children.end();++it) ++count;
            }
            std::fprintf(stderr,"tree251 %s attempt=%d children=%d ms=%lu\n",
                requested,attempt,count,(unsigned long)(osl_getGlobalTimer()-start));
        }
    }''')
    patch('components.cxx','#include <cstdio>','#include <cstdio>\n#include <osl/time.h>')

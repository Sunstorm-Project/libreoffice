"""Attach lazy XCU data to module sets only, after defaults and before overrides."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def patch(file,a,b):
    p=root/file
    s=p.read_text()
    assert s.count(a)==1,(file,a)
    p.write_text(s.replace(a,b))
patch('setnode.hxx','#include <vector>', '#include <vector>\n#include <memory>')
patch('setnode.hxx','    NodeMap members_;','''    NodeMap members_;
    struct PendingKeys251 { Data* data; OUString url; int layer; };
    mutable std::unique_ptr<PendingKeys251> keys251_;
    void loadKeys251() const;
public:
    void deferKeys251(Data* data, const OUString& url, int layer);
private:''')
for anchor in ('    return members_;','    return new SetNode(*this, keepTemplateName);'):
    patch('setnode.cxx',anchor,'    if (keys251_) loadKeys251();\n'+anchor)
patch('components.cxx','#include "nodemap.hxx"','#include "nodemap.hxx"\n#include "setnode.hxx"')
patch('components.cxx','void NodeMap::ensure251',r'''void SetNode::deferKeys251(Data* data, const OUString& url, int layer) {
    if (keys251_ || !members_.empty()) throw css::uno::RuntimeException("unexpected keys " + url);
    keys251_.reset(new PendingKeys251{data,url,layer});
    if (std::getenv("SST251_EAGER_KEYS")) loadKeys251();
}
void SetNode::loadKeys251() const {
    // The parser itself descends into the same set. Detach before parsing.
    auto request=std::move(keys251_);
    if (std::getenv("SST251_UI_TRACE"))
        std::fprintf(stderr,"keys251 %s\n",OUStringToOString(request->url,RTL_TEXTENCODING_UTF8).getStr());
    try {
        parseXcuFile(request->url,request->layer,*request->data,nullptr,nullptr,nullptr);
    } catch (...) {
        keys251_=std::move(request);
        throw;
    }
}

void NodeMap::ensure251''')
patch('components.cxx','            if (st.getFileName().endsWith(".lazy",&key))',r'''            if (st.getFileName()=="accelerators.keys251") {
                auto lookup=[&](NodeMap& parent, const OUString& name) {
                    auto it=parent.find(name);
                    if (it==parent.end()) throw css::uno::RuntimeException("missing key set "+name);
                    return it->second;
                };
                auto root=lookup(data_.getComponents(),u"org.openoffice.Office.Accelerators"_ustr);
                for (auto const& branch: {u"PrimaryKeys"_ustr,u"SecondaryKeys"_ustr}) {
                    auto group=lookup(root->getMembers(),branch);
                    auto modules=lookup(group->getMembers(),u"Modules"_ustr);
                    for (auto const& item: modules->getMembers()) {
                        if (item.second->kind()!=Node::KIND_SET || item.first.indexOf('/')>=0)
                            throw css::uno::RuntimeException(u"unexpected shortcut module"_ustr);
                        OUString path=url+"/"+branch+"."+item.first+".xcu251";
                        static_cast<SetNode*>(item.second.get())->deferKeys251(&data_,path,layer+1);
                    }
                }
            } else if (st.getFileName().endsWith(".lazy",&key))''')

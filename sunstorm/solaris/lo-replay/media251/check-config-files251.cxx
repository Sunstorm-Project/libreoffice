// SPDX-License-Identifier: MPL-2.0
// Exercise the registry scan, shared URL representation and retry boundaries.
#include <algorithm>
#include <cassert>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <string_view>
#include <vector>

struct OUString : std::u16string {
    using std::u16string::u16string;
    OUString() = default;
    OUString(const char* p) { while (*p) push_back(*p++); }
    bool operator==(const char* p) const { return compare(OUString(p))==0; }
    bool isEmpty() const { return empty(); }
    static OUString Concat(std::u16string_view text) { return OUString(text); }
    static OUString Concat(const char* text) { return OUString(text); }
    bool endsWith(const char* text) const { return ends_with(OUString(text)); }
    OUString operator+(std::u16string_view tail) const { OUString out(*this); out.append(tail); return out; }
    OUString operator+(OUString const& tail) const { return operator+(std::u16string_view(tail)); }
};
@ENTRY@
@RESOLVE@
struct Data {
    std::map<OUString,std::pair<OUString,int>> pending, loaded;
    bool fail=true;
    auto const& pending251() const { return pending; }
    auto& editPending251() { return pending; }
    void ensure251(const OUString*);
    void load(const OUString& name,const OUString& url,int layer) {
        assert(!pending.contains(name));
        ensure251(&name);
        if (fail) throw 42;
        assert(loaded.emplace(name,std::make_pair(url,layer)).second);
    }
};
@ENSURE@
struct Status {
    OUString name, url;
    OUString getFileName() const { return name; }
    OUString getFileURL() const { return url; }
};
void scan(std::vector<RegistryFile251>* files, const OUString& prefix251, const Status& stat) {
@SCAN@
}
int main() {
    const std::set<OUString> trees={@TREE@}, optional={@OPTIONAL@};
    auto verify=[&](const OUString& name){
        assert(registered251(name,1)==trees.contains(name));
        assert(registered251(name,2)==optional.contains(name));
    };
    for(auto* keys:{&trees,&optional}) for(auto name:*keys) {
        verify(name);
        for(auto& ch:name) {
            ch ^= 1;
            verify(name);
            ch ^= 1;
        }
        name.pop_back();
        verify(name);
    }
    std::vector<OUString> rows;
    std::string line;
    while(std::getline(std::cin,line)) rows.emplace_back(line.c_str());
    for (int pass = 0; pass < 3; ++pass) {
        std::reverse(rows.begin(),rows.end());
        OUString prefix = pass == 2 ? "file:///path%20with%20spaces/" : "file:///export/home/lo37/libreoffice/share/registry/";
        OUString actual = pass == 1 ? "file:///canonical/" : prefix;
        std::vector<RegistryFile251> files;
        std::vector<OUString> expected;
        for (auto const& f:rows) {
            Status st{f, actual + f};
            scan(nullptr,prefix,st);
            scan(&files,prefix,st);
            if (f.ends_with(u".tree251") || f.ends_with(u".set251") ||
                f.ends_with(u".panels251") || f.ends_with(u".font251") ||
                f.ends_with(u".lazy") || f.ends_with(u".optional") || f==u"accelerators.keys251")
                expected.push_back(f);
        }
        assert(files.size()==expected.size() && files.size()==86);
        std::map<OUString,std::pair<OUString,int>> pending;
        std::set<OUString> paths;
        OUString tree, panel, command, optional;
        size_t full=0, unique=0, count=0;
        for (const auto& st: files) {
            auto name=st.name;
            assert(expected[count++]==name && st.fileURL()==actual+name);
            auto i=name.rfind(u'.');
            OUString suffix(std::u16string_view(name).substr(i));
            OUString key(std::u16string_view(name).substr(0,i));
            auto* slot=suffix==u".tree251"?&tree:suffix==u".optional"?&optional:
                       suffix==u".panels251"?&panel:suffix==u".lazy"?&command:nullptr;
            if (!slot) continue;
            if (slot==&panel || slot==&command) key=OUString("org.openoffice.Office.UI.")+key;
            auto stored=st.pending(*slot,suffix);
            auto path=st.fileURL();
            assert(resolveFile251(stored,key)==path);
            assert(stored.ends_with(u".tree251")==path.ends_with(u".tree251"));
            full+=path.size();
            if (paths.insert(stored).second) unique+=stored.size();
            assert(pending.emplace(key,std::make_pair(stored,slot==&tree?3:4)).second);
        }
        assert(pending.size()==76 && paths.size()==(pass==1 ? 76 : 4));
        files.clear();
        Data data;
        data.pending=pending;
        auto key=pending.begin()->first;
        try { data.ensure251(&key); assert(false); } catch(int e) { assert(e==42); }
        assert(data.pending==pending && data.loaded.empty());
        data.fail=false;
        data.ensure251(&key);
        data.ensure251(&key);
        assert(data.loaded.size()==1 && data.pending.size()==75);
        data.ensure251(nullptr);
        assert(data.loaded.size()==76 && data.pending.empty());
        for (auto const& [name,location]:pending) {
            auto path=resolveFile251(location.first,name);
            assert(path.starts_with(actual));
            assert(data.loaded.at(name)==std::make_pair(path,location.second));
        }
        std::cout<<rows.size()<<" entries, "<<pending.size()<<" pending, "<<paths.size()
                 <<" distinct URL strings, UTF-16 units "<<full<<" -> "<<unique<<"\n";
    }
    std::vector<RegistryFile251> encoded;
    scan(&encoded,"file:///root/",{"A B.lazy","file:///root/A%20B.lazy"});
    OUString pattern;
    assert(resolveFile251(encoded.at(0).pending(pattern,".lazy"),"org.openoffice.Office.UI.A B")
           ==u"file:///root/A%20B.lazy" && pattern.empty());
}

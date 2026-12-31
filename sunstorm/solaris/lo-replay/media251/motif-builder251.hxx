// Diagnostic Solaris backend. Parse the installed, localized UI on demand.
#include <vcl/builder.hxx>
#include <algorithm>
#include <vector>
#include <deque>
#include <list>
#include <utility>
#include <cstdio>
#include <cstdlib>
namespace {
// Reading a missing property must not populate the model with empty map nodes.
static const OUString& property251(const auto& values,const OUString& key) {
    auto it=values.find(key);
    static const OUString empty;
    return it==values.end()?empty:it->second;
}

// WidgetBuilder hands us sorted, unique maps. Retain the keys and
// values in one contiguous allocation per nonempty property group.
// No pointers into this storage escape the temporary UI tree.
class FormProperties251 {
    using Entry = std::pair<OUString,OUString>;
    std::vector<Entry> rows;
    static auto lower(auto& entries,const OUString& key) {
        return std::lower_bound(entries.begin(),entries.end(),key,
            [](const Entry& item,const OUString& k){return item.first<k;});
    }
public:
    FormProperties251()=default;
    FormProperties251(BuilderBase::stringmap&& input) {
        rows.reserve(input.size());
        for(auto& pair:input) rows.emplace_back(pair.first,std::move(pair.second));
        input.clear();
    }
    auto begin() const {return rows.begin();}
    auto end() const {return rows.end();}
    auto find(const OUString& key) const {
        auto it=lower(rows,key);
        return it!=end() && it->first==key ? it : end();
    }
    bool count(const OUString& key) const {return find(key)!=end();}
    void replace(const BuilderBase::stringmap& input) {
        rows.assign(input.begin(),input.end());
    }
    void merge(const BuilderBase::stringmap& input) {
        if(rows.empty()) {replace(input);return;}
        // Like map::insert, existing ATK attributes win on duplicates.
        for(const auto& item:input) {
            auto it=lower(rows,item.first);
            if(it==rows.end() || it->first!=item.first) rows.emplace(it,item.first,item.second);
        }
    }
    void set(const OUString& key,const OUString& value) {
        auto it=lower(rows,key);
        if(it!=rows.end() && it->first==key) it->second=value;
        else rows.emplace(it,key,value);
    }
};

struct MotifNode251 {
    MotifNode251* parent;
    OUString type, id;
    FormProperties251 props, packing, atk, pango;
    std::vector<ComboBoxTextItem> items;
    std::vector<std::pair<OUString,OUString>> tabs;
    sal_Int32 active = -1;
    std::string role, internal;
    // Only materialized widgets have a part. Parents precede their children.
    size_t partIndex = SIZE_MAX;
};
class MotifTree251 final : public WidgetBuilder<MotifNode251,MotifNode251*,MotifNode251,MotifNode251*> {
    using Node = MotifNode251;
public:
    // Empty auxiliary sequences need no deque blocks. Keep menu and
    // image addresses stable while the builder adds siblings.
    std::list<Node> menus,entries,images;
    std::deque<Node> nodes; // parent addresses must survive insertion
    std::map<OUString,int> responses;
    stringmap groups, mnemonics;
    bool unsupported = false;
    MotifTree251(std::u16string_view root,const OUString& file): WidgetBuilder(root,file,false) {
        processUIFile(nullptr);
    }
    const auto& sizeGroups251() const {return getSizeGroups();}
    const Adjustment* adjustment251(const OUString& id) const {return get_adjustment_by_name(id);}
    const TextBuffer* buffer251(const OUString& id) const {return get_buffer_by_name(id);}
    static bool imageName251(const FormProperties251& props,OUString& name) {
        if(props.count(u"stock"_ustr)) return false;
        auto it=props.find(u"icon-name"_ustr);
        if(it==props.end()) it=props.find(u"icon_name"_ustr);
        auto pix=props.find(u"pixbuf"_ustr);
        if(pix!=props.end()) {
            // Installed command resources only. Never resolve a filesystem path.
            const auto& key=pix->second;
            if(it!=props.end() || !key.startsWith(u"cmd/") || !key.endsWith(u".png") ||
               key.indexOf('/',4)>=0 || key.indexOf(u"..")>=0 || key.indexOf('\\')>=0)
                return false;
            name=key;
        } else if(it!=props.end()) name=it->second;
        return true;
    }
    bool icon251(const OUString& id,OUString& name) {
        for(auto& image:images) if(image.id==id) {
            return imageName251(image.props,name);
        }
        return false;
    }
    Node* insertObject(Node* parent,const OUString& type,std::string_view role,
                       const OUString& id,stringmap& props,stringmap& pango,stringmap& atk) override {
        if (type.isEmpty()) return nullptr;
        const bool image=!parent && type==u"GtkImage";
        Node parsed{parent,type,id,std::move(props),{},std::move(atk),std::move(pango)};
        auto& node=image?images.emplace_back(std::move(parsed)):nodes.emplace_back(std::move(parsed));
        // WidgetBuilder extracts the active row after inserting a leaf with
        // list items. Preserve that entry for it and for the native model.
        auto active=node.props.find(u"active"_ustr);
        if(active!=node.props.end()) props.insert(*active);
        if(!image) node.role=role;
        return &node;
    }
    void applyAtkProperties(Node* node,const stringmap& p,bool toolbar) override {
        if (toolbar || !node) unsupported=true;
        else node->atk.merge(p);
    }
    void applyPackingProperties(Node* n,Node*,const stringmap& p) override {
        if(n) n->packing.replace(p);
    }
    void tweakInsertedChild(Node*,Node* n,std::string_view,std::string_view internal) override {
        if(n && !internal.empty()) n->internal=internal;
    }
    void insertComboBoxOrListBoxItems(Node* n,const std::vector<ComboBoxTextItem>& items,sal_Int32 active) override {
        if(!n) { unsupported=true; return; }
        n->items=items; n->active=active;
    }
    void set_response(const OUString& id,int value) override { responses[id]=value; }
    void setRadioButtonGroup(const OUString& id,const OUString& group) override { groups[id]=group; }
    void setMnemonicWidget(const OUString& id,const OUString& target) override { mnemonics[id]=target; }
    void setPriority(Node*,int) override { unsupported=true; }
    void setContext(Node*,std::vector<vcl::EnumContext::Context>&&) override { unsupported=true; }
    bool isHorizontalTabControl(Node* n) override { return n && n->type==u"GtkNotebook"; }
    void applyTabChildProperties(Node* n,const std::vector<OUString>& ids,std::vector<vcl::EnumContext::Context>& context,
                                 stringmap& props,stringmap&) override {
        if(!n || ids.empty() || !context.empty()) {unsupported=true;return;}
        n->tabs.emplace_back(ids.back(),property251(props,u"label"_ustr));
    }
    Node* createMenu(const OUString& id) override {
        menus.push_back({nullptr,u"GtkMenu"_ustr,id,{},{},{},{}});
        return &menus.back();
    }
    void insertMenuObject(Node* parent,Node* sub,const OUString& type,const OUString& id,stringmap& props,stringmap& atk,accelmap& accelerators) override {
        if(!parent || (sub && (sub==parent || sub->parent)) || accelerators.size()>1) {unsupported=true;return;}
        if(!accelerators.empty()) {
            const auto& [signal,binding]=*accelerators.begin();
            if(signal!=u"activate" || sub) {unsupported=true;return;}
            props.emplace(u"sst-key"_ustr,binding.first);
            props.emplace(u"sst-mods"_ustr,binding.second);
        }
        entries.push_back({parent,type,id,std::move(props),{},std::move(atk),{}});
        if(sub) sub->parent=&entries.back();
    }
};
}

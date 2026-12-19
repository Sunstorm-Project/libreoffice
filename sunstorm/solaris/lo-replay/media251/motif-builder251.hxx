// Diagnostic Solaris backend. Parse the installed, localized UI on demand.
#include <vcl/builder.hxx>
#include <deque>
#include <cstdio>
#include <cstdlib>
namespace {
struct MotifNode251 {
    MotifNode251* parent;
    OUString type, id;
    BuilderBase::stringmap props, packing, atk, pango;
    std::vector<ComboBoxTextItem> items;
    std::vector<std::pair<OUString,OUString>> tabs;
    sal_Int32 active = -1;
    std::string role, internal;
};
class MotifTree251 final : public WidgetBuilder<MotifNode251,MotifNode251*,MotifNode251,MotifNode251*> {
    using Node = MotifNode251;
public:
    std::deque<Node> menus,entries,images;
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
    bool icon251(const OUString& id,OUString& name) {
        for(auto& image:images) if(image.id==id) {
            if(image.props.count(u"pixbuf"_ustr) || image.props.count(u"stock"_ustr)) return false;
            auto it=image.props.find(u"icon-name"_ustr);
            if(it==image.props.end()) it=image.props.find(u"icon_name"_ustr);
            if(it!=image.props.end()) name=it->second;
            return true;
        }
        return false;
    }
    Node* insertObject(Node* parent,const OUString& type,std::string_view role,
                       const OUString& id,stringmap& props,stringmap& pango,stringmap& atk) override {
        if (type.isEmpty()) return nullptr;
        if(!parent && type==u"GtkImage") {
            images.push_back({parent,type,id,props,{},atk,pango});
            return &images.back();
        }
        nodes.push_back({parent,type,id,props,{},atk,pango});
        nodes.back().role=role;
        return &nodes.back();
    }
    void applyAtkProperties(Node* node,const stringmap& p,bool toolbar) override {
        if (toolbar || !node) unsupported=true;
        else node->atk.insert(p.begin(),p.end());
    }
    void applyPackingProperties(Node* n,Node*,const stringmap& p) override {
        if(n) n->packing=p;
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
        n->tabs.emplace_back(ids.back(),props[u"label"_ustr]);
    }
    Node* createMenu(const OUString& id) override {
        menus.push_back({nullptr,u"GtkMenu"_ustr,id,{},{},{},{}});
        return &menus.back();
    }
    void insertMenuObject(Node* parent,Node* sub,const OUString& type,const OUString& id,stringmap& props,stringmap& atk,accelmap& accelerators) override {
        if(!parent || sub || !accelerators.empty()) {unsupported=true;return;}
        entries.push_back({parent,type,id,props,{},atk,{}});
    }
};
}

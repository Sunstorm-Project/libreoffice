// SPDX-License-Identifier: MPL-2.0
class OwnedEntryTreeView251 final : public EntryTreeView {
    std::unique_ptr<Container> host;
    Part251& field;
    Part251& list;
    bool completion=true,caseSensitive=false;
    // A change listener may destroy the dialog or run a nested picker.
    std::shared_ptr<bool> direct=std::make_shared<bool>(false);
    void notify251(bool picked) {
        auto state=direct;
        bool previous=*state;
        *state=picked;
        signal_changed();
        *state=previous;
    }
    bool enabled251(int row) const {
        return !list.tree || !list.tree->nodes[row].disabled;
    }
    void choose251(int row) {
        m_xTreeView->set_cursor(row);
        m_xTreeView->select(row);
        if(row>=0) m_xTreeView->scroll_to_row(row);
    }
    static void picked251(void* data,ItemView& view) {
        auto& self=*static_cast<OwnedEntryTreeView251*>(data);
        self.m_xEntry->set_text(view.get_selected_text());
        self.m_xEntry->select_region(0,-1);
        self.notify251(true);
    }
    static void typed251(void* data,Entry& entry) {
        auto& self=*static_cast<OwnedEntryTreeView251*>(data);
        auto text=entry.get_text();
        bool complete=self.completion && self.field.operate(LASTINSERT251);
        int row=entryMatch251(self.list.options,text,complete,self.caseSensitive,
                              [&self](int i){
                                  return self.enabled251(i) && (self.field.length<=0 ||
                                      self.list.options[i].m_sItem.getLength()<=self.field.length);
                              });
        self.choose251(row);
        if(row>=0 && complete) {
            auto match=self.m_xTreeView->get_text(row);
            if(match!=text) {
                entry.set_text(match);
                entry.select_region(text.getLength(),-1);
            }
        }
        self.notify251(false);
    }
    static bool key251(void* data,const KeyEvent& event) {
        auto& self=*static_cast<OwnedEntryTreeView251*>(data);
        const auto& code=event.GetKeyCode();
        if(code.GetModifier()) return false;
        int delta=0;
        switch(code.GetCode()) {
        case KEY_UP: delta=-1;break;
        case KEY_DOWN: delta=1;break;
        case KEY_PAGEUP: case KEY_PAGEDOWN: {
            int page[2]={};
            if(!self.list.operate(LISTREAD251,page)) return false;
            delta=std::max(1,page[1]-1)*(code.GetCode()==KEY_PAGEUP?-1:1);
            break;
        }
        default:return false;
        }
        int row=entryMove251(self.get_count(),self.get_active(),delta,
                             [&self](int i){return self.enabled251(i);});
        if(row<0) return true;
        self.choose251(row);
        self.m_xEntry->set_text(self.m_xTreeView->get_text(row));
        self.m_xEntry->select_region(0,-1);
        self.notify251(true);
        return true;
    }
    static bool insert251(void* data,OUString& text) {
        auto link=static_cast<OwnedEntryTreeView251*>(data)->m_aEntryInsertTextHdl;
        return !link.IsSet() || link.Call(text);
    }
    static bool activate251(void* data,Entry&) {
        auto& self=*static_cast<OwnedEntryTreeView251*>(data);
        auto link=self.m_aEntryActivateHdl;
        return link.IsSet() && link.Call(self);
    }
public:
    OwnedEntryTreeView251(std::unique_ptr<Container> h,std::unique_ptr<Entry> e,
                          std::unique_ptr<TreeView> t,Part251& entryRow,Part251& treeRow)
        :EntryTreeView(std::move(e),std::move(t)),host(std::move(h)),field(entryRow),list(treeRow) {
        m_xEntry->connect_changed(LINK_NONMEMBER(this,typed251));
        m_xEntry->connect_key_press(LINK_NONMEMBER(this,key251));
        m_xEntry->connect_insert_text(LINK_NONMEMBER(this,insert251));
        m_xEntry->connect_activate(LINK_NONMEMBER(this,activate251));
        m_xTreeView->connect_selection_changed(LINK_NONMEMBER(this,picked251));
    }
    void make_sorted() override {m_xTreeView->make_sorted();}
    bool changed_by_direct_pick() const override {return *direct;}
    void set_entry_completion(bool enabled,bool sensitive) override {
        completion=enabled;caseSensitive=sensitive;
    }
    void grab_focus() override {m_xEntry->grab_focus();}
    bool has_focus() const override {return m_xEntry->has_focus();}
    void connect_focus_in(const Link<Widget&,void>& link) override {m_xEntry->connect_focus_in(link);}
    void connect_focus_out(const Link<Widget&,void>& link) override {m_xEntry->connect_focus_out(link);}

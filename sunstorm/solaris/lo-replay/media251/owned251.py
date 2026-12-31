exec(open('weld-forward251.py').read())
from xml.etree import ElementTree as ET
import runpy
import sys
output251=P(sys.argv[1]) if len(sys.argv)==2 else P('.')
families='Widget Container Box Frame Grid Button Dialog Label CheckButton RadioButton Entry ToggleButton ProgressBar LevelBar TextView Scale Scrollbar Spinner SpinButton FormattedSpinButton Calendar Notebook Paned Expander ScrolledWindow ComboBox TreeView IconView Image DrawingArea LinkButton Menu MenuButton Toolbar Popover Assistant MessageDialog'.split()
if os.environ.get('SST251_ADAPTERS_ONLY')!='1':
    files=set()
    for module in 'sc sw sd cui svx sfx2 vcl svtools filter framework'.split():
        for path in (root.parents[2]/module).glob('uiconfig/**/*.ui'):
            tree=ET.parse(path)
            if any(tree.find("./object[@class='"+x+"']") is not None for x in ('GtkDialog','GtkMessageDialog','GtkMenu','GtkPopover','GtkAssistant','GtkBox','GtkGrid','GtkFrame','GtkScrolledWindow','GtkNotebook','GtkPaned','GtkToolbar','GtkEntry','GtkToggleButton','GtkComboBoxText')) and all(
                o.get('class') in ['Gtk'+k for k in families]+['GtkStatusbar','GtkSizeGroup','GtkButtonBox','AtkObject','GtkAdjustment','GtkViewport','GtkComboBoxText','GtkListStore','GtkTreeStore','GtkTextBuffer','GtkMenuToolButton','GtkCellRendererPixbuf','GtkTreeViewColumn','GtkCellRendererText','GtkCellRendererToggle','GtkSeparator','GtkTreeSelection','GtkToolItem','GtkToolButton','GtkToggleToolButton','GtkRadioToolButton','GtkSeparatorToolItem','GtkMenuItem','GtkCheckMenuItem','GtkRadioMenuItem','GtkSeparatorMenuItem','GtkImageMenuItem'] for o in tree.iter('object')):
                files.add(path.name)
    assert {'deletecells.ui','scrollbars.ui'} <= files
    (output251/'owned-files251.inc').write_text(''.join('u"'+x+'",\n' for x in sorted(files)))
out=[]
methods={}
shared_widget=P('widget-owned251.inc').read_text()
for k in families:
    typ='Owned'+k+'251'
    fn='weld_'+re.sub('([a-z])([A-Z])',r'\1_\2',k).lower()
    cond={'Widget':'true','Box':'p->type==u"GtkBox" || p->type==u"GtkButtonBox"','Container':'p->type==u"GtkBox" || p->type==u"GtkGrid" || p->type==u"GtkFrame" || p->type==u"GtkScrolledWindow" || p->type==u"GtkNotebook" || p->type==u"GtkPaned"'}.get(k,'p->type==u"Gtk'+k+'"')
    numeric=k in ('SpinButton','FormattedSpinButton')
    if k=='ComboBox': cond='p->kind==COMBO251'
    if k in ('TreeView','IconView'): cond+=' && !p->listBound'
    if numeric: cond='p->kind==SPIN251'
    # SfxTabDialogController probes these buttons even in forms that omit
    # them. A present control must still satisfy its declared Weld type.
    optional=''
    if k=='Button':
        optional='''
        if(!p && (id==u"apply" || id==u"user" || id==u"standard")) {
            auto* tabs=model->find(u"tabcontrol"_ustr);
            if(tabs && tabs->type==u"GtkNotebook") return nullptr;
        }'''
    elif k=='Menu':
        # SwContentTree still probes the retired drag-mode submenu. Like
        # SalInstanceBuilder and GTK, return null for this absent object.
        # Missing required menus and wrong types remain hard failures.
        optional='''
        if(!p && id==u"dragmodemenu" && model->file==u"modules/swriter/ui/navigatorcontextmenu.ui")
            return nullptr;'''
    elif k=='Container':
        # WeldToolbarPopup requests its content by role. Some GtkPopover
        # layouts name that same direct child box1/grid1 or omit its ID.
        # Preserve its original ID and return the very same native part.
        optional='''
        if(!p && model->popup && id==u"container") {
            auto* root=model->find(model->dialogId);
            if(root && root->type==u"GtkPopover") {
                for(auto& child:model->parts) {
                    if(child.logicalParent!=root) continue;
                    if(p) fail251(model->file,id,"ambiguous popover content");
                    p=&child;
                }
            }
        }'''
    elif k=='Widget':
        # Align only tab pages which supply a main grid (sfx2/tabdlg.cxx).
        optional='\n        if(!p && id==u"maingrid") return nullptr;'
    methods[fn]=f'''std::unique_ptr<{k}> {fn}(const OUString& id) override {{
        auto* p=model->find(id);{optional}
        if(p && ({cond})) return std::make_unique<{typ}>(model,*p);
        fail251(model->file,id,__func__);
    }}'''
    if k=='DrawingArea':
        methods[fn]=methods[fn].replace('const OUString& id)','const OUString& id,const rtl::Reference<comphelper::OAccessible>& a11y,FactoryFunction factory,void* data)').replace('if(p &&','if(!p || p->type!=u"GtkDrawingArea" || !p->surface) fail251(model->file,id,__func__); p->accessible251=a11y; p->surface->testFactory=std::move(factory); p->surface->testController=data; if(p &&').replace('weld_drawing_area(id);','weld_drawing_area(id,a11y,factory,data);')
    if k=='ScrolledWindow':
        methods[fn]=methods[fn].replace('const OUString& id)','const OUString& id,bool managed)').replace('if(p &&','if(p && p->kind==VIEW251) p->managedScroll=managed; if(p && (!managed || p->kind==VIEW251) &&').replace('weld_scrolled_window(id);','weld_scrolled_window(id,managed);')
    bases=[] if k=='Menu' else ['Widget']
    if k=='MenuButton': bases.extend(['Button','Toggleable','ToggleButton'])
    if k in ('Box','Frame','Grid','Dialog','Popover','Assistant','MessageDialog'): bases.append('Container')
    if k in ('Dialog','Assistant','MessageDialog'): bases.append('Window')
    if k in ('Assistant','MessageDialog'): bases.append('Dialog')
    if numeric or k in ('Entry','TextView'): bases.append('TextWidget')
    if numeric: bases.append('Entry')
    if k=='ToggleButton': bases.extend(['Button','Toggleable'])
    if k=='RadioButton': bases.append('Toggleable')
    if k in ('TreeView','IconView'): bases.append('ItemView')
    if k!='Widget': bases.append(k)
    body=[shared_widget]
    if k!='Menu':
        exec(P('input-owned251.py').read_text())
    if k=='Grid': body.append(P('grid-owned251.inc').read_text())
    if k=='Box': body.append(P('box-owned251.inc').read_text())
    if k=='Container' or 'Container' in bases:
        body.append(P('container-owned251.inc').read_text())
        body.append('''css::uno::Reference<css::awt::XWindow> CreateChildFrame() override {
            model->materialize251(part);
            return part.component251(true);
        }''')
        if 'Window' in bases:
            body.append('css::uno::Reference<css::awt::XWindow> GetXWindow() override {return part.component251(false);}')
        body.append('void child_grab_focus() override {focusChild251(*model,part);}')
    if k not in ('Menu','DrawingArea','Image'): body.append(P('snapshot-owned251.inc').read_text())
    if k=='Menu': body=[]
    if k!='Menu':
        body.append('''
        bool get_sensitive() const override {return part.enabled;}
        void set_sensitive(bool v) override {if(part.enabled==v) return;part.enabled=v;part.dirtySensitive=true;model->state251(part,false,v);}
        bool get_visible() const override {return part.visible;}
        bool is_visible() const override {return model->visible251(part);}
        void show() override {if(part.visible==true) return;part.visible=true;part.dirtyVisible=true;model->state251(part,true,true);}
        void hide() override {if(part.visible==false) return;part.visible=false;part.dirtyVisible=true;model->state251(part,true,false);}''')
    if k in ('ProgressBar','LevelBar'):
        num='int' if k=='ProgressBar' else 'double'
        body.append(f'void set_percentage({num} v) override {{{{part.percent=v;part.dirtyState=true;model->publish251(part);}}}}')
    elif k in ('DrawingArea','Image'):
        if k=='DrawingArea':
            body.append(P('drawing-owned251.inc').read_text().replace('#include "drawing-accessible251.inc"',P('drawing-accessible251.inc').read_text()))
        else:
            body.append(P('image-owned251.inc').read_text())
    elif k in ('TreeView','IconView'):
        body.append(P('items-owned251.inc').read_text())
        body.append(P('row-art251.inc').read_text())
        if k=='TreeView':
            body.append(P('tree-owned251.inc').read_text())
            body.append(P('tree-hierarchy251.inc').read_text())
            body.append(P('tree-order251.inc').read_text())
            body.append(P('tree-columns251.inc').read_text())
            body.append(P('tree-edit251.inc').read_text())
            body.append(P('tree-art251.inc').read_text())
            body.append(P('tree-selection251.inc').read_text())
        else:
            body.append(P('icons-owned251.inc').read_text())
    elif k=='ComboBox':
        body.append(P('combo-owned251.inc').read_text())
        body.append(P('combo-entry251.inc').read_text())
    elif k=='Calendar':
        body.append('''void set_date(const Date& d) override {
            if(d.GetYear()<1 || d.GetYear()>9999 || !d.IsValidDate()) fail251(model->file,part.id,__func__);
            else {part.setDate(d);part.dirtyState=true;model->publish251(part);}
        }
        Date get_date() const override {return part.date();}
        void changed251(Part251& v) override {
            if(&v!=&part) return;
            if(v.active) signal_activated();else signal_selected();
        }

''')
    elif k=='Spinner':
        body.append('''void start() override {{part.active=true;part.dirtyState=true;model->publish251(part);}}
        void stop() override {{part.active=false;part.dirtyState=true;model->publish251(part);}}''')
    elif k in ('Scale','Scrollbar'):
        prefix='adjustment_' if k=='Scrollbar' else ''
        fields={'value':'value'}
        if k=='Scrollbar':
            fields.update(upper='upper',lower='lower',page_size='size',page_increment='page',step_increment='step')
        for prop,field in fields.items():
            body.append(f"""
            int {prefix}get_{prop}() const override {{return part.rangeState251().{field};}}
            void {prefix}set_{prop}(int v) override {{
                {{part.rangeState251().{field}=v;part.dirtyState=true;model->publish251(part);}}
            }}""")
        if k=='Scale':
            body.append("""
            void set_range(int a,int b) override {{
                part.rangeState251().lower=a; part.rangeState251().upper=b; part.dirtyState=true;
                if(a<=b) part.rangeState251().value=std::clamp(part.rangeState251().value,a,b);
                model->publish251(part);
            }}
            void set_increments(int a,int b) override {{
                part.rangeState251().step=a;part.rangeState251().page=b;part.dirtyState=true;model->publish251(part);
            }}
            void get_increments(int& a,int& b) const override {{
                a=part.rangeState251().step;b=part.rangeState251().page;
            }}""")
        body.append(f'void changed251(Part251& v) override {{if(&v==&part) signal_{prefix}value_changed();}}')
        body.append(f'')
    elif 'Container' not in bases and k not in ('Widget','Notebook','Paned','ScrolledWindow','Menu','Toolbar'):
        prop='text'  if numeric or k in ('Entry','TextView') else 'label'
        prefix='do_' if numeric or k in ('Entry','TextView') else ''
        body.append(f'''
        OUString get_{prop}() const override {{return part.text;}}
        void {prefix}set_{prop}(const OUString& v) override {{model->label251(part,v);}}''')
    if k=='Popover':
        body.append(P('popover-owned251.inc').read_text())
    if k in ('Menu','MenuButton','Toolbar'): exec(P('commands-owned251.py').read_text())
    if k=='LinkButton':
        body.append(P('link-owned251.inc').read_text())
    if k in ('Notebook','Paned','Expander','ScrolledWindow'): exec(P('layout-owned251.py').read_text())
    if k in ('RadioButton','ToggleButton'):
        body.append('''bool get_active() const override {return part.active;}
        void do_set_active(bool v) override {model->activate(part,v);}''')
    if k=='CheckButton':
        body.append('''TriState get_state() const override {return part.mixed?TRISTATE_INDET:(part.active?TRISTATE_TRUE:TRISTATE_FALSE);}
        void do_set_state(TriState v) override {model->activate(part,v==TRISTATE_TRUE,v==TRISTATE_INDET);}''')
    if numeric:
        exec(P('spin-owned251.py').read_text())
    if numeric or k in ('Entry','TextView'):
        body=[x for x in body if 'void do_set_text(' not in x]
        body.append('OUString get_text() const override {return part.text;}')
        body.append(P('text-owned251.inc').read_text())
        if k!='TextView':
            body.append(P('visibility251.inc').read_text())
            body.append('''void set_width_chars(int n) override {
                editState251().columns=n<=0?(part.kind==SPIN251?16:36):std::min(n,32767);
                applyEdit251(EDITCONFIG251);
            }
            int get_width_chars() const override {return editState251().columns;}''')
    if k=='TextView':
        body.append('''void changed251(Part251& v) override {
            if(&v!=&part) return;
            if(v.scrollingAxis==1) signal_vadjustment_value_changed();
            else signal_changed();
        }''')
    if k=='Entry' or numeric:
        body.append("""
        bool filtersEntry251() const override {return m_aInsertTextHdl.IsSet();}
        bool filterEntry251(OUString& text) override {
            auto handler=m_aInsertTextHdl;
            return !handler.IsSet() || handler.Call(text);
        }
        bool entryActivate251() override {
            auto handler=m_aActivateHdl;
            return handler.IsSet() && handler.Call(*this);
        }""")
    if k=='Entry':
        body.append("""
        void changed251(Part251& v) override {if(&v==&part) signal_changed();}
        void connect_changed(const Link<Entry&,void>& link) override {
            Entry::connect_changed(link);
        }""")
    if k in ('ToggleButton','RadioButton','CheckButton'):
        body.append("""
        void changed251(Part251& v) override {if(&v==&part) signal_toggled();}
        void connect_toggled(const Link<Toggleable&,void>& link) override {
            Toggleable::connect_toggled(link);
        }""")
    if k in ('Scrollbar','ScrolledWindow','TextView'): exec(P('adjustment-owned251.py').read_text())
    if k=='Container': body.append(P('page-owned251.inc').read_text())
    if k=='Assistant':
        body.append(P('assistant-owned251.inc').read_text())
    if k in ('Dialog','Assistant','MessageDialog'):
        body.append('''
        int run() override {int id=model->run(); if(id<0) fail251(model->file,part.id,__func__);return id;}
        void response(int id) override {auto hold=model;hold->response251(id);}
        void set_title(const OUString& v) override {
            if(model->title==v) return;
            model->title=v;
            if(!model->window.session) return;
            OUString display=v;
            if(auto* wizard=model->wizard) {
                int i=wizard->layout.value;
                if(i>=0 && i<int(wizard->pages.size()) && !wizard->pages[i]->text.isEmpty())
                    display+=u" - "_ustr+wizard->pages[i]->text;
            }
            if(!FormModel251::encode(display,model->caption)) fail251(model->file,part.id,__func__);
            tablabel251 label{model->caption.getStr()};
            auto* ops=model->window.ops;
            if(!ops || !ops->op || !ops->op(ops->handle,SHELLTITLE251,reinterpret_cast<int*>(&label)))
                fail251(model->file,part.id,__func__);
        }
        OUString get_title() const override {return model->title;}
        void set_default_response(int id) override {model->setDefault251(id);}''')
        for cls,arg in [('DialogController','owner'),('Dialog','self')]:
            body.append(f'''bool runAsync(const std::shared_ptr<{cls}>& {arg},const std::function<void(sal_Int32)>& cb) override {{
            if(model->begin({arg},cb)) return true;
            fail251(model->file,part.id,__func__);}}''')
    if k in ('Dialog','Assistant','MessageDialog'):
        body.append(P('window-owned251.inc').read_text())
        if k!='MessageDialog':
            body.append('std::unique_ptr<Container> weld_content_area() override {return std::make_unique<OwnedContainer251>(model,part);}')
    if k=='MessageDialog': body.append(P('message-owned251.inc').read_text())
    if k in ('Button','ToggleButton','MenuButton'): body.append(P('button-icon251.inc').read_text())
    exec(P('buttons-owned251.py').read_text())
    exec(P('style-owned251.py').read_text())
    if k in ('TreeView','DrawingArea'):
        tree=k=='TreeView'
        allow='bool icon=true;if(m_aDragBeginHdl.IsSet() && m_aDragBeginHdl.Call(icon)) return 0;' if tree else 'if(m_aDragBeginHdl.IsSet() && m_aDragBeginHdl.Call(*this)) return 0;'
        body.append(P('drag-source251.inc').read_text().replace('@CLASS@',typ).replace('@ALLOW@',allow).replace('@TREE@','this' if tree else 'nullptr'))
        if tree: body.append('TreeView* get_drag_source() const override {return DragListener251::source();}')
    skip=set(re.findall(r'(\w+)\([^()]*\)\s*(?:const\s*)?override',' '.join(body)))
    if k in ('Dialog','Assistant','MessageDialog'): skip.add('runAsync')
    if k in ('TreeView','IconView'): skip.add('selected_foreach')
    if k=='TreeView': skip.update(['all_foreach','visible_foreach','bulk_insert_for_each'])
    init='GetFormatter();' if k=='FormattedSpinButton' else ''
    cleanup=''
    if k=='Scrollbar':
        for i,code in enumerate(body):
            for marker in ('part.dirtyState=true;', 'part.dirtyVisible=true;', 'part.dirtySensitive=true;', 'a.mask|=bit;'):
                code=code.replace(marker,marker+'syncScroll251();')
            body[i]=code.replace('model->visible251(part)','(model->visible251(part) || (part.visible && scrollHost && scrollHost->IsReallyVisible()))')
        body.append(P('embedded-owned251.inc').read_text())
        init='syncScroll251();'
        cleanup='scrollHost.disposeAndClear();'
    if k=='ScrolledWindow':
        init='if(model->stripView==&part) part.notifyScroll={this,[](void* key){static_cast<OwnedScrolledWindow251*>(key)->signal_vadjustment_value_changed();}};'
        cleanup='part.notifyScroll.disconnect(this);'
        body[:]=[frag.replace('a.mask|=bit;', 'a.mask|=bit;if(model->stripView==&part && model->strip) static_cast<StripHost251*>(model->strip.get())->refresh();') for frag in body]
    if k=='ComboBox': cleanup='part.combo->wire.owner=nullptr;part.combo->wire.render=nullptr;part.combo->wire.menu=nullptr;'
    if k in ('Menu','MenuButton'): cleanup='if(cancelPopup251) cancelPopup251->cancelled=1;'
    if k=='Button':
        for i,code in enumerate(body):
            code=code.replace('part.operate(RESIZE251);','part.operate(RESIZE251);syncStrip251(true);')
            code=code.replace('part.dirtyVisible=true;', 'part.dirtyVisible=true;syncStrip251(true);')
            code=code.replace('part.dirtySensitive=true;', 'part.dirtySensitive=true;syncStrip251(false);')
            body[i]=code.replace('model->visible251(part)','(model->visible251(part) || (part.visible && part.stripHandle && model->strip && model->strip->IsReallyVisible()))')
        body.append(P('embedded-button251.inc').read_text())
        init='bindStrip251();'
        cleanup='if(part.stripIcon && part.stripEvent.disconnect(this)) syncStrip251(false);part.click.disconnect(this);'
    if k in ('TreeView','IconView'):
        init='part.listBound=true;keys.reserve(part.options.size());for(size_t i=0;i<part.options.size();++i) keys.push_back(++sequence);'
        cleanup='part.listBound=false;'
    if k=='Popover':
        cleanup='if(model->running){model->callback={};model->complete(RET_CANCEL);}'
    if k=='DrawingArea':
        init='bind251();if(model->stripCanvas==&part && !part.surface->prepare(part.layout)) fail251(model->file,part.id,"prepare embedded canvas");'
        cleanup='part.surface->draw={};part.surface->mouse={};part.surface->callbacks.key=nullptr;part.surface->callbacks.keyOwner=nullptr;part.surface->testFactory={};part.surface->testController=nullptr;if(model->stripCanvas==&part && model->strip) static_cast<StripHost251*>(model->strip.get())->refresh();device.disposeAndClear();'
    if k=='LinkButton':
        init='part.select=true;'
        cleanup='part.select=false;'
    if k in ('TreeView','DrawingArea'):
        cleanup='if(part.ops.dragOwner==this){part.ops.dragOwner=nullptr;part.ops.drag=nullptr;if(part.ops.handle) part.operate(DRAGBIND251);}'+cleanup
    base=': public virtual Dialog' if k=='Dialog' else 'final : public '+k
    out.append(f'''class {typ} {base}, public Peer251 {{
    std::shared_ptr<FormModel251> model;
    Part251& part;
    FormModel251* formModel251() const override {{return model.get();}}
    Part251* part251() const override {{return &part;}}
public:
    {typ}(std::shared_ptr<FormModel251> m,Part251& p):model(m),part(p){{model->peers.push_back(this);{init}}}
    ~{typ}() override {{{cleanup}auto& v=model->peers; v.erase(std::remove(v.begin(),v.end(),this),v.end());}}
    ''')
    if k=='Dialog':
        out.append('friend class OwnedColorChooser251;')
    out.extend(body)
    out.extend(emit(bases,skip,'model->file,part.id'))
    out.append('};')
# The picker controller already owns a native Dialog. Share its model and
# root part so async completion, modality and color controls use one form.
out.append('''// Only this object constructs the Motif implementation. Keep its base
// class vtable and construction table private to the desktop executable.
asm(".hidden _ZTVN4weld18ColorChooserDialogE");
asm(".hidden _ZTTN4weld18ColorChooserDialogE");
class OwnedColorChooser251 final : public OwnedDialog251, public ColorChooserDialog {
    std::unique_ptr<::ColorPickerDialog> picker;
public:
    OwnedColorChooser251(OwnedDialog251& dialog,std::unique_ptr<::ColorPickerDialog> controller)
        : OwnedDialog251(dialog.model,dialog.part), picker(std::move(controller)) {}
    void set_color(const Color& color) override { picker->SetColor(color); }
    Color get_color() const override { return picker->GetColor(); }
};''')
out.append(P('entry-tree-owned251.inc').read_text())
out.extend(emit(['Widget'],{'grab_focus','has_focus','connect_focus_in','connect_focus_out'},'host'))
out.append('};')
methods['weld_entry_tree_view']='''std::unique_ptr<EntryTreeView> weld_entry_tree_view(const OUString& id,const OUString& entry,const OUString& tree) override {
    auto* p=model->find(id);auto* e=model->find(entry);auto* t=model->find(tree);
    if(p && e && t && (p->type==u"GtkBox" || p->type==u"GtkGrid") && e->kind==FIELD251 && t->type==u"GtkTreeView" && !t->listBound)
        return std::make_unique<OwnedEntryTreeView251>(weld_container(id),weld_entry(entry),weld_tree_view(tree),*e,*t);
    fail251(model->file,id,__func__);
}'''
out.append('''class OwnedBuilder251 final : public Builder {
    std::shared_ptr<FormModel251> model;

public:
    explicit OwnedBuilder251(std::shared_ptr<FormModel251> m):model(m){}
    ~OwnedBuilder251() override {
        if(model->inlinePanel) model->disposePanel251();
        else model->releaseBuilder251();
    }''')
methods['weld_metric_spin_button']='''std::unique_ptr<MetricSpinButton> weld_metric_spin_button(const OUString& id,FieldUnit unit) override {
    auto* p=model->find(id);
    if(p && p->kind==SPIN251)
        return std::make_unique<MetricSpinButton>(weld_spin_button(id),unit);
    fail251(model->file,id,__func__);
}'''
methods['create_size_group']='''std::unique_ptr<SizeGroup> create_size_group(VclSizeGroupMode mode) override {
    auto& group=model->sizeSets.emplace_back();group.mode=mode;
    return std::make_unique<OwnedSizeGroup251>(model,group);
}'''
methods['create_screenshot_window']='''std::unique_ptr<Window> create_screenshot_window() override {
    auto* p=model->find(model->dialogId);
    if(p && p->type==u"GtkDialog") return weld_dialog(p->id);
    if(p && p->type==u"GtkMessageDialog") return weld_message_dialog(p->id);
    if(p && p->type==u"GtkAssistant") return weld_assistant(p->id);
    fail251(model->file,model->dialogId,__func__);
}'''
out.extend(methods.values())
out.extend(emit(['Builder'],methods,'model->file,OUString()'))
out.append('};')
out.append(runpy.run_path('interim-forms251.py')['generate'](root.parents[2]))
(output251/'owned-adapters251.inc').write_text('\n'.join(out)+'\n')

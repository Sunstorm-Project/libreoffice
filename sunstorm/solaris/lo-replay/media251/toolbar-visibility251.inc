// SPDX-License-Identifier: MPL-2.0
// Included inside framework in layoutmanager.cxx. All access under SolarMutex.
// Keep the old class size. Detached owners must not keep a document alive.
namespace {
enum class BarOp251 { Request, Destroy, Show, Hide, Query };
using BarChanges251 = std::vector<std::pair<OUString,bool>>;
struct BarOwner251 {
    const LayoutManager* owner;
    XFrame* frame;
    BarChanges251 changes;
    BarOwner251* next;
    bool focusFind=false;
};
BarOwner251* barOwners251 = nullptr;

void forgetBars251(const LayoutManager* owner) {
    SolarMutexGuard guard;
    for(auto** link=&barOwners251; *link; link=&(*link)->next) {
        auto* row=*link;
        if(row->owner!=owner) continue;
        *link=row->next;
        delete row;
        return;
    }
}

bool fixedBar251(const OUString& module,const OUString& name) {
    if(name==u"standardbar") return true;
    if(module==u"com.sun.star.text.TextDocument") return name==u"textobjectbar";
    if(module==u"com.sun.star.sheet.SpreadsheetDocument") return name==u"formatobjectbar";
    return module==u"com.sun.star.drawing.DrawingDocument" &&
           (name==u"toolbar" || name==u"drawingobjectbar");
}

// Only explicit View actions are persistent. SFX destroys contextual bars
// when the selection changes and requests them again on re-entry.
bool changeBar251(const LayoutManager* owner, const Reference<XFrame>& frame,
                  const Reference<awt::XWindow>& container,
                  const Reference<XNameAccess>& config,const OUString& module,
                  const OUString& name,BarOp251 op) {
    SolarMutexGuard guard;
    if(!frame.is() || name.isEmpty() || module.isEmpty()) return false;
    bool initial=fixedBar251(module,name);
    bool show=op==BarOp251::Show;
    auto* original=frame.get();
    if(config.is() && (op==BarOp251::Request || op==BarOp251::Show || op==BarOp251::Hide)) {
        OUString url=u"private:resource/toolbar/"_ustr+name;
        if(config->hasByName(url)) {
            Sequence<PropertyValue> properties;
            if(!(config->getByName(url)>>=properties))
                throw RuntimeException(u"Invalid toolbar window state: "_ustr+url);
            bool found=false;
            for(auto& prop : asNonConstRange(properties)) {
                if(prop.Name!=WINDOWSTATE_PROPERTY_VISIBLE) continue;
                bool visible=false;
                if(!(prop.Value>>=visible))
                    throw RuntimeException(u"Invalid toolbar visibility: "_ustr+url);
                found=true;
                if(op==BarOp251::Request) show=visible;
                else if(visible!=show) {
                    prop.Value<<=show;
                    Reference<XNameReplace>(config,UNO_QUERY_THROW)->replaceByName(url,Any(properties));
                }
                break;
            }
            if(!found && op!=BarOp251::Request) {
                auto count=properties.getLength();
                properties.realloc(count+1);
                properties.getArray()[count]=comphelper::makePropertyValue(WINDOWSTATE_PROPERTY_VISIBLE,show);
                Reference<XNameReplace>(config,UNO_QUERY_THROW)->replaceByName(url,Any(properties));
            }
        } else if(op==BarOp251::Request) return false;
    } else if(op==BarOp251::Request) return false;
    if(frame.get()!=original) return false;
    auto* row=barOwners251;
    while(row && row->owner!=owner) row=row->next;
    if(row && row->frame!=original) return false;
    bool current=initial;
    size_t index=0;
    if(row) {
        for(;index<row->changes.size();++index) {
            if(row->changes[index].first!=name) continue;
            current=row->changes[index].second;
            break;
        }
    }
    if(op==BarOp251::Query) return current;
    // The upstream Find dispatcher calls showElement even if a previous
    // invocation already displayed the bar. Consume that focus request
    // once. A saved visibility preference must not steal document input.
    bool focus=op==BarOp251::Show && name==u"findbar";
    if(current==show && !focus) return false;
    if(!row) {
        row=new BarOwner251{owner,original,{},barOwners251};
        barOwners251=row;
    }
    if(name==u"findbar") row->focusFind=focus;
    if(current!=show && show==initial) {
        row->changes.erase(row->changes.begin()+index);
        if(row->changes.empty()) forgetBars251(owner);
    }
    else if(current!=show) row->changes.emplace_back(name,show);
    if(container.is()) {
        auto* win=getTopSystemWindow(container);
        auto* menu=win ? win->GetMenuBar() : nullptr;
        if(menu && menu->GetWindow()) menu->GetWindow()->Invalidate();
    }
    return true;
}
}

SAL_DLLPRIVATE bool hasBarChanges251() {
    return barOwners251!=nullptr;
}
SAL_DLLPRIVATE bool snapshotBars251(XFrame* frame,std::vector<std::pair<OUString,bool>>& out) {
    for(auto* row=barOwners251;row;row=row->next) {
        if(row->frame!=frame) continue;
        out=row->changes;
        bool focus=row->focusFind;
        row->focusFind=false;
        return focus;
    }
    return false;
}

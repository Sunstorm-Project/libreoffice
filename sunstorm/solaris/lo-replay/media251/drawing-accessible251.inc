// Construct peers only for requested native parts. A retained UNO reference
// cannot keep a dialog, its document or its Xt handles alive.
class Accessible251 final : public comphelper::OAccessible {
    using Ref=css::uno::Reference<css::accessibility::XAccessible>;
    std::weak_ptr<FormModel251> owner;
    Part251* target;
    std::shared_ptr<FormModel251> live() const {
        auto m=owner.lock();
        if(m) for(auto& p:m->parts) if(&p==target) return m;
        return {};
    }
    sal_Int32 color(int n) {
        SolarMutexGuard guard;
        auto m=live();
        int rgb[2]={};
        if(m) target->operate(ACCESSCOLORS251,rgb);
        return rgb[n];
    }
public:
    Accessible251(const std::shared_ptr<FormModel251>& m,Part251* p):owner(m),target(p){}
    static rtl::Reference<comphelper::OAccessible> peer(const std::shared_ptr<FormModel251>& m,Part251* p) {
        if(!p) return {};
        for(auto& row:m->parts) if(&row==p) {
            if(!row.accessible251) row.accessible251=new Accessible251(m,p);
            return row.accessible251;
        }
        return {};
    }
    static a11yrelationset relations(const std::shared_ptr<FormModel251>& m,Part251& p) {
        rtl::Reference<utl::AccessibleRelationSetHelper> result=new utl::AccessibleRelationSetHelper;
        auto add=[&](Part251* other,css::accessibility::AccessibleRelationType type) {
            if(!other || other==&p) return;
            auto item=peer(m,other);
            if(!item) return;
            css::uno::Sequence<Ref> refs{item};
            result->AddRelation(css::accessibility::AccessibleRelation(type,refs));
        };
        add(p.labeledBy,css::accessibility::AccessibleRelationType_LABELED_BY);
        for(auto& row:m->parts) if(row.labeledBy==&p)
            add(&row,css::accessibility::AccessibleRelationType_LABEL_FOR);
        for(auto* q=p.logicalParent;q;q=q->logicalParent) if(q->type==u"GtkFrame") {
            add(q,css::accessibility::AccessibleRelationType_MEMBER_OF);break;
        }
        return result;
    }
    sal_Int64 SAL_CALL getAccessibleChildCount() override {
        SolarMutexGuard guard;
        auto m=live();
        sal_Int64 count=0;
        if(m) for(auto& p:m->parts) if(p.logicalParent==target) ++count;
        return count;
    }
    Ref SAL_CALL getAccessibleChild(sal_Int64 index) override {
        SolarMutexGuard guard;
        auto m=live();
        if(m && index>=0) for(auto& p:m->parts) if(p.logicalParent==target && index--==0) return peer(m,&p);
        throw css::lang::IndexOutOfBoundsException();
    }
    Ref SAL_CALL getAccessibleParent() override {
        SolarMutexGuard guard;
        auto m=live();
        if(!m) return {};
        return peer(m,target->logicalParent);
    }
    sal_Int16 SAL_CALL getAccessibleRole() override {
        SolarMutexGuard guard;
        using namespace css::accessibility;
        auto m=live();
        if(!m) return AccessibleRole::UNKNOWN;
        if(target->type==u"GtkFrame") return AccessibleRole::GROUP_BOX;
        if(target->type==u"GtkDrawingArea") return AccessibleRole::CANVAS;
        if(target->kind==LABEL251) return AccessibleRole::LABEL;
        if(target->id==m->dialogId) return AccessibleRole::DIALOG;
        return AccessibleRole::PANEL;
    }
    OUString SAL_CALL getAccessibleDescription() override {
        SolarMutexGuard guard;
        return live()?target->description:OUString();
    }
    OUString SAL_CALL getAccessibleId() override {
        SolarMutexGuard guard;
        return live()?target->id:OUString();
    }
    OUString SAL_CALL getAccessibleName() override {
        SolarMutexGuard guard;
        auto m=live();
        if(!m) return {};
        if(!target->accessibleName.isEmpty()) return target->accessibleName;
        if(target->id==m->dialogId) return m->title;
        auto* p=target->labeledBy?target->labeledBy:target;
        if(p->frameTitle) p=p->frameTitle;
        if(p->kind==FIELD251 || p->kind==SPIN251 || p->kind==MULTILINE251) return {};
        return p->text.replaceFirst("~","");
    }
    a11yrelationset SAL_CALL getAccessibleRelationSet() override {
        SolarMutexGuard guard;
        auto m=live();
        return m?relations(m,*target):a11yrelationset();
    }
    sal_Int64 SAL_CALL getAccessibleStateSet() override {
        SolarMutexGuard guard;
        using namespace css::accessibility;
        auto m=live();
        if(!m) return AccessibleStateType::DEFUNC;
        sal_Int64 flags=0;
        int dims[6]={};
        if(target->enabled) flags|=AccessibleStateType::ENABLED|AccessibleStateType::SENSITIVE;
        if(target->visible) flags|=AccessibleStateType::VISIBLE;
        if(target->operate(VISIBLEGEOMETRY251,dims)) flags|=AccessibleStateType::SHOWING;
        if(target->ops.canFocus>0) flags|=AccessibleStateType::FOCUSABLE;
        if(target->operate(HASFOCUS251)) flags|=AccessibleStateType::FOCUSED;
        return flags;
    }
    css::awt::Point SAL_CALL getLocationOnScreen() override {
        SolarMutexGuard guard;
        auto m=live();
        int d[6]={};
        if(m) target->operate(GEOMETRY251,d);
        return {d[0],d[1]};
    }
    css::awt::Rectangle implGetBounds() override {
        SolarMutexGuard guard;
        auto m=live();
        int d[6]={},parent[6]={};
        if(!m || !target->operate(GEOMETRY251,d)) return {};
        if(target->logicalParent) target->logicalParent->operate(GEOMETRY251,parent);
        return {d[0]-parent[0],d[1]-parent[1],d[2],d[3]};
    }
    Ref SAL_CALL getAccessibleAtPoint(const css::awt::Point& pt) override {
        SolarMutexGuard guard;
        auto m=live();
        if(!m) return {};
        auto base=getLocationOnScreen();
        for(auto& p:m->parts) if(p.logicalParent==target) {
            int d[6]={};
            if(!p.operate(VISIBLEGEOMETRY251,d)) continue;
            int x=pt.X+base.X-d[0],y=pt.Y+base.Y-d[1];
            if(x>=0 && y>=0 && x<d[2] && y<d[3]) return peer(m,&p);
        }
        return {};
    }
    void SAL_CALL grabFocus() override {
        SolarMutexGuard guard;
        if(live()) target->operate(FOCUS251);
    }
    sal_Int32 SAL_CALL getForeground() override {return color(0);}
    sal_Int32 SAL_CALL getBackground() override {return color(1);}
};
rtl::Reference<comphelper::OAccessible> get_accessible_parent() override {
    return Accessible251::peer(model,part.logicalParent);
}
a11yrelationset get_accessible_relation_set() override {
    return Accessible251::relations(model,part);
}
AbsoluteScreenPixelPoint get_accessible_location_on_screen() override {
    int dims[6]={};
    part.operate(GEOMETRY251,dims);
    return AbsoluteScreenPixelPoint(dims[0],dims[1]);
}

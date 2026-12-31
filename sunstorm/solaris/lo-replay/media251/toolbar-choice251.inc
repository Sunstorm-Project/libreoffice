// SPDX-License-Identifier: MPL-2.0
// These stock toolbar slots require values. Keep the icon and section
// geometry, and request the choices only for the duration of activation.
#include "form251.h"
#include <algorithm>
#include <comphelper/processfactory.hxx>
#include <com/sun/star/awt/XDevice.hpp>
#include <com/sun/star/awt/XToolkit.hpp>
#include <com/sun/star/awt/XWindow.hpp>
#include <com/sun/star/awt/XWindowPeer.hpp>
#include <com/sun/star/beans/XPropertySet.hpp>
#include <com/sun/star/container/XNameAccess.hpp>
#include <com/sun/star/frame/Desktop.hpp>
#include <com/sun/star/frame/XFrame.hpp>
#include <com/sun/star/frame/XController.hpp>
#include <com/sun/star/frame/XModel.hpp>
#include <com/sun/star/style/XStyleFamiliesSupplier.hpp>
#include <svl/style.hxx>

// Private UNO sequence metadata, never a plugin API.
asm(".hidden _ZN3com3sun4star3uno8SequenceINS1_3awt14FontDescriptorEE7s_pTypeE");

extern "C" int sst251_form_v32(unsigned long,const char*,item251*,int,int,int,int,
                               change251,void*,layout251*);

namespace {
struct ToolbarChoice251 {
    item251 rows[5]{};
    const std::vector<OUString>* options=nullptr;
    OString entry;
    int apply=2;
    int tenths=0;
    // FontSizeBox uses tenths of a point in the range 20..9999.
    static int parse(const char* p) {
        if(!p || *p<'0' || *p>'9') return 0;
        int value=0;
        while(*p>='0' && *p<='9') {
            value=value*10+(*p++-'0');
            if(value>999) return 0;
        }
        value*=10;
        if(*p=='.' || *p==',') {
            ++p;
            if(*p<'0' || *p>'9') return 0;
            value+=*p++-'0';
        }
        return !*p && value>=20 ? value : 0;
    }

    static int changed(void* data,int index,const char* text,int state) {
        auto& self=*static_cast<ToolbarChoice251*>(data);
        auto& button=self.rows[self.apply];
        if(index==1) {
            if(state==ENTRY_ACTIVATE251) return button.enabled ? ENTRY_DEFAULT251 : 1;
            if(!text) return 0;
            self.entry=OString(text);
            if(!self.options) {
                self.tenths=parse(text);
                button.enabled=self.tenths!=0;
            } else {
                const auto& names=*self.options;
                const OUString value=OStringToOUString(self.entry,osl_getThreadTextEncoding());
                auto found=std::lower_bound(names.begin(),names.end(),value);
                button.enabled=found!=names.end() && *found==value;
                self.rows[2].checked=button.enabled?static_cast<int>(found-names.begin()):-1;
            }
        } else if(index==2 && self.options && state>=0 && state<self.rows[2].length) {
            self.rows[2].checked=state;
            self.entry=menuText251((*self.options)[state]);
            button.enabled=1;
        } else return 0;
        self.rows[1].text=self.entry.getStr();
        return 1;
    }

    int run(unsigned long parent,const char* title,const std::vector<OUString>& names,bool size) {
        std::vector<char> packed;
        layout251 layout[5]{};
        for(auto& row:layout) row.parent=-1;
        rows[1]={FIELD251,1,0,size?5:0,"",0};
        if(!size) {
            apply=3;
            options=&names;
            if(names.empty() || names.size()>32767) return -1;
            for(const auto& name:names) {
                OString bytes=menuText251(name);
                if(bytes.isEmpty() || bytes.indexOf('\0')>=0) return -1;
                packed.insert(packed.end(),bytes.getStr(),bytes.getStr()+bytes.getLength()+1);
            }
            rows[2]={LIST251,1,-1,static_cast<int>(names.size()),packed.data(),0};
        }
        rows[0]={LABEL251,1,0,0,size?"Size in points (2 - 999.9)":title,0};
        rows[apply]={ACTION251,0,0,0,"Apply",0};
        rows[apply+1]={ACTION251,1,0,0,"Cancel",0};
        return sst251_form_v32(parent,title,rows,apply,apply+2,apply,apply+1,changed,this,layout);
    }
};

static bool toolbarChoice251(Menu* root,const OUString& command) {
    using namespace css;
    unsigned long parent=0;
    for(const auto& panel:panels)
        if(panel.root==root) { parent=panel.parent; break; }
    if(!parent) return false;
    auto desktop=frame::Desktop::create(comphelper::getProcessComponentContext());
    auto frame=desktop->getActiveFrame();
    if(!frame.is()) return false;
    auto controller=frame->getController();
    if(!controller.is()) return false;
    const bool size=command==u".uno:FontHeight";
    const bool style=command==u".uno:StyleApply";
    std::vector<OUString> names;
    if(style) {
        uno::Reference<css::style::XStyleFamiliesSupplier> supplier(controller->getModel(),uno::UNO_QUERY_THROW);
        uno::Reference<container::XNameAccess> group;
        if(!(supplier->getStyleFamilies()->getByName(u"ParagraphStyles"_ustr)>>=group) || !group.is())
            return false;
        // The style slot expects the document's UI name, not the API key.
        for(const auto& key:group->getElementNames()) {
            uno::Reference<beans::XPropertySet> entry;
            OUString label;
            if(!(group->getByName(key)>>=entry) || !entry.is() ||
               !(entry->getPropertyValue(u"DisplayName"_ustr)>>=label)) return false;
            names.push_back(label);
        }
    } else if(!size) {
        uno::Reference<awt::XWindowPeer> peer(frame->getContainerWindow(),uno::UNO_QUERY_THROW);
        auto toolkit=peer->getToolkit();
        if(!toolkit.is()) return false;
        auto device=toolkit->createScreenCompatibleDevice(1,1);
        if(!device.is()) return false;
        for(const auto& font:device->getFontDescriptors())
            if(!font.Name.isEmpty()) names.push_back(font.Name);
    }
    std::sort(names.begin(),names.end());
    names.erase(std::unique(names.begin(),names.end()),names.end());
    ToolbarChoice251 choice;
    int result=choice.run(parent,size?"Font Size":style?"Paragraph Style":"Font Name",names,size);
    if(result==choice.apply+1) return true;
    if(result!=choice.apply || !choice.rows[choice.apply].enabled || root->isDisposed() ||
       desktop->getActiveFrame()!=frame || frame->getController()!=controller) return false;
    uno::Sequence<beans::PropertyValue> args(style?2:1);
    auto* values=args.getArray();
    if(size) {
        values[0].Name=u"FontHeight.Height"_ustr;
        values[0].Value<<=(choice.tenths/10.0f);
    } else {
        values[0].Name=style?u"Template"_ustr:u"CharFontName.FamilyName"_ustr;
        values[0].Value<<=names[choice.rows[2].checked];
        if(style) {
            values[1].Name=u"Family"_ustr;
            values[1].Value<<=static_cast<sal_Int16>(SfxStyleFamily::Para);
        }
    }
    return comphelper::dispatchCommand(command,args);
}
}

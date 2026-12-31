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
    enum class Kind { Name, Points, Millimeters, RGB };
    Kind kind=Kind::Name;
    int number=-1;
    // Common document colors from standard.soc. Accept any RGB value,
    // independently of the screen depth and the CDE interface palette.
    static int rgb(const char* p) {
        if(*p=='#') ++p;
        int value=0;
        for(int i=0;i<6;++i) {
            char c=*p++;
            if(c>='0' && c<='9') value=value*16+c-'0';
            else if(c>='A' && c<='F') value=value*16+c-'A'+10;
            else if(c>='a' && c<='f') value=value*16+c-'a'+10;
            else return -1;
        }
        return *p ? -1 : value;
    }

    // FontSizeBox stores tenths of a point. Draw's metricfieldbox
    // stores hundredths of a millimeter and permits a zero hairline.
    static int metric(const char* p,bool width) {
        if(!p || *p<'0' || *p>'9') return -1;
        int value=0;
        while(*p>='0' && *p<='9') {
            value=value*10+(*p++-'0');
            if(value>999) return -1;
        }
        bool decimal=*p=='.' || *p==',';
        if(decimal) {
            ++p;
            if(*p<'0' || *p>'9') return -1;
        }
        for(int digits=width?2:1;digits;--digits) {
            value*=10;
            if(decimal && *p>='0' && *p<='9') value+=*p++-'0';
        }
        if(*p || (width ? value>5000 : value<20)) return -1;
        return value;
    }

    static int changed(void* data,int index,const char* text,int state) {
        auto& self=*static_cast<ToolbarChoice251*>(data);
        auto& button=self.rows[self.apply];
        if(index==1) {
            if(state==ENTRY_ACTIVATE251) return button.enabled ? ENTRY_DEFAULT251 : 1;
            if(!text) return 0;
            self.entry=OString(text);
            if(self.kind==Kind::RGB) {
                self.number=rgb(text);
                button.enabled=self.number>=0;
                self.rows[2].checked=-1;
            } else if(!self.options) {
                self.number=metric(text,self.kind==Kind::Millimeters);
                button.enabled=self.number>=0;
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
            if(self.kind==Kind::RGB) {
                self.entry=OString(self.entry.getStr(),7);
                self.number=rgb(self.entry.getStr());
                button.enabled=self.number>=0;
            } else button.enabled=1;
        } else return 0;
        self.rows[1].text=self.entry.getStr();
        return 1;
    }

    int run(unsigned long parent,const char* title,const std::vector<OUString>& names) {
        std::vector<char> packed;
        layout251 layout[5]{};
        for(auto& row:layout) row.parent=-1;
        const bool numeric=kind==Kind::Points || kind==Kind::Millimeters;
        rows[1]={FIELD251,1,0,numeric?5:0,"",0};
        if(!numeric) {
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
        const char* prompt=title;
        if(kind==Kind::Points) prompt="Size in points (2 - 999.9)";
        if(kind==Kind::Millimeters) prompt="Width in mm (0 - 50.00)";
        if(kind==Kind::RGB) prompt="Document color (#RRGGBB)";
        rows[0]={LABEL251,1,0,0,prompt,0};
        // Give the insensitive action the same caption binding as Weld
        // buttons. The synchronous form retires it before this scope ends.
        widgetops251 action{};
        action.canFocus=action.width=action.height=-1;
        action.background=DEFAULT_BG251;
        layout[apply].ops=&action;
        rows[apply]={ACTION251,0,0,0,"Apply",0};
        rows[apply+1]={ACTION251,1,0,0,"Cancel",0};
        return sst251_form_v32(parent,title,rows,apply,apply+2,apply,apply+1,changed,this,layout);
    }
};

static const char* documentColor251(const OUString& command) {
    if(command==u".uno:CharBackColor") return "Highlight Color";
    if(command==u".uno:BackgroundColor") return "Background Color";
    if(command==u".uno:FrameLineColor") return "Border Color";
    if(command==u".uno:XLineColor") return "Line Color";
    if(command==u".uno:FillColor") return "Fill Color";
    return nullptr;
}

static bool toolbarChoice251(Menu* root,const OUString& command,const char* colorTitle) {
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
    const bool width=command==u".uno:LineWidth";
    std::vector<OUString> names;
    ToolbarChoice251 choice;
    const char* title="Font Name";
    if(colorTitle) {
        choice.kind=ToolbarChoice251::Kind::RGB;
        title=colorTitle;
        names={u"#000000 Black"_ustr,u"#808080 Gray"_ustr,u"#FFFFFF White"_ustr,
               u"#FFFF00 Yellow"_ustr,u"#FF8000 Orange"_ustr,u"#FF0000 Red"_ustr,
               u"#BF0041 Magenta"_ustr,u"#800080 Purple"_ustr,u"#2A6099 Blue"_ustr,
               u"#158466 Teal"_ustr,u"#00A933 Green"_ustr};
    } else if(width || size) {
        choice.kind=width?ToolbarChoice251::Kind::Millimeters:ToolbarChoice251::Kind::Points;
        title=width?"Line Width":"Font Size";
    } else if(style) {
        title="Paragraph Style";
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
    } else {
        uno::Reference<awt::XWindowPeer> peer(frame->getContainerWindow(),uno::UNO_QUERY_THROW);
        auto toolkit=peer->getToolkit();
        if(!toolkit.is()) return false;
        auto device=toolkit->createScreenCompatibleDevice(1,1);
        if(!device.is()) return false;
        for(const auto& font:device->getFontDescriptors())
            if(!font.Name.isEmpty()) names.push_back(font.Name);
    }
    if(choice.kind==ToolbarChoice251::Kind::Name) {
        std::sort(names.begin(),names.end());
        names.erase(std::unique(names.begin(),names.end()),names.end());
    }
    int result=choice.run(parent,title,names);
    if(result==choice.apply+1) return true;
    if(result!=choice.apply || !choice.rows[choice.apply].enabled || root->isDisposed() ||
       desktop->getActiveFrame()!=frame || frame->getController()!=controller) return false;
    uno::Sequence<beans::PropertyValue> args(style?2:1);
    auto* values=args.getArray();
    if(width || colorTitle) {
        values[0].Name=width?u"LineWidth"_ustr:OUString(command.copy(5)+u".Color");
        values[0].Value<<=static_cast<sal_Int32>(choice.number);
    } else if(size) {
        values[0].Name=u"FontHeight.Height"_ustr;
        values[0].Value<<=(choice.number/10.0f);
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

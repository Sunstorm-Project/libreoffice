# SPDX-License-Identifier: MPL-2.0
"""Compare upstream and merged document event and controller decisions."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

recipe = runpy.run_path(str(Path(__file__).with_name('document-events251.py')))
section = recipe['section']


def render(src):
    old = {}
    new = {}
    for stem, edit in recipe['edits'].items():
        s = (src/(stem+'.cxx')).read_text()
        key = Path(stem).name
        old[key], new[key] = s, edit(s)

    # The generated name table, execution policy and configuration handling
    # remain the upstream definitions.
    def policy(s):
        return section(s, 'void SfxEvents_Impl::Execute(', 'void SAL_CALL SfxEvents_Impl::documentEventOccured(')
    assert policy(old['eventsupplier']) == policy(new['eventsupplier'])
    names = section(new['eventcfg'], 'pEventAsciiNames =', '};')
    assert section(old['eventcfg'], 'pEventAsciiNames =', '};') == names
    assert 'return !m_eventBindingHash.empty();' in new['eventcfg']
    assert 'return pEventAsciiNames[nIndex];' in new['eventcfg']
    assert 'maEventData.empty()' in section(new['eventsupplier'], 'void SAL_CALL SfxEvents_Impl::documentEventOccured(', 'Execute( aEventData')
    assert 'if (maEventData.empty())' in section(new['eventsupplier'], 'void SAL_CALL SfxEvents_Impl::replaceByName(', 'maEventData.resize(')
    assert 'return uno::Any(uno::Sequence<beans::PropertyValue>());' in new['eventsupplier']
    assert 'if (m_aLegacyListeners.getLength(g))' in new['globalevents']
    assert 'if (!m_aDocumentListeners.getLength(g))' in new['globalevents']

    value = section(new['sfxbasecontroller'], 'template<typename T>\nstatic T viewValue251(', 'void SfxBaseController::ConnectSfxFrame_Impl(')
    take = section(new['frmload'], 'Sequence<PropertyValue> SfxFrameLoader_Impl::impl_extractViewCreationArgs(',
                   'SfxInterfaceId SfxFrameLoader_Impl::impl_determineEffectiveViewId_nothrow(')
    take = take.replace('SfxFrameLoader_Impl::', '')

    def notify(units, name):
        body = section(units['jobexecutor'], '    static constexpr OUString EVENT_ON_DOCUMENT_OPENED',
                       '    // step over all enabled jobs and execute it').replace('== "On','== u"On')
        # Stop where unchanged job execution begins. The job list and
        # module identifier are the observable inputs to this loop.
        return ('Outcome '+name+'(const Event& aEvent){\n'+body+
                '    return {lJobs,aModuleIdentifier};\n}\n').replace('return;', 'return {};')

    job_loop = '    // step over all enabled jobs and execute it\n    for (auto const& lJob : lJobs)'
    assert old['jobexecutor'].split(job_loop)[1] == new['jobexecutor'].split(job_loop)[1]
    def binding(units, name):
        expr = section(units['globalevents'], '        if ( events->', '\n        {')
        return 'bool '+name+'(Bindings* events, const Event& aEvent){\n'+expr+' return true;\nreturn false;\n}\n'
    return (mock + take + value + notify(old, 'before') + notify(new, 'after')
            + binding(old, 'oldBinding') + binding(new, 'newBinding') + document_types
            + document(old,'Upstream') + document(new,'Trial') + document_cases + tests)


mock = r'''
#include <algorithm>
#include <cassert>
#include <iostream>
#include <map>
#include <mutex>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

using OUString=std::u16string_view;
constexpr OUString operator""_ustr(const char16_t* s, size_t n){return {s,n};}
namespace beans {enum {PropertyState_DIRECT_VALUE=3};}
struct PropertyValue {
    OUString Name;
    int Handle,Value,State;
    PropertyValue(OUString name={},int handle=0,int value=0,int state=0):
        Name(name),Handle(handle),Value(value),State(state){}
};
template<class T> struct Sequence:std::vector<T> {
    using std::vector<T>::vector;
    bool hasElements()const{return !this->empty();}
    int getLength()const{return int(this->size());}
    T* getArray(){return this->data();}
};
namespace comphelper {
struct NamedValueCollection {
    std::map<OUString,int> data;
    bool has(OUString k)const{return data.count(k);}
    int get(OUString k)const{return data.at(k);}
    void remove(OUString k){assert(data.erase(k)==1);}
    static int getOrDefault(const Sequence<PropertyValue>& rows,OUString k,int def){
        for(const auto& row:rows) if(row.Name==k){
            if(row.Value<0) throw std::invalid_argument("type");
            return row.Value;
        }
        return def;
    }
};
}

struct Event {int Source; OUString EventName;};
struct Bindings {
    bool nonempty,configured;
    bool hasElements()const{return nonempty;}
    bool hasByName(OUString name)const{return configured || name==u"OnLoad";}
};
struct JobData {
    using TJob2DocEventBinding=OUString;
    static void appendEnabledJobsForEvent(int mask,OUString event,std::vector<OUString>& list) {
        int flag=event==u"onDocumentOpened"?1:event==u"onDocumentAdded"?2:4;
        if(mask&flag) list.push_back(event);
    }
};
struct Outcome {std::vector<OUString> jobs; OUString module;};
std::mutex m_aMutex;
std::vector<OUString> m_lEvents;
int m_xContext,identifications;
namespace css {
namespace uno {struct Exception{};}
namespace frame {
struct ModuleManager {
    static ModuleManager* create(int){static ModuleManager instance;return &instance;}
    OUString identify(int source){
        ++identifications;
        if(!source) throw uno::Exception();
        return u"writer";
    }
};
}
}
'''

def document(units, label):
    s = units['eventsupplier']
    assign = section(s,'    if ( !aNormalizedDescriptor.empty() )', '\n}\n')
    read = section(s, '    // find the event in the list and return the data', '\n}\n')
    notify = section(s, 'void SAL_CALL SfxEvents_Impl::documentEventOccured(', '\n}\n').split('{\n',1)[1]
    init = section(s, '    // get the list of supported events and store it','    mpObjShell')
    resize = 'maEventData.resize( maEventNames.getLength() );'
    initial = resize if resize in init else ''
    return ('struct '+label+': public Document {\n    '+label+'(){'+initial+'}\n'
            'void assign(int nIndex,Descriptor aNormalizedDescriptor){\n'+assign+'\n}\n'
            'uno::Any read(OUString aName){\n'+read+'\n}\n'
            'void notify(Event aEvent){\n'+notify+'\n}\n};\n')


document_types = r'''
namespace beans {using PropertyValue=::PropertyValue;}
namespace css {
namespace beans=::beans;
namespace uno {
template<class T> using Sequence=::Sequence<T>;
using Any=Sequence<PropertyValue>;
}
}
namespace uno=css::uno;
namespace container {struct NoSuchElementException{};}
namespace comphelper {
int findValue(const Sequence<OUString>& names,OUString name){
    auto it=std::find(names.begin(),names.end(),name);
    return it==names.end()?-1:int(it-names.begin());
}
}
struct Descriptor {
    int value;
    bool empty()const{return value==0;}
    uno::Any getPropertyValues()const{return {{u"Script",0,value,3}};}
};
struct Document {
    std::mutex maMutex;
    Sequence<OUString> maEventNames{u"OnNew",u"OnLoad",u"OnSave"};
    std::vector<uno::Any> maEventData;
    std::vector<int> delivered;
    int mpObjShell=0;
    void Execute(const uno::Any& values,Event,int) {
        if(values.hasElements()) delivered.push_back(values[0].Value);
    }
};
'''

document_cases = r'''
void checkDocuments(){
    for(int code=0;code<1296;++code){
        Upstream old;
        Trial current;
        assert(old.maEventData.size()==3 && current.maEventData.empty());
        current.assign(0,{0});
        assert(current.maEventData.empty());
        try{current.read(u"Unknown");assert(false);}catch(const container::NoSuchElementException&){}
        for(int i=0,n=code;i<4;++i,n/=6){
            auto index=n%3;
            Descriptor binding{n%6<3?0:i+1};
            old.assign(index,binding);
            current.assign(index,binding);
            for(auto name:old.maEventNames){
                auto a=old.read(name),b=current.read(name);
                assert(a.size()==b.size());
                if(a.hasElements())assert(a[0].Value==b[0].Value);
            }
            for(auto name:{u"OnLoad",u"OnSave",u"OnNew",u"Unknown"}){
                old.notify({1,name});
                current.notify({1,name});
                assert(old.delivered==current.delivered);
            }
        }
    }
}
'''

tests = r'''
int main(){
    checkDocuments();
    int events=0, avoided=0;
    for (auto name:{u"OnCreate",u"OnLoadFinished",u"OnNew",u"OnLoad",u"OnSave",u"Unknown"})
    for(int registered=0;registered<8;++registered)
    for(m_xContext=0;m_xContext<8;++m_xContext)
    for(int source:{0,1}){
        Event e{source,name};
        m_lEvents.clear();
        if(registered&1)m_lEvents.push_back(u"onDocumentOpened");
        if(registered&2)m_lEvents.push_back(u"onDocumentAdded");
        if(registered&4)m_lEvents.push_back(name);
        auto expected=before(e);
        int start=identifications;
        auto got=after(e);
        assert(got.jobs==expected.jobs);
        if(!got.jobs.empty()) assert(got.module==expected.module);
        assert(identifications-start==int(!got.jobs.empty()));
        avoided+=got.jobs.empty();
        ++events;
        for(int state=0;state<3;++state){
            Bindings b{state!=0,state==2};
            bool old=oldBinding(&b,e);
            bool now=newBinding(&b,e);
            assert(now==(old && b.nonempty));
            assert(!b.configured || now);
        }
    }
    for(int mask=0;mask<4;++mask) {
        comphelper::NamedValueCollection d;
        d.data[u"URL"]=10;
        if(mask&1)d.data[u"JumpMark"]=7;
        if(mask&2)d.data[u"PickListEntry"]=0;
        auto args=impl_extractViewCreationArgs(d);
        assert(d.data.size()==1 && d.data.at(u"URL")==10);
        assert(args.size()==size_t((mask&1)+((mask>>1)&1)));
        for(auto& p:args)assert(p.Handle==0 && p.State==beans::PropertyState_DIRECT_VALUE);
        assert(viewValue251(args,u"JumpMark",-2)==(mask&1?7:-2));
        assert(viewValue251(args,u"PickListEntry",1)==(mask&2?0:1));
    }
    for(int code=0;code<4096;++code){
        Sequence<PropertyValue> rows;
        int expected=22;
        for(int n=code, i=0;i<6;++i,n>>=2){
            int field=n&3;
            if(field==0)rows.emplace_back(u"Other",0,44);
            else rows.emplace_back(u"ViewId",0,expected=field-2);
        }
        try {int got=viewValue251(rows,u"ViewId",22);assert(expected>=0 && got==expected);}
        catch(const std::invalid_argument&){assert(expected==-1);}
    }
    std::cout<<events<<" job cases, "<<avoided<<" unused identifications skipped, "
               "1296 binding histories, 4 view combinations and 4096 duplicate/type cases passed\n";
}
'''


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)/'events'
        cpp = out.with_suffix('.cxx')
        cpp.write_text(render(Path(sys.argv[1])))
        subprocess.run(['c++','-std=c++17','-Wall','-Wextra','-Werror',cpp,'-o',out],check=True)
        subprocess.run([out],check=True)

# SPDX-License-Identifier: MPL-2.0
"""Run the actual legacy-format decision against counting document adapters."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

ops = runpy.run_path(str(Path(__file__).with_name('xml-storage-demand251.py')))
src = Path(sys.argv[1])
raw = (src/ops['unit']).read_text()
text = ops['transform'](raw)
assert text.count(ops['selection'])==text.count(ops['bind'])==1
assert text.count('getDocumentStorage()')==raw.count('getDocumentStorage()')
assert text[text.index('    if (!mxEventListener.is())'):text.index('// XInitialize')] == raw[raw.index('    if (!mxEventListener.is())'):raw.index('// XInitialize')]
assert text[text.index('    bool bResult = true;',text.index('bool SvXMLImport::IsPackageURL')):text.index('    mxModel.clear();')].count('if (!IsOOoXML())') == 1
assert 'u"XMLDrawStylesImportOasis"_ustr' in (src/'xmloff/source/draw/sdxmlimp.cxx').read_text()
assert 'makePropertyValue(u"OrganizerMode"_ustr, true)' in (src/'sd/source/core/drawdoc4.cxx').read_text()
probe=text[text.index('bool SvXMLImport::IsOOoXML() const'):].split('\n}',1)[0]+'\n}'
source = r"""
#include <cassert>
#include <utility>
#include <functional>
#include <string>
#define DBG_UNHANDLED_EXCEPTION(key) ++caught
static int caught;
constexpr int SOFFICE_FILEFORMAT_8=8;
namespace uno { int UNO_QUERY; }
namespace uno {
struct Exception {};
template<class T> struct Reference {
    T* p=nullptr;
    Reference(T* x=nullptr):p(x){}
    Reference(T* x,int):p(x){}
    T* operator->() const {return p;}
    bool is() const {return p!=nullptr;}
};
}
namespace embed { struct XStorage {int version=7;}; }
namespace document {
struct XStorageBasedDocument {
    int calls=0;
    bool missing=false, fail=false;
    embed::XStorage store;
    std::function<void()> during;
    embed::XStorage* getDocumentStorage(){
        ++calls;
        if(during)during();
        if(fail)throw uno::Exception{};
        return missing ? nullptr : &store;
    }
};
}
namespace comphelper {
struct OStorageHelper {
    static int GetXStorageFormat(uno::Reference<embed::XStorage> x){return x->version;}
};
}
namespace beans {
struct PropertyValue {
    std::u16string Name;
    struct ValueType {
        int flag;
        bool operator>>=(bool& v) const {if(flag<0)return false;v=flag;return true;}
    } Value;
};
}
struct Args {
    int length;
    bool valid;
    beans::PropertyValue item;
    int getLength() const {return length;}
    const Args& operator[](int i) const {assert(i==0 && length==1);return *this;}
    bool operator>>=(beans::PropertyValue& v) const {v=item;return valid;}
};
struct State {
    std::u16string implementationName;
    uno::Reference<embed::XStorage> mxSourceStorage;
""" + ops['fields'] + """
};
struct SvXMLImport {
    State* mpImpl;
    document::XStorageBasedDocument* mxModel;
    bool IsOOoXML() const;
    void init(const Args& aArguments){
""" + ops['selection'] + """
    }
    void bind(document::XStorageBasedDocument* target) {
        mxModel=target;
""" + ops['bind'] + """
    }
};
""" + probe + r"""
int main() {
    for(int name:{0,1})for(int length:{0,1,2})for(int valid:{0,1})
    for(int key:{0,1})for(int flag:{-1,0,1})for(int package:{0,1}) {
        State state{};
        document::XStorageBasedDocument model;
        SvXMLImport importer{&state,nullptr};
        state.implementationName=name?u"XMLDrawStylesImportOasis":u"XMLDrawImportOasis";
        if(package)state.mxSourceStorage=&model.store;
        importer.init({length,bool(valid),{key?u"OrganizerMode":u"Preview",{flag}}});
        bool lazy=name && length==1 && valid && key && flag==1 && !package;
        model.during=[&]{assert(!importer.IsOOoXML());};
        importer.bind(&model);
        assert(model.calls==!lazy);
        assert(importer.IsOOoXML() && importer.IsOOoXML() && model.calls==1);
        model.during={};
        model.store.version=8;
        importer.bind(&model);
        assert(!importer.IsOOoXML() && model.calls==2);
        model.fail=true;
        importer.bind(&model);
        assert(!importer.IsOOoXML() && model.calls==3 && caught==1);
        caught=0;
        model.fail=false;
        model.missing=true;
        importer.bind(&model);
        assert(!importer.IsOOoXML() && model.calls==4);
        importer.bind(nullptr);
        assert(!importer.IsOOoXML());
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'probe'
    subprocess.run(['c++','-std=c++17','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                    '-x','c++','-','-o',exe],input=source,text=True,check=True)
    subprocess.run([exe],check=True)
print('144 importer argument and storage combinations passed, including reentry and target replacement')

# Compile both routes against the actual number helper's switch. Supplying
# an arbitrary non-number token must never initialize a formatter.
styles = (src/ops['style']).read_text()
helper = (src/ops['number']).read_text()
trial = ops['dispatch'](styles,helper)
start = helper.index('    SvXMLStylesTokens nStyleToken;', helper.index('SvXMLNumFmtHelper::CreateChildContext('))
end = helper.index('    return new SvXMLNumFormatContext',start)
tokens = ('NUMBER','CURRENCY','PERCENTAGE','DATE','TIME','BOOLEAN','TEXT')
values = ', '.join(k+'_STYLE' for k in tokens)
code = r"""
#include <cassert>
#define XML_ELEMENT(ns,key) key
enum { """ + ', '.join('XML_'+k+'_STYLE' for k in tokens) + ''' };
enum class SvXMLStylesTokens { '''+values+''' };
struct Reader {
    int lookups=0;
    bool available;
    Reader& GetImport(){return *this;}
    Reader* GetDataStylesImport(){++lookups; return available ? this : nullptr;}
    int* CreateChildContext(Reader&,int nElement,int&, Reader&){
''' + helper[start:end] + '''
        static int ids[]={0,1,2,3,4,5,6};
        return &ids[static_cast<int>(nStyleToken)];
    }
'''
for label, body in [('prior',styles),('trial',trial)]:
    begin = body.index('    SvXMLStyleContext *pStyle = nullptr;',body.index('SvXMLStylesContext::CreateStyleChildContext('))
    stop = body.index('        case XML_ELEMENT(STYLE, XML_STYLE):',begin)
    code += '    int* '+label+'(int nElement, int xAttrList=0){\n' + body[begin:stop].replace('SvXMLStyleContext','int') + '''
            default: break;
        }
        return pStyle;
    }
'''
code += '''
};
int main(){
    Reader r{};
    for(bool available : {false,true}){
        r.available=available;
        for(int token=-1; token<100; ++token){
            auto expected=r.prior(token);
            r.lookups=0;
            assert(expected==r.trial(token));
            assert(r.lookups==int(token>=0 && token<7));
        }
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'styles'
    subprocess.run(['c++','-std=c++17','-include','initializer_list','-x','c++','-','-o',exe],
                   input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('202 style dispatch comparisons matched with and without a supplier')

# Full source, regenerated object inventory and paired control builds
# must agree, including the compact namespace registrations.
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    control, trial, archive, clean = (root/k for k in ('control','trial','archive','clean'))
    ops['apply'](src,control,True)
    ops['apply'](src,trial)
    for path in (ops['unit'],ops['shape'],ops['style'],ops['number']):
        (clean/path).parent.mkdir(parents=True,exist_ok=True)
        (clean/path).write_bytes(((control if path==ops['unit'] else src)/path).read_bytes())
    (archive/ops['unit']).parent.mkdir(parents=True)
    (archive/ops['unit']).write_bytes((control/ops['unit']).read_bytes())
    ops['apply'](src,archive,compact=True)
    ops['apply'](clean,clean,compact=True)
    for path in (ops['unit'],ops['shape'],ops['style']):
        assert (control/path).read_bytes()!=(trial/path).read_bytes()
        assert (trial/path).read_bytes()==(archive/path).read_bytes()==(clean/path).read_bytes()
print('Clean, archived and paired XML importer sources match')

"""Exercise the generated path and notification lookups with host fixtures."""
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

m = runpy.run_path(str(Path(__file__).with_name('path-storage251.py')))
src = Path(sys.argv[1])
options = m['compact_options']((src/m['options']).read_text())
settings = m['compact_settings']((src/m['settings']).read_text())
load = m['skip_unused_handler']((src/m['loadenv']).read_text())
start = options.index('    m_aMapEnumToPropHandle.fill')
handles = options[start:options.index('\n}', start)]
start = settings.index('    css::uno::Sequence<sal_Int32> lIDs{')
notify = settings[start:settings.index('    return lIDs;', start)]
start = load.index('        if (io_lMediaDescriptor.find(utl::MediaDescriptor::PROP_INTERACTIONHANDLER)')
guard = load[start:load.index('\n        {', start)]
if settings.count('pProp->Handle     = i;') != 4:
    raise ValueError('unexpected path group layout')
code = r'''
#include <array>
#include <cassert>
#include <map>
#include <vector>
#include <algorithm>
using sal_Int32 = int;
struct Name {
    int id;
    int getLength() const { return id % 4; }
    bool operator==(const Name&) const = default;
};
struct Property { Name NameValue; int Handle; };
struct Path { Name aPropName; int ePath; };
namespace css::uno {
template<class T> struct Sequence: std::vector<T> {
    using std::vector<T>::vector;
    auto getArray(){return this->data();}
    auto getConstArray() const {return this->data();}
    int getLength() const {return this->size();}
};
}
namespace utl::MediaDescriptor {
constexpr int PROP_INTERACTIONHANDLER=1, PROP_AUTHENTICATIONHANDLER=2;
}
constexpr int IDGROUP_OLDSTYLE=0, IDGROUP_INTERNAL_PATHS=1,
    IDGROUP_USER_PATHS=2, IDGROUP_WRITE_PATH=3, IDGROUP_COUNT=4;
int main(){
    for(int mask=0;mask<4;++mask){
        std::map<int,int> io_lMediaDescriptor;
        if(mask&1) io_lMediaDescriptor[1]=0;
        if(mask&2) io_lMediaDescriptor[2]=1;
        bool create=false;
        GUARD
            create=true;
        assert(create==(mask!=3));
    }
    for(int count=0;count<=64;++count){
        css::uno::Sequence<Name> m_pathNames;
        std::vector<Property> props;
        std::vector<Path> aPropNames;
        std::array<int,65> m_aMapEnumToPropHandle;
        for(int i=0;i<=64;++i) aPropNames.push_back({{i},i});
        for(int i=0;i<count;++i){
            m_pathNames.push_back({63-i});
            for(int j=0;j<4;++j) props.push_back({{63-i+100*j},4*i+j});
        }
        std::reverse(props.begin(),props.end());
        if(count) props.push_back({{63},-1});
        HANDLES
        for(int n=0;n<=64;++n){
            Name sPath{n};
            NOTIFY
            int base=n<64 && n>=64-count ? 4*(63-n) : 0;
            assert(m_aMapEnumToPropHandle[n]==base);
            for(int j=0;j<4;++j) assert(lIDs[j]==base+j);
        }
    }
}
'''
code = code.replace('GUARD',guard).replace('NOTIFY',notify).replace(
    'HANDLES',handles.replace('xPathSettings->getPropertySetInfo()->getProperties()', 'props')
    .replace('property.Name','property.NameValue'))
with tempfile.TemporaryDirectory() as tmp:
    exe = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',exe],input=code,text=True,check=True)
    subprocess.run([exe],check=True)
print('4225 path and notification cases and all four handler combinations passed')

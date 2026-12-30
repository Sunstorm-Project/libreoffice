"""Exercise the generated path and notification lookups with host fixtures."""
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile

m = runpy.run_path(str(Path(__file__).with_name('path-storage251.py')))
src = Path(sys.argv[1])
options = m['compact_options']((src/m['options']).read_text())
settings = m['compact_settings']((src/m['settings']).read_text(), src)
load = m['skip_unused_handler']((src/m['loadenv']).read_text())
if any(word in options for word in ('getPropertySetInfo()', 'm_aMapEnumToPropHandle',
                                    'getFastPropertyValue(', 'setFastPropertyValue(')):
    raise ValueError('unexpected eager handle table')
if any(options.count('settings251()->'+op+'PropertyValue(pathName251(ePath)') != 1
       for op in ('get','set')):
    raise ValueError('review path access')
header = (src/'include/unotools/pathoptions.hxx').read_text()
enum = header[header.index('enum class Paths'):].split('};',1)[0]+'};'
table = options[options.index('constexpr PropertyStruct aPropNames'):options.index('// Supported variables by the old')]
keys = re.findall(r'\{ u"([^"]+)"_ustr,\s*SvtPathOptions::Paths::(\w+)',table)
if len(keys)!=28 or len(set(keys))!=28:
    raise ValueError('review path names')
lookups = '''
#include <string_view>
#include <cstddef>
using OUString = std::u16string_view;
using sal_uInt16 = unsigned short;
struct UnknownPropertyException {};
struct SvtPathOptions { '''+enum+''' };
struct PropertyStruct {OUString aPropName; SvtPathOptions::Paths ePath;};
''' + table.replace('_ustr','') + '''
static void checkNames(){
    using P = SvtPathOptions::Paths;
''' + ''.join(f'    assert(pathName251(P::{key})==u"{name}");\n' for name,key in keys) + '''
    try {pathName251(P::LAST); assert(false);} catch(UnknownPropertyException const&) {}
}
'''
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
LOOKUPS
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
    checkNames();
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
        for(int i=0;i<count;++i)
            m_pathNames.push_back({63-i});
        for(int n=0;n<=64;++n){
            Name sPath{n};
            NOTIFY
            int base=n<64 && n>=64-count ? 4*(63-n) : 0;
            for(int j=0;j<4;++j) assert(lIDs[j]==base+j);
        }
    }
}
'''
code = code.replace('GUARD',guard).replace('NOTIFY',notify).replace('LOOKUPS',lookups)
original = (src/m['settings']).read_text()
join = 'OUString PathSettings::impl_convertPath2OldStyle('
def function(text, prefix):
    start = text.index(prefix)
    return text[start:text.index('\n}',start)+2]

# Verify the real UNO reader separately from the fixture's fake backing store.
reader = function(settings, 'PathSettings::PathInfo PathSettings::impl_readNewFormat(')
if 'getAsProperty()' in reader or 'metadataOnly' in reader:
    raise ValueError('directory lookup should not enumerate properties')
if settings.count('getAsProperty()') != 1 or 'getAsProperty()' not in function(settings, 'bool PathSettings::readOnly251('):
    raise ValueError('review descriptor lookup')
if reader[reader.index('    // read internal path list'):reader.index('    return aPathVal;')].rstrip() != original[original.index('    // read internal path list'):original.index('    // analyze finalized/mandatory states')].rstrip():
    raise ValueError('review path directory semantics')
for start, register in [
    ('void SAL_CALL addPropertyChangeListener(', 'PathSettings_BASE::addPropertyChangeListener('),
    ('template<> inline void SAL_CALL PathSettings_BASE::addPropertiesChangeListener(', 'm_aPropertiesChangeListeners.addInterface('),
]:
    offset = settings.rindex(start)
    if settings.index('observe251(g);', offset) > settings.index(register, offset):
        raise ValueError('listener installed before snapshot')

provider = Path(__file__).with_name('check-path-provider251.cxx').read_text()
methods = [join, 'bool PathSettings::readOnly251(', 'void PathSettings::observe251(', 'void PathSettings::expand251(', 'void PathSettings::impl_subst(',
           'void PathSettings::resolve251(', 'PathSettings::PathInfo* PathSettings::lookup251(',
           'PathSettings::PathInfo* PathSettings::impl_getPathAccess(',
           'const PathSettings::PathInfo* PathSettings::impl_getPathAccessConst(',
           'void PathSettings::impl_mergeOldUserPaths(',
           'void PathSettings::impl_readAll(',
           'PathSettings::EChangeOp PathSettings::impl_updatePath(',
           'void PathSettings::impl_rebuildPropertyDescriptor(',
           'css::uno::Any SAL_CALL PathSettings::getPropertyValue(',
           '::cppu::IPropertyArrayHelper& PathSettings::getInfoHelper()']
provider = provider.replace('// GENERATED_PROVIDER', '\n'.join(function(settings, key) for key in methods))
provider = provider.replace('// ORIGINAL_JOIN',function(original,join).split('{',1)[1].rsplit('}',1)[0])
with tempfile.TemporaryDirectory() as tmp:
    for name, program in [('lookup',code),('provider',provider)]:
        exe = Path(tmp)/name
        subprocess.run(['c++','-std=c++20','-fsanitize=address,undefined','-fno-sanitize-recover=all',
                        '-x','c++','-','-o',exe],input=program,text=True,check=True)
        subprocess.run([exe],check=True)
print('28 path spellings, 4225 notifications, four handler combinations, deferred directory reads, observer snapshots, descriptors and 72 joins passed')

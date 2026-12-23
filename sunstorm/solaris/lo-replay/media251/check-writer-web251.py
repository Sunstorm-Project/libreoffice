"""Run Writer's replayed accessors against instrumented settings on the host."""
from pathlib import Path
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])/'sw'
header = (root/'inc/modcfg.hxx').read_text()
config = (root/'source/uibase/config/modcfg.cxx').read_text()
module = (root/'source/uibase/app/swmodule.cxx').read_text()
fields = header[header.index('class SW_DLLPUBLIC SwModuleOptions'):header.index('    SwModuleOptions();')]
methods = config[config.index('SwInsertConfig& SwModuleOptions::GetWebInsertConfig'):
                 config.index('OUString SwModuleOptions::ConvertWordDelimiter')]
bar = module[module.index('SwToolbarConfigItem* SwModule::GetWebToolbarConfig'):
             module.index('SwModule::SwModule(')]
assert 'm_pWebToolbarConfig.reset(new' not in module
fixture = r'''
#include <cassert>
#include <memory>
#define SW_DLLPUBLIC
using OUString = int;
using sal_uInt16 = unsigned short;
using SwCompareMode = int;
int ordinaryInsert, ordinaryTable, revisions, misc, comparisons, changes, alive;
struct Group {
    Group() { ++alive; }
    ~Group() { --alive; }
    void SetModified() { ++changes; }
};
struct SwRevisionConfig : Group {
    sal_uInt16 m_nMarkAlign = 17;
    SwRevisionConfig() { ++revisions; }
};
struct SwMiscConfig : Group {
    OUString m_sWordDelimiter = 21;
    SwMiscConfig() { ++misc; }
};
struct SwCompareConfig : Group {
    SwCompareMode m_eCmpMode = 13;
    SwCompareConfig() { ++comparisons; }
};
int insertLoads, tableLoads, barLoads, modifications;
bool fail;
using SwInsertTableOptions = int;
struct SwInsertConfig {
    int m_aInsTableOpts;
    explicit SwInsertConfig(bool web):m_aInsTableOpts(web ? 9 : 3){ if (web) ++insertLoads; else ++ordinaryInsert; }
    void SetModified(){ ++modifications; }
};
struct SwTableConfig {
    bool m_bInsTableFormatNum, m_bInsTableChangeNumFormat{}, m_bInsTableAlignNum{},
         m_bSplitVerticalByDefault{};
    explicit SwTableConfig(bool web):m_bInsTableFormatNum(web){
        if (web) ++tableLoads; else ++ordinaryTable;
        if(fail) throw 1;
    }
    void SetModified(){ ++modifications; }
};
struct SwToolbarConfigItem {
    explicit SwToolbarConfigItem(bool web){barLoads+=web;}
};
''' + fields + '''
    SwModuleOptions();
''' + header[header.index('    sal_uInt16          GetMarkAlignMode'):header.index('    const Color&    GetMarkAlignColor')] + header[header.index('    const OUString& GetWordDelimiter'):header.index('    //convert word delimiter')] + header[header.index('    bool    IsHideFieldTips'):header.index('    bool    IsUseRsid')] + header[header.index('    bool        IsInsTableFormatNum'):header.index('    const InsCaptionOpt* GetCapOption(bool')] + '''
};
struct SwModule {
    std::unique_ptr<SwModuleOptions> m_pModuleConfig;
    std::unique_ptr<SwToolbarConfigItem> m_pWebToolbarConfig;
    SwToolbarConfigItem* GetWebToolbarConfig();
};
''' + methods + bar + '''
int main(){
    SwModule m;
    m.m_pModuleConfig = std::make_unique<SwModuleOptions>();
    auto& o=*m.m_pModuleConfig;
    assert(!alive && !ordinaryInsert && !ordinaryTable && !insertLoads && !tableLoads);
    o.SetHideFieldTips(true);
    assert(o.IsHideFieldTips() && !alive && !ordinaryInsert && !ordinaryTable);
    fail=true;
    try { o.IsInsTableFormatNum(false); assert(false); } catch(int e){ assert(e==1); }
    fail=false;
    assert(!o.IsInsTableFormatNum(false) && !o.IsInsTableFormatNum(false));
    assert(ordinaryTable==2 && !ordinaryInsert && !alive);
    assert(o.GetInsTableFlags(false)==3 && ordinaryInsert==1);
    assert(o.GetCompareMode()==13 && comparisons==1 && !revisions && !misc);
    o.SetCompareMode(2);
    assert(o.GetCompareMode()==2 && comparisons==1 && changes==1);
    o.SetMarkAlignMode(23);
    assert(revisions==1 && o.GetMarkAlignMode()==23 && changes==2 && !misc);
    const OUString& saved=o.GetWordDelimiter();
    assert(saved==21 && misc==1);
    o.SetWordDelimiter(33);
    assert(saved==33 && misc==1 && changes==3 && alive==3);
    assert(!insertLoads && !tableLoads && !barLoads);
    fail=true;
    try { o.IsInsTableFormatNum(true); assert(false); } catch(int e){ assert(e==1); }
    fail=false;
    assert(o.IsInsTableFormatNum(true));
    o.SetInsTableFormatNum(true,false);
    o.SetInsTableChangeNumFormat(true,true);
    o.SetInsTableAlignNum(true,true);
    o.SetSplitVerticalByDefault(true,true);
    assert(!o.IsInsTableFormatNum(true) && o.IsInsTableChangeNumFormat(true));
    assert(o.IsInsTableAlignNum(true) && o.IsSplitVerticalByDefault(true));
    assert(!o.IsInsTableAlignNum(false) && !o.IsSplitVerticalByDefault(false));
    assert(tableLoads==2 && !insertLoads && !barLoads);
    assert(o.GetInsTableFlags(true)==9);
    o.SetInsTableFlags(true,7);
    assert(o.GetInsTableFlags(true)==7 && o.GetInsTableFlags(false)==3);
    assert(insertLoads==1 && modifications==5);
    auto* first=m.GetWebToolbarConfig();
    assert(first && first==m.GetWebToolbarConfig() && barLoads==1);
    m.m_pModuleConfig.reset();
    assert(!alive && ordinaryInsert==1 && ordinaryTable==2);
    m.m_pWebToolbarConfig.reset();
    assert(!m.GetWebToolbarConfig() && barLoads==1);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',binary],
                   input=fixture,text=True,check=True)
    subprocess.run([binary],check=True)

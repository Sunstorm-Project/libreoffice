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
struct SwRevisionConfig {};
struct SwMiscConfig {};
struct SwCompareConfig {};
int insertLoads, tableLoads, barLoads, modifications;
bool fail;
using SwInsertTableOptions = int;
struct SwInsertConfig {
    int m_aInsTableOpts;
    explicit SwInsertConfig(bool web):m_aInsTableOpts(web ? 9 : 3){ insertLoads+=web; }
    void SetModified(){ ++modifications; }
};
struct SwTableConfig {
    bool m_bInsTableFormatNum, m_bInsTableChangeNumFormat{}, m_bInsTableAlignNum{},
         m_bSplitVerticalByDefault{};
    explicit SwTableConfig(bool web):m_bInsTableFormatNum(web){
        tableLoads+=web;
        if(web && fail) throw 1;
    }
    void SetModified(){ ++modifications; }
};
struct SwToolbarConfigItem {
    explicit SwToolbarConfigItem(bool web){barLoads+=web;}
};
''' + fields + '''
    SwModuleOptions();
''' + header[header.index('    bool        IsInsTableFormatNum'):header.index('    const InsCaptionOpt* GetCapOption(bool')] + '''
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
    assert(!o.IsInsTableFormatNum(false) && o.GetInsTableFlags(false)==3);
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
    m.m_pWebToolbarConfig.reset();
    assert(!m.GetWebToolbarConfig() && barLoads==1);
}
'''
with tempfile.TemporaryDirectory() as tmp:
    binary = Path(tmp)/'check'
    subprocess.run(['c++','-std=c++20','-x','c++','-','-o',binary],
                   input=fixture,text=True,check=True)
    subprocess.run([binary],check=True)

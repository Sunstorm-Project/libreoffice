"""Defer the upstream VCL message internals until a VCL consumer needs them."""
from pathlib import Path as P
root=P('/src/vcl/source')
def replace(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
s=(root/'window/layout.cxx').read_text()
anchor='void MessageDialog::create_message_area()'
s=replace(s,anchor,'#include "deferred-message251.hxx"\n'+anchor)
a=s.index('    m_pMessageBox.reset(',s.index(anchor))
b=s.index('    m_pImage =',a)
c=s.index('    VclButtonBox *pButtonBox',b)
setup=s[a:b]
create='    m_pMessageBox.reset(VclPtr<VclVBox>::Create(m_pGrid));'
assert setup.strip().startswith(create.strip())
s=s[:a]+'''    auto buildBody251=[this]() {
'''+s[b:c]+'''    };
    const bool defer251=std::getenv("SST251_DEFER_MESSAGE") &&
        std::getenv("SST251_MOTIF") && !Application::IsHeadlessModeEnabled();
    if (defer251)
        m_pMessageBox.reset(VclPtr<DeferredMessage251>::Create(m_pGrid.get(),m_eMessageType,buildBody251));
    else
    '''+setup+'''    if (!defer251) buildBody251();
'''+s[c:]
s=replace(s,'void MessageDialog::StateChanged(StateChangedType nType)\n{','''void MessageDialog::StateChanged(StateChangedType nType)
{
    if (nType==StateChangedType::InitShow) materialize251(this);''')
P('message-layout251.cxx').write_text(s)
s=(root/'app/salvtables.cxx').read_text()
anchor='std::unique_ptr<weld::Container> SalInstanceMessageDialog::weld_message_area()\n{'
s=replace(s,anchor,'#include "deferred-message251.hxx"\n'+anchor+'\n    materialize251(m_xMessageDialog.get());')
P('message-weld251.cxx').write_text(s)
s=P('dialog251.cxx').read_text()
anchor='bool Dialog::ImplStartExecute(bool async)\n{'
s=replace(s,anchor,'#include "deferred-message251.hxx"\n'+anchor+'\n    materialize251(this);')
P('dialog251.cxx').write_text(s)
s=P('dialog251.list').read_text()
for unit,name in [('window/layout','message-layout251'),('app/salvtables','message-weld251')]:
    s=replace(s,'/tmp/check/workdir/CxxObject/vcl/source/'+unit+'.o','/out/media251/'+name+'.o')
P('dialog251.list').write_text(s)

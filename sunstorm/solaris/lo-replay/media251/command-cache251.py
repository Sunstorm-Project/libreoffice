from pathlib import Path
s=Path('/src/framework/source/uielement/uicommanddescription.cxx').read_text()
def patch(old,new):
    global s
    assert s.count(old)==1,old
    s=s.replace(old,new)
patch('        void                  fillCache();','''        void                  fillCache();
        const char* defaults251() const;
        std::vector<OUString> names251;''')
key='void ConfigurationAccess_UICommand::initializeConfigAccess()\n{'
patch(key,'''const char* ConfigurationAccess_UICommand::defaults251() const
{
    if (!std::getenv("SST251_COMMANDS") ||
        SvtSysLocale().GetUILanguageTag().getBcp47() != u"en-US") return nullptr;
#include "command-table251.inc"
    return nullptr;
}

'''+key+'''
    if (defaults251()) return;''')
key='''    impl_fill(m_xConfigAccess,false,aImageCommandVector,aImageRotateVector,aImageMirrorVector);
    impl_fill(m_xConfigAccessPopups,true,aImageCommandVector,aImageRotateVector,aImageMirrorVector);'''
patch(key,'''    if (auto p=defaults251()) {
        auto next = [&]() {
            std::string_view v(p);
            p += v.size()+1;
            return OUString::fromUtf8(v);
        };
        while (*p) {
            OUString key251=next();
            CmdToInfoMap info;
            info.aLabel=next();
            info.aContextLabel=next();
            info.aPopupLabel=next();
            info.aTooltipLabel=next();
            info.aTargetURL=next();
            info.bPopup=(*p=='1'); p+=2;
            info.bIsExperimental=(*p=='1'); p+=2;
            info.nProperties=std::atoi(p);
            p+=std::strlen(p)+1;
            if (!info.bPopup) names251.push_back(key251);
            if (info.nProperties & COMMAND_PROPERTY_IMAGE) aImageCommandVector.push_back(key251);
            if (info.nProperties & COMMAND_PROPERTY_ROTATE) aImageRotateVector.push_back(key251);
            if (info.nProperties & COMMAND_PROPERTY_MIRROR) aImageMirrorVector.push_back(key251);
            m_aCmdInfoCache.emplace(key251,std::move(info));
        }
    } else {
'''+key+'''
    }''')
key='''            Sequence< OUString > aNameSeq = m_xConfigAccess->getElementNames();'''
i=s.index(key)
j=s.rindex('    if ( m_xConfigAccess.is() )',0,i)
s=s[:j]+'''    if (!names251.empty()) {
        auto names=comphelper::containerToSequence(names251);
        if (m_xGenericUICommands.is())
            return comphelper::concatSequences(names,m_xGenericUICommands->getElementNames());
        return names;
    }
'''+s[j:]
Path('command-cache251.cxx').write_text('#include <cstdlib>\n#include <cstring>\n'+s)
old='/tmp/check/workdir/CxxObject/framework/source/uielement/uicommanddescription.o'
s=Path('libfwklo.native').read_text()
assert s.count(old)==1
Path('command-cache251.list').write_text(s.replace(old,'/out/media251/command-cache251.o'))

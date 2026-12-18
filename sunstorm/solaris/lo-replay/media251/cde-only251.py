"""Generate a Solaris-only UI overlay. No edits to the upstream checkout."""
from pathlib import Path as P
import re,xml.etree.ElementTree as ET
src=P('/src')
def part(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    i=s.index(a)
    return s[i:s.index(b,i+len(a))]
def cut(s,a,b,repl=''):
    return s.replace(part(s,a,b),repl,1)
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def method(s,signature,body):
    i=s.index('\n{',s.index(signature))
    assert s.count(signature)==1,signature
    return s[:i]+'\n{\n'+body+s[s.index('\n}',i):]
def generate(lib,folder,name,fn):
    p=P(lib+'.native')
    if name in ('settings','themecolors'): body=p.read_text()
    else: body=P('/tmp/check/workdir/LinkTarget/Library/'+lib+'.so.objectlist').read_text()
    f=P(name+'251.cxx')
    f.write_text(fn((src/folder/(name+'.cxx')).read_text()))
    p.write_text(once(body,'/tmp/check/workdir/CxxObject/'+folder+'/'+name+'.o',str(f.resolve().with_suffix('.o'))))
def theme(s):
    # Keep exported ABI for consumers compiled against the standard headers.
    for name,result in [('SetThemeState',''),('GetThemeState','return ThemeState::DISABLED;'),
        ('UseBmpForAppBack','return false;'),('GetAppBackBmpFileName','return {};'),
        ('GetAppBackBmpDrawType','return {};'),('SetAppBackBmpFileName',''),
        ('SetAppBackBmpDrawType',''),('SetUseBmpForAppBack','')]:
        s=method(s,'ThemeColors::'+name+'(',result)
    return s
def settings(s):
    s=cut(s,'static Bitmap readBitmap(', 'Bitmap const& StyleSettings::GetAppBackgroundBitmap()')
    s=once(s,'    setupAppBackgroundBitmap(mxData->maAppBackgroundBitmapFileName, mxData->maAppBackgroundBitmap);','')
    for sig,body in [('AppearanceMode MiscSettings::GetAppColorMode()', 'return AppearanceMode::AUTO;'),
                     ('void MiscSettings::SetAppColorMode(',''),('void\nStyleSettings::SetIconTheme(',''),
                     ('StyleSettings::DetermineIconTheme() const','return u"colibre"_ustr;')]:
        s=method(s,sig,body)
    s=method(s,'StyleSettings::GetAutomaticallyChosenIconTheme() const','return u"colibre"_ustr;')
    s=method(s,'StyleSettings::SetPreferredIconTheme(','')
    s=method(s,'StyleSettings::GetInstalledIconThemes() const',"""    static const auto icons=[] {
        OUString url=u"$BRAND_BASE_DIR/" LIBO_SHARE_FOLDER "/config/images_colibre.zip"_ustr;
        rtl::Bootstrap::expandMacros(url);
        return std::vector<vcl::IconThemeInfo>{ vcl::IconThemeInfo(url) };
    }();
    return icons;""")
    return s
def config(s):
    s=once(s,'uno::Sequence< OUString> GetPropertyNames(','''static bool document251(int i) {
    return i>=DOCCOLOR && i<BASICEDITOR && i!=APPBACKGROUND && i!=SHADOWCOLOR;
}
uno::Sequence< OUString> GetPropertyNames(''')
    for loop in ['for(sal_Int32 i = 0; i < ColorConfigEntryCount; ++i)',
                 'for(int i = 0; i < ColorConfigEntryCount && aColors.getLength() > nIndex; ++i)',
                 'for(int i = 0; i < ColorConfigEntryCount && nIndex < aColorNames.getLength(); ++i)']:
        s=once(s,loop+'\n    {',loop+'\n    {\n        if (!document251(i)) continue;')
    s=once(s,'    //try to register on the root node - if possible','    for (auto& value:m_aConfigValues) value.nColor=COL_AUTO;\n    //try to register on the root node - if possible')
    s=cut(s,'    OUString sScheme(rScheme);','    uno::Sequence < OUString > aColorNames = GetPropertyNames(sScheme);',
        '    OUString sScheme(AUTOMATIC_COLOR_SCHEME);\n    m_sLoadedScheme = sScheme;\n')
    s=once(s,'    if(rValue != m_aConfigValues[eValue])','    if (!document251(eValue)) return;\n    if(rValue != m_aConfigValues[eValue])')
    s=once(s,'    ColorConfigValue aRet = GetColorConfigValue(eEntry);','''    ColorConfigValue aRet = GetColorConfigValue(eEntry);
    if (!document251(eEntry)) aRet.nColor=COL_AUTO;''')
    s=cut(s,'// caches registry colors','ColorConfig::ColorConfig()', 'void ColorConfig_Impl::SetupTheme() {}\n\n')
    s=once(s,'    void                    LoadThemeColorsFromRegistry();','')
    s=once(s,'            ThemeColors::SetThemeCached(false);\n            SetupTheme();','')
    for sig,body in [('void ColorConfig_Impl::UpdateSettings()', ''),
        ('void ColorConfig_Impl::CommitCurrentSchemeName()', ''),
        ('uno::Sequence< OUString> ColorConfig_Impl::GetSchemeNames()', 'return { AUTOMATIC_COLOR_SCHEME };'),
        ('void ColorConfig_Impl::AddScheme(',''),('void ColorConfig_Impl::RemoveScheme(',''),
        ('const OUString& ColorConfig_Impl::GetCurrentSchemeName()', 'return GetLoadedScheme();'),
        ('void EditableColorConfig::SetCurrentSchemeName(','')]:
        s=method(s,sig,body)
    return s
def appearance(s):
    s=cut(s,'namespace\n{\nstruct StringPair','SvxAppearanceTabPage::SvxAppearanceTabPage(')
    s=cut(s,'    , m_xSchemeList(', '    , m_xColorEntryBtn(')
    s=cut(s,'    , m_xUseBmpForAppBack(', '    , m_xCustomizationFrame(')
    s=cut(s,'    InitThemes();','SvxAppearanceTabPage::~SvxAppearanceTabPage()', '''    InitCustomization();
    InitDialogs();
}

''')
    s=once(s,'{ suppress_fun_call_w_exception(ImplDestroy()); }','= default;')
    s=cut(s,'    OUString labels[]', '    for (const auto& label', '    OUString labels[] = { u"customizationslb"_ustr, u"lbDialogs"_ustr, u"lbTabPosition"_ustr };\n')
    s=cut(s,'    OUString checkButton[]','    for (const auto& check','    OUString checkButton[] = { u"showindocumentchkbtn"_ustr };\n')
    s=method(s,'void SvxAppearanceTabPage::Reset(','''    pColorConfig->ClearModified();
    pColorConfig->DisableBroadcast();
    pColorConfig.reset(new EditableColorConfig);
    m_xColorEntryBtn->set_active(DOCCOLOR);
    UpdateColorDropdown();''')
    prefix='IMPL_LINK_NOARG(SvxAppearanceTabPage, '
    s=cut(s,prefix+'EnableAppThemingHdl',prefix+'ColorEntryChgHdl')
    s=cut(s,prefix+'SchemeChangeHdl',prefix+'ResetAllBtnHdl')
    s=cut(s,'    // RESET state for themes','void SvxAppearanceTabPage::InitCustomization()', '    UpdateColorDropdown();\n}\n\n')
    s=once(s,'for (size_t i = 0; i < ColorConfigEntryCount; ++i)\n        pColorConfig','for (size_t i = DOCCOLOR; i < BASICEDITOR; ++i)\n        if (i!=APPBACKGROUND && i!=SHADOWCOLOR) pColorConfig')
    s=cut(s,'static bool DisplayNameCompareLessThan','void SvxAppearanceTabPage::InitDialogs()')
    s=cut(s,prefix+'OnIconThemeChange','void SvxAppearanceTabPage::UpdateColorDropdown()')
    s=cut(s,'void SvxAppearanceTabPage::UpdateBmpControlsState()', 'void SvxAppearanceTabPage::FillItemsList()')
    s=cut(s,'            { BASICEDITOR,','    for (size_t i = DOCCOLOR;', '        };\n\n')
    s=once(s,'for (size_t i = DOCCOLOR; i <= SHADOWCOLOR; ++i)','for (size_t i = DOCCOLOR; i < SHADOWCOLOR; ++i)\n        if (i!=APPBACKGROUND)')
    s=cut(s,'    for (size_t i = BASICEDITOR;', 'ColorConfigEntry SvxAppearanceTabPage::GetActiveEntry()', '}\n\n')
    s=once(s,'for (int nEntry = 0; nEntry < ColorConfigEntryCount; ++nEntry)','for (int nEntry = 0; nEntry < BASICEDITOR; ++nEntry)')
    return s
generate('libvcllo','vcl/source/app','settings',settings)
generate('libvcllo','vcl/source/app','themecolors',theme)
generate('libsvtlo','svtools/source/config','colorcfg',config)
generate('libcuilo','cui/source/options','appearance',appearance)

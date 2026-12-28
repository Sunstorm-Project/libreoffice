# SPDX-License-Identifier: MPL-2.0
"""Keep the native system settings and defer disabled document font rules."""
import re
import runpy
from pathlib import Path


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(('review desktop defaults',old))
    return text.replace(old,new)


def settings(text, signature, expected, body):
    if text.count(signature)!=1:
        raise ValueError(signature)
    start = text.index(signature)
    end = text.index('\n}',start)+2
    original = text[start:end]
    fields = re.findall(r'officecfg::Office::Common::View::([\w:]+)::get\(\)',original)
    if fields!=expected or original.count('officecfg::')!=len(expected):
        raise ValueError(('review appearance preferences',fields))
    return once(text,original,body)


def desktop(text):
    text = runpy.run_path(str(Path(__file__).with_name('recovery-demand251.py')))['desktop'](text)
    # This virtual hook is also called on later system settings changes.
    return settings(text,'void Desktop::OverrideSystemSettings( AllSettings& rSettings )',
                    ['Window::Drag','Menu::FollowMouse','Menu::ShowIconsInMenues',
                     'Menu::IsSystemIconsInMenus','Menu::ShortcutsInContextMenus'],
                    '''void Desktop::OverrideSystemSettings( AllSettings& )
{
    // On CDE the desktop owns the menu and pointer policy.
}''')


def appearance(text):
    for call in ('Application::MergeSystemSettings', 'Application::SetSettings',
                 'pApp->OverrideSystemSettings', 'hAppStyle.SetStandardStyles()'):
        if text.count(call)!=1:
            raise ValueError(call)
    return settings(text,'void SvtTabAppearanceCfg::SetApplicationDefaults ( Application* pApp )',
                    ['FontAntiAliasing::Enabled','FontAntiAliasing::MinPixelHeight',
                     'Dialog::MiddleMouseButton','Menu::FollowMouse','Dialog::MousePositioning'],
                    '''void SvtTabAppearanceCfg::SetApplicationDefaults ( Application* )
{
    // Refresh the native frame without first resetting its style or
    // overwriting device settings with the office appearance profile.
    AllSettings settings = Application::GetSettings();
    // The generic VCL constructor selects autoscroll. Give document
    // windows X primary-selection paste before merging frame settings.
    MouseSettings mouse = settings.GetMouseSettings();
    if (mouse.GetMiddleButtonAction() != MouseMiddleButtonAction::PasteSelection)
    {
        mouse.SetMiddleButtonAction(MouseMiddleButtonAction::PasteSelection);
        settings.SetMouseSettings(mouse);
    }
    Application::MergeSystemSettings(settings);
    Application::SetSettings(settings);
}''')


def fonts(text):
    tree = 'utl::ConfigManager::acquireTree(u"Office.Common/Font/Substitution")'
    access = 'Reference<css::container::XHierarchicalNameAccess>'
    decl = f'    {access} xHierarchyAccess = {tree};'
    enabled = 'bool IsFontSubstitutionsEnabled()'
    pairs = 'std::vector<SubstitutionStruct> GetFontSubstitutions()'
    text = once(text,enabled+'\n{\n    bool bIsEnabled = false;\n'+decl,
                'static bool enabled251(const '+access+'& xHierarchyAccess)\n{\n    bool bIsEnabled = false;')
    text = once(text,pairs+'\n{\n'+decl,
                enabled+'\n{\n    return enabled251('+tree+');\n}\n\n'
                'static std::vector<SubstitutionStruct> pairs251(const '+access+'& xHierarchyAccess)\n{')
    text = once(text,'    std::vector<SubstitutionStruct> aSubstArr;',
                '    std::vector<SubstitutionStruct> aSubstArr;\n    aSubstArr.reserve(aNodeNames.getLength());')
    text = once(text,'    return aSubstArr;\n}',
                '    return aSubstArr;\n}\n\n'+pairs+'\n{\n    return pairs251('+tree+');\n}')
    # The public reader is also used by the editor for disabled rules.
    # Restrict the short circuit to the VCL application transaction.
    return once(text,'''    const bool bIsEnabled = IsFontSubstitutionsEnabled();
    std::vector<SubstitutionStruct> aSubst = GetFontSubstitutions();

    // read new substitutions
    if (bIsEnabled)
        for (const SubstitutionStruct & rSub : aSubst)''',decl+'''
    if (enabled251(xHierarchyAccess))
        for (const SubstitutionStruct & rSub : pairs251(xHierarchyAccess))''')


units = {'desktop/source/app/app.cxx':desktop,
         'svtools/source/config/apearcfg.cxx':appearance,
         'svtools/source/config/fontsubstconfig.cxx':fonts}


def apply(src, out, control=False):
    for name, transform in units.items():
        original = (src/name).read_text()
        target = out/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('x') as stream:
            stream.write(original if control else transform(original))

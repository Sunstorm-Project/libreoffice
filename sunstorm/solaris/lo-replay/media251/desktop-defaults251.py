# SPDX-License-Identifier: MPL-2.0
"""Keep the native system settings and defer disabled document font rules."""
import re
import runpy
from textwrap import dedent, indent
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
    # The three canonical factories are already absolute. They do not
    # require path conversion or an osl::DirectoryItem lookup.
    factory = runpy.run_path(str(Path(__file__).with_name('load-arguments251.py')))['new_document']
    marker = '    // if rName is a vnd.sun.star.script URL do not attempt to parse it'
    text = once(text, marker, '    if (' + factory('rName') + ')\n        return rName;\n\n' + marker)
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


def separate(body, name):
    # Immediate invocation preserves capture lifetimes, exceptions and lock
    # scope. Never move a jump that could target the surrounding function.
    if re.search(r'\b(return|continue|goto|co_return)\b', body):
        raise ValueError(('review control flow', name))
    return ('auto '+name+' = [&]() __attribute__((noinline, cold))\n{\n'
            +body+'};\n'+name+'();\n')


def dispatch(text):
    text = once(text, '        std::vector<PropertyValue> aArgs;',
                '''        std::vector<PropertyValue> aArgs;
        // Referer and three interactive properties. A factory adds one.
        aArgs.reserve(aDispatchRequest.aPreselectedFactory.isEmpty() ? 4 : 5);''')
    start = text.index('                if ( xDoc.is() )', text.index('bool DispatchWatcher::executeDispatchRequests('))
    end = text.index('                // request is completed', start)
    batch = text[start:end]
    for op in ('xDoc->print(', 'batchPrint(', 'xClose->close(', 'xComp->dispose('):
        if batch.count(op) != 1:
            raise ValueError(('review batch dispatch',op))
    if 'break;' in batch:
        raise ValueError('review batch loop')
    return once(text, batch, indent(separate(dedent(batch), 'finishBatch251'), ' '*16))


def toolkit(text):
    start = text.index('        switch ( eType )', text.index('vcl::Window* VCLXToolkit::ImplCreateWindow('))
    end = text.index('\n    }\n\n    // tdf#126717', start)
    body = text[start:end]
    frames = body[body.index('            case WindowType::WORKWINDOW:'):
                  body.index('            case WindowType::CONTROL:')]
    if (re.findall(r'case WindowType::(\w+):', frames) !=
            ['WORKWINDOW','WINDOW','TOOLKIT_FRAMEWINDOW','DOCKINGWINDOW']
            or not frames.endswith('            break;\n')
            or body.count('default:')!=1):
        raise ValueError('review top level window creation')
    controls = dedent(once(body, frames, ''))+'\n'
    return once(text, body, '''        switch ( eType )
        {
''' + frames + '''            default:
            {
''' + indent(separate(controls, 'createControl251'), ' '*16) + '''                break;
            }
        }''')


def events(text):
    # Like logAction and logKeyInput, gate the formatter itself. log()
    # already rejects disabled output but callers have evaluated its input.
    mark = 'void UITestLogger::logEvent(const EventDescription& rDescription)\n{\n'
    start = text.index(mark)+len(mark)
    end = text.index('\n}', start)
    code = text[start:end]+'\n'
    if not code.endswith('    log(aLogLine);\n') or 'if (!mbValid)' not in text:
        raise ValueError('review UI test event output')
    return once(text, code, '''    if (!mbValid)
        return;
''' + indent(separate(dedent(code), 'formatEvent251'), ' '*4))


units = {'desktop/source/app/app.cxx':desktop,
         'desktop/source/app/dispatchwatcher.cxx':dispatch,
         'toolkit/source/awt/vclxtoolkit.cxx':toolkit,
         'vcl/source/uitest/logger.cxx':events,
         'svtools/source/config/apearcfg.cxx':appearance,
         'svtools/source/config/fontsubstconfig.cxx':fonts}

units.update(runpy.run_path(str(Path(__file__).with_name('print-demand251.py')))['units'])


def apply(src, out, control=False):
    for name, transform in units.items():
        original = (src/name).read_text()
        target = out/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('x') as stream:
            stream.write(original if control else transform(original))

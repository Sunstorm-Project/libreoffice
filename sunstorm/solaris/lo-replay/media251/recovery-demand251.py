# SPDX-License-Identifier: MPL-2.0
"""Apply recovery startup and dispatch changes to the paired desktop sources."""
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory

here = Path(__file__).resolve().parent
Source = runpy.run_path(str(here/'metadata-demand251.py'))['Source']
unit = Path('framework/source/services/autorecovery.cxx')


def desktop(text):
    s = Source(text)
    # Only a launch actually eligible for the backing component needs
    # this test. Both a saved session and recovery data veto the window.
    s.change('''    // Backing Component
    bool bCrashed            = false;
    bool bExistsRecoveryData = false;
    bool bExistsSessionData  = false;

    impl_checkRecoveryState(bCrashed, bExistsRecoveryData, bExistsSessionData);

''','')
    s.change('''            (!bExistsRecoveryData                                                  ) &&
            (!bExistsSessionData                                                   ) &&''',
             '''            !impl_hasSavedEntries251() &&''')
    helper = s.section('/** @short  check if recovery must be started or not.', '\nReference< css::frame::XSynchronousDispatch > g_xRecoveryUI;')
    for token in ('bRecoveryDataExists = elements && !session;',
                  'bSessionDataExists = elements && session;',
                  'RecoveryList::get()', 'RecoveryInfo::Crashed::get()',
                  'CrashReporter::crashReportInfoExists()', 'RecoveryInfo::SessionData::get()'):
        if helper.count(token)!=1:
            raise ValueError(('recovery state changed',token))
    s.change(helper,'''bool impl_hasSavedEntries251()
{
    return officecfg::Office::Recovery::RecoveryList::get()->hasElements();
}
''')
    s.change('''        bool bCrashed            = false;
        bool bExistsSessionData  = false;
''','')
    s.change('''        impl_checkRecoveryState(bCrashed, bExistsRecoveryData, bExistsSessionData);''',
             '''        // Read fresh state here. Startup callbacks can change the list.
        bExistsRecoveryData = impl_hasSavedEntries251()
            && !officecfg::Office::Recovery::RecoveryInfo::SessionData::get();''')
    s.change('''                bCrashed               // => crash without files => error report''',
             '''                officecfg::Office::Recovery::RecoveryInfo::Crashed::get()
#if HAVE_FEATURE_BREAKPAD
                || CrashReporter::crashReportInfoExists()
#endif''')
    # The receiver compares Protocol and Path. Retain Complete for logging.
    s.change('''            Reference< css::util::XURLTransformer > xParser = css::util::URLTransformer::create( ::comphelper::getProcessComponentContext() );

            css::util::URL aCmd;
            aCmd.Complete = "vnd.sun.star.autorecovery:/disableRecovery";
            xParser->parseStrict(aCmd);''','''            css::util::URL aCmd;
            aCmd.Complete = "vnd.sun.star.autorecovery:/disableRecovery";
            aCmd.Protocol = "vnd.sun.star.autorecovery:";
            aCmd.Path = "/disableRecovery";''')
    if 'impl_checkRecoveryState' in s.text or 'bExistsSessionData' in s.text:
        raise ValueError('unexpected recovery consumer')
    return s.text


def service(text):
    s = Source(text)
    for token in ('constexpr OUString CMD_PROTOCOL = u"vnd.sun.star.autorecovery:"_ustr;',
                  'constexpr OUString CMD_DO_DISABLE_RECOVERY = u"/disableRecovery"_ustr;',
                  'if ( aURL.Protocol == CMD_PROTOCOL )','if ( aURL.Path == CMD_DO_DISABLE_RECOVERY )'):
        if token not in text:
            raise ValueError(('review recovery URL',token))
    # Use the same last-value and failed-conversion policy as the model
    # argument reader. The input sequence lives through the entire call.
    reader = runpy.run_path(str(here.parent/'model-arguments.py'))['pair_reader']
    s.change('''     DispatchParams(const ::comphelper::SequenceAsHashMap&             lArgs ,
                    const css::uno::Reference< css::uno::XInterface >& xOwner);
''','')
    constructor = s.section('DispatchParams::DispatchParams(const ::comphelper::SequenceAsHashMap&', 'void DispatchParams::forget()')
    if constructor.count('lArgs.getUnpackedValueOrDefault(')!=3:
        raise ValueError('review dispatch fields')
    fields = constructor.split('{\n',1)[1].split('};',1)[0]
    fields = fields.replace('lArgs.getUnpackedValueOrDefault(', 'read251(')
    fields = '\n'.join('    aParams.'+line.strip() for line in fields.splitlines())
    fields = fields.replace('= xOwner;', '= static_cast< css::frame::XDispatch* >(this);')
    s.change(constructor,'')
    s.change('    ::comphelper::SequenceAsHashMap lArgs(lArguments);\n\n','')
    marker = '    // disable/enable AutoSave for this office session only'
    s.change(marker,'    const auto& args251 = lArguments;\n'+reader+'\n\n'+marker)
    s.change('lArgs.getUnpackedValueOrDefault(PROP_AUTOSAVE_STATE, true)', 'read251(PROP_AUTOSAVE_STATE, true)')
    s.change('''    bAsync = lArgs.getUnpackedValueOrDefault(PROP_DISPATCH_ASYNCHRON, false);
    aParams = DispatchParams(lArgs, static_cast< css::frame::XDispatch* >(this));''',
             '    bAsync = read251(PROP_DISPATCH_ASYNCHRON, false);\n'+fields)
    s.change('''    std::vector<css::uno::Any> lParams;
    css::beans::PropertyValue aParam;

    // set root path
    aParam.Name = "nodepath";
    aParam.Value <<= OUString(CFG_PACKAGE_RECOVERY);
    lParams.push_back(css::uno::Any(aParam));''','''    css::beans::PropertyValue aParam;
    aParam.Name = "nodepath";
    aParam.Value <<= OUString(CFG_PACKAGE_RECOVERY);''')
    s.change('                    comphelper::containerToSequence(lParams)),',
             '                    { css::uno::Any(aParam) }),')
    return s.text


def overlay(out):
    dest = out/unit
    dest.write_text(service(dest.read_text()))


def paired(src, out, recipes, control):
    # Reproduce the existing model argument transform before editing its
    # recovery consumer. The title helper belongs to a separate overlay.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        runpy.run_path(str(recipes.parent/'model-arguments.py'))['pair_consumers'](src,root)
        text = (root/unit).read_text()
    dest = out/unit
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open('x') as stream:
        stream.write(text if control else service(text))
